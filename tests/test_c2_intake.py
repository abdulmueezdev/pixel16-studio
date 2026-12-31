"""Tiny C1-format archives exercise the actual C2 preparation and dataset reader."""

import io
import json
import tarfile
from collections import Counter

import pytest
from PIL import Image

from ml.c2_pairs import prepare
from ml.gen_pairs import pixel_hash
from ml.source_hygiene import BLOCKED


def archive(path, theme, rows):
    def add(name, blob):
        member = tarfile.TarInfo(name)
        member.size = len(blob)
        stream.addfile(member, io.BytesIO(blob))

    with tarfile.open(path, "w") as stream:
        records = []
        for i, (split, seed) in enumerate(rows):
            color = i + (100 if theme == "medieval" else 200)
            image = Image.new("RGBA", (8, 8), (color, 40, 95, 255))
            buffer = io.BytesIO()
            image.save(buffer, format="PNG")
            digest = pixel_hash(image)
            name = f"{color}.png"
            add(name, buffer.getvalue())
            records.append(
                {
                    "id": digest[:24],
                    "preset": "avatar",
                    "theme_id": theme,
                    "seed": seed,
                    "source_id": "cpu-fixture",
                    "license": "CC0-1.0",
                    "source_url": "https://example.org/fixture",
                    "attribution": "test",
                    "license_url": "https://creativecommons.org/publicdomain/zero/1.0/",
                    "identity_group": str(color),
                    "split": split,
                    "teacher": {
                        "lora": {
                            "theme_id": theme,
                            "license": "CreativeML Open RAIL++-M",
                            "sha256": "a" * 64,
                            "bank_sha256": "b" * 64,
                            "use_restrictions_included": True,
                        }
                    },
                    "identity_audit": {
                        "chosen": seed,
                        "attempts": [{"seed": seed, "pass": True}],
                    },
                    "pixel_sha256": dict.fromkeys(
                        ("source", "teacher", "clean"), digest
                    ),
                    "files": dict.fromkeys(
                        ("source", "teacher", "clean", "input", "reference"), name
                    ),
                }
            )
        add("pairs.jsonl", "\n".join(map(json.dumps, records)).encode())
    return records


def test_cross_theme_blacklist_keeps_approved_pairs(tmp_path):
    archives = []
    expected = {}
    for theme in ("medieval", "darkfantasy"):
        path = tmp_path / f"{theme}.tar"
        archives.append(path)
        rows = [("train", seed) for seed in (2294, 2297, 2312, 2376, 2457)]
        rows += [("validation", 5000 + i) for i in range(6)]
        for row in archive(path, theme, rows):
            if row["seed"] not in BLOCKED:
                expected[row["id"]] = row

    census = {}
    out = tmp_path / "c2.tar"
    counts = prepare(archives, out, census=census)
    assert census["accepted"] == 16
    assert census["excluded"] == {"source_blacklist": 6}
    assert {r["reason"] for r in census["exclusions"]} == {"source_blacklist"}
    assert Counter(r["seed"] for r in census["exclusions"]) == {
        2294: 2,
        2312: 2,
        2457: 2,
    }
    assert counts == {
        f"{t}/{s}": n
        for t in ("medieval", "darkfantasy")
        for s, n in (("train", 2), ("validation", 6))
    }
    with tarfile.open(out) as stream:
        assert len(stream.getnames()) == 1 + 3 * len(expected)
        for line in stream.extractfile("pairs.jsonl"):
            row = json.loads(line)
            original = expected.pop(row["id"])
            for key in ("input", "reference", "clean"):
                with Image.open(stream.extractfile(row["files"][key])) as image:
                    assert pixel_hash(image) == original["pixel_sha256"]["clean"]
            row["files"] = original["files"]
            assert row == original
    assert not expected


@pytest.mark.parametrize(
    ("split", "error"), [("train", "both C1 themes"), ("validation", "12 held-out")]
)
def test_c2_floors_apply_after_exclusion(tmp_path, split, error):
    paths = [tmp_path / "a.tar", tmp_path / "b.tar"]
    rows = [("train", 10)] + [("validation", i) for i in range(6)]
    archive(paths[0], "medieval", rows)
    rows[0 if split == "train" else 1] = (split, 2312)
    archive(paths[1], "darkfantasy", rows)
    with pytest.raises(ValueError, match=error):
        prepare(paths, tmp_path / "output.tar")
