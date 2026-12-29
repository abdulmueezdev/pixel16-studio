"""C2 themed avatar retraining on an already provisioned runtime. CPU checks by default."""

import argparse
import io
import json
import re
import tarfile
from collections import Counter
from pathlib import Path

import torch
from PIL import Image

from engine.spatial import SSIM_FLOORS
from ml.gen_pairs import PALETTES, DINOv2IdentityFloor, _verify_source, pixel_hash
from ml.losses import DinoPatchDistance, PatchDiscriminator
from ml.model import NAFNetSmall
from ml.remote_weights import ensure_remote_directory, validate_remote_manifest
from ml.teachers import sha256_file
from ml.themes.clearance import screen
from ml.train_student import PairTarDataset, _palette_promotion_gate, train

EPOCHS = 50


def validate_row(row):
    """Require C1 attribution, adapter lineage and a passing chosen identity audit."""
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


def prepare(archives: list[Path], output: Path):
    """Combine C1 tars without extracting arbitrary paths or changing held-out assignments."""
    counts: Counter = Counter()
    assignments: dict = {}
    records: list[str] = []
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
                    validate_row(row)
                    theme, split = row["theme_id"], row["split"]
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
                        name = f"pairs/{len(records)}-{key}.png"
                        row["files"][key] = name
                        member = tarfile.TarInfo(name)
                        member.size = len(blob)
                        dst.addfile(member, io.BytesIO(blob))
                    records.append(json.dumps(row))
        if not all(counts[t, s] for t in PALETTES for s in ("train", "validation")):
            raise ValueError("both C1 themes need train and validation rows")
        metadata = ("\n".join(records) + "\n").encode()
        member = tarfile.TarInfo("pairs.jsonl")
        member.size = len(metadata)
        dst.addfile(member, io.BytesIO(metadata))
    for split in ("train", "validation"):
        with PairTarDataset(output, split) as dataset:
            for i in range(len(dataset)):
                dataset[i]
    return {f"{t}/{s}": n for (t, s), n in counts.items()}


def gate(report):
    avatar = report["validation"]["by_preset"]["avatar"]
    palette = _palette_promotion_gate(report["validation"], report["v1_reference"])
    return {
        **palette,
        "avatar_floor": SSIM_FLOORS["avatar"],
        "max_border_dL": 0.03,
        "pass": bool(
            palette["pass"]
            and avatar["ssim"] >= SSIM_FLOORS["avatar"]
            and avatar["max_border_dL"] <= 0.03
        ),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archives", nargs="+", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    manifest = Path(__file__).with_name("manifests") / "dinov2_small.manifest.json"
    parser.add_argument("--execute", action="store_true")
    args = parser.parse_args()
    if args.execute and not torch.cuda.is_available():
        raise RuntimeError("C2 execution needs an existing GPU runtime")
    validate_remote_manifest(
        json.loads(manifest.read_text()),
        "Apache-2.0",
        expected_model="DINOv2-S/14",
        expected_training_data="LVD-142M",
    )
    args.output.mkdir(parents=True, exist_ok=False)
    archive = args.output / "pairs.tar"
    counts = prepare(args.archives, archive)
    report: dict = {
        "counts": counts,
        "epochs": EPOCHS,
        "sha256": sha256_file(archive),
        "status": "CPU_READY",
    }
    print(json.dumps(report), flush=True)
    if args.execute:
        bundle = args.output / "dinov2-small"
        ensure_remote_directory(
            bundle,
            manifest,
            "Apache-2.0",
            expected_model="DINOv2-S/14",
            expected_training_data="LVD-142M",
        )
        dino = DinoPatchDistance(DINOv2IdentityFloor(bundle, manifest, "cuda").model)
        torch.manual_seed(2026)
        report.update(
            train(
                archive,
                model=NAFNetSmall(),
                discriminator=PatchDiscriminator(),
                dino=dino,
                device=torch.device("cuda"),
                epochs=EPOCHS,
                batch_size=16,
                checkpoint_dir=args.output / "checkpoints",
                themed_avatars=True,
            )
        )
        report["promotion_gate"] = gate(report)
        report["status"] = (
            "REVIEW_REQUIRED" if report["promotion_gate"]["pass"] else "HELD"
        )
    (args.output / "report.json").write_text(json.dumps(report, indent=2))
    print(json.dumps(report), flush=True)


if __name__ == "__main__":
    main()
