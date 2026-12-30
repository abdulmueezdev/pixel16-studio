"""Exercise both the downloaded tar-only handoff and an unpacked C1 bank."""

import json
import tarfile

import pytest
from PIL import Image

from ml.c1_artifacts import pack_bank
from ml.prepare_smoke_sources import LIGHTNING_REV
from ml.stage_colab import extract_data
from ml.teachers import sha256_file
from ml.themes.exemplars import template, training_rows
from work.c1.bank_audit_swap import swap


@pytest.fixture
def bank(tmp_path):
    rows = []
    for index in range(83):
        name = f"medieval-{index:03d}"
        path = tmp_path / f"{name}.png"
        Image.new("RGB", (32, 32), (index, 30, 100)).save(path)
        rows.append(
            {
                "id": name,
                "file": path.name,
                "sha256": sha256_file(path),
                "seed": 2026 + index,
                "theme_id": "medieval",
                "max_cosine": 0.25,
                "caption": f"character {index}",
            }
        )
    data = {
        "theme": "medieval",
        "training_only": True,
        "raw": 84,
        "template_sha256": sha256_file(template("medieval")),
        "teacher": {
            "lightning_unet": {
                "revision": LIGHTNING_REV,
                "license": "CreativeML Open RAIL++-M",
            }
        },
        "sprites": rows[:80],
        "reserves": rows[80:],
        "rejected": {"2109": "duplicate"},
    }
    manifest = tmp_path / "training.json"
    manifest.write_text(json.dumps(data))
    return manifest


@pytest.mark.parametrize("packed", [True, False])
def test_swap_rebuilds_training_handoff(bank, packed):
    root = bank.parent
    if packed:
        pack_bank(bank, training_rows(bank))
        for path in root.glob("*.png"):
            path.unlink()
    assert swap(root, ["medieval-079", "r1c2"]) == {
        "medieval-001": "medieval-080",
        "medieval-079": "medieval-081",
    }
    data = json.loads(bank.read_text())
    assert data["rejected"] == {
        "2027": "halo_frame",
        "2105": "halo_frame",
        "2109": "duplicate",
    }
    assert (
        data["census"]
        == json.loads((root / "rejects.json").read_text())
        == {
            "generated": 84,
            "curated": 80,
            "reserves": 1,
            "rejected": {"halo_frame": 2, "duplicate": 1},
        }
    )
    with Image.open(root / "exemplar_contact_medieval.png") as sheet:
        assert sheet.size == (1600, 1280)
        assert sheet.getpixel((240, 80)) == (80, 30, 100)
        assert sheet.getpixel((1599, 1279)) == (81, 30, 100)
    resume = root / "resume"
    extract_data(str(root / "bank.tar"), str(resume))
    rows = training_rows(resume / "training.json")
    assert rows == data["sprites"]
    assert rows[1]["caption"] == "character 80"
    assert not (resume / "medieval-001.png").exists()
    assert swap(root, ["r8c10"]) == {"medieval-081": "medieval-082"}
    with tarfile.open(root / "bank.tar") as archive:
        assert len(archive.getnames()) == 81


@pytest.mark.parametrize(
    "flags",
    [
        [],
        ["r0c1"],
        ["medieval-082"],
        ["r1c1", "medieval-000"],
        ["r1c1", "r1c2", "r1c3", "r1c4"],
    ],
)
def test_swap_invalid_request_preserves_bank(bank, flags):
    before = bank.read_bytes()
    with pytest.raises(ValueError):
        swap(bank.parent, flags)
    assert bank.read_bytes() == before
    assert not (bank.parent / "bank.tar").exists()


def test_swap_rejects_corrupt_reserve(bank):
    (bank.parent / "medieval-080.png").write_bytes(b"bad")
    with pytest.raises(ValueError, match="invalid training sprite"):
        swap(bank.parent, ["r1c1"])
    assert not (bank.parent / "rejects.json").exists()
