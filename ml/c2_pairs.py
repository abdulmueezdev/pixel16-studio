"""Validate real C1 pair archives on CPU before C2 allocation."""

import argparse
import io
import json
import re
import tarfile
from collections import Counter
from itertools import zip_longest
from pathlib import Path

from PIL import Image

from ml.gen_pairs import PALETTES, _verify_source, pixel_hash
from ml.remote_weights import validate_remote_manifest
from ml.source_hygiene import blacklisted, blocked_seeds
from ml.themes.clearance import screen
from ml.train_student import PairTarDataset


def validate_row(row):
    """Require C1 attribution, adapter lineage and a passing chosen identity audit."""
    if row.get("synthetic"):
        raise ValueError("synthetic pairs are rehearsal only")
    screen(row)
    _verify_source(row)
    theme = row["theme_id"]
    lora = row["teacher"]["lora"]
    audit = row["identity_audit"]
    if (
        theme not in PALETTES
        or row["preset"] != "avatar"
        or lora["theme_id"] != theme
        or lora["license"] != "CreativeML Open RAIL++-M"
        or not all(
            re.fullmatch("[0-9a-f]{64}", lora.get(key, ""))
            for key in ("sha256", "bank_sha256")
        )
        or lora.get("use_restrictions_included") is not True
        or not row.get("identity_group")
        or row["split"] not in ("train", "validation", "test")
        or not audit
        or not any(
            a.get("pass") is True and a["seed"] == audit["chosen"] == row["seed"]
            for a in audit["attempts"]
        )
    ):
        raise ValueError("invalid C1 lineage, split or identity audit")


def prepare(archives: list[Path], output: Path, *, census: dict | None = None):
    """Return retained split counts and optionally populate the A23 exclusion census."""
    config = json.loads(
        (Path(__file__).resolve().parents[1] / "work/c1/c1_config.json").read_text()
    )
    blocked = blocked_seeds(config["source_blacklist"])
    excluded = []
    counts: Counter = Counter()
    assignments: dict = {}
    records: dict[str, list[str]] = {theme: [] for theme in PALETTES}
    seen: set[str] = set()
    with tarfile.open(output, "x:") as dst:
        for path in archives:
            with tarfile.open(path, "r:") as src:
                members = src.getmembers()
                if any(not item.isfile() for item in members) or len(
                    {item.name for item in members}
                ) != len(members):
                    raise ValueError("ambiguous archive members")
                stream = src.extractfile("pairs.jsonl")
                if stream is None:
                    raise ValueError("missing pairs.jsonl")
                for line in stream:
                    row = json.loads(line)
                    # Match across themes before strict training validation or copying any grid.
                    if not row.get("synthetic") and blacklisted(row, blocked):
                        excluded.append(
                            {
                                "reason": "source_blacklist",
                                "id": row["id"],
                                "theme": row["theme_id"],
                                "split": row["split"],
                                "seed": row["seed"],
                                "image_id": row.get("image_id"),
                                "source_sha256": row["pixel_sha256"]["source"],
                            }
                        )
                        continue
                    validate_row(row)
                    theme, split = row["theme_id"], row["split"]
                    if not re.fullmatch("[a-f0-9]{24}", row["id"]):
                        raise ValueError("invalid C1 pair ID")
                    if row["id"] in seen:
                        raise ValueError("duplicate C1 pair")
                    seen.add(row["id"])
                    for kind, value in (
                        ("group", row["identity_group"]),
                        ("source", row["pixel_sha256"]["source"]),
                    ):
                        if assignments.setdefault((kind, value), split) != split:
                            raise ValueError("identity-group or source split leakage")
                    counts[theme, split] += 1
                    for key in ("source", "teacher", "input", "reference", "clean"):
                        data = src.extractfile(row["files"][key])
                        if data is None:
                            raise ValueError("missing pair image")
                        blob = data.read()
                        with Image.open(io.BytesIO(blob)) as image:
                            if (
                                key in ("source", "teacher", "clean")
                                and pixel_hash(image) != row["pixel_sha256"][key]
                            ):
                                raise ValueError("pair pixel digest mismatch")
                        # Keep the pixel evidence locally. Upload only native training grids.
                        if key in ("source", "teacher"):
                            continue
                        name = f"pairs/{len(seen)}-{key}.png"
                        row["files"][key] = name
                        member = tarfile.TarInfo(name)
                        member.size = len(blob)
                        dst.addfile(member, io.BytesIO(blob))
                    records[theme].append(json.dumps(row))
        if census is not None:
            census.update(
                accepted=len(seen),
                excluded={"source_blacklist": len(excluded)},
                exclusions=excluded,
            )
        if not all(counts[t, s] for t in PALETTES for s in ("train", "validation")):
            raise ValueError("both C1 themes need train and validation rows")
        if sum(counts[t, "validation"] for t in PALETTES) < 12:
            raise ValueError("need 12 held-out C2 pairs")
        # Interleave the two banks so the review strips include both themes.
        lines = (
            line for group in zip_longest(*records.values()) for line in group if line
        )
        metadata = ("\n".join(lines) + "\n").encode()
        member = tarfile.TarInfo("pairs.jsonl")
        member.size = len(metadata)
        dst.addfile(member, io.BytesIO(metadata))
    for split in ("train", "validation"):
        with PairTarDataset(output, split) as dataset:
            for i in range(len(dataset)):
                dataset[i]
    return {f"{t}/{s}": n for (t, s), n in counts.items()}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archives", nargs=2, type=Path)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    manifest = Path(__file__).with_name("manifests") / "dinov2_small.manifest.json"
    validate_remote_manifest(
        json.loads(manifest.read_text()),
        "Apache-2.0",
        expected_model="DINOv2-S/14",
        expected_training_data="LVD-142M",
    )
    report: dict = {}
    report["split_counts"] = prepare(args.archives, args.output, census=report)
    print(json.dumps(report))
