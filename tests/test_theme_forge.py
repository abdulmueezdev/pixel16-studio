from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pytest
from PIL import Image

from ml.forge import forge_candidate, validate_generation_plan
from ml.themes.bank import CURATION_CHECKS, build_exemplar_bank, validate_bank_manifest


def _record(root: Path, *, source_id: str = "cc0-mannequin") -> dict:
    image_path = root / "base.png"
    Image.new("RGBA", (32, 32), (120, 100, 80, 255)).save(image_path)
    return {
        "id": "medieval-scout",
        "file": image_path.name,
        "theme_id": "medieval",
        "source_id": source_id,
        "source_url": "https://example.org/cc0/base.png",
        "license_url": "https://creativecommons.org/publicdomain/zero/1.0/",
        "attribution": "CC0 mannequin base",
        "license": "CC0-1.0",
        "sha256": hashlib.sha256(image_path.read_bytes()).hexdigest(),
        "model": "SDXL-Lightning",
        "model_source_url": "https://example.org/sdxl-lightning",
        "model_revision": "c" * 40,
        "model_license": "CreativeML Open RAIL++-M",
        "use_restrictions_included": True,
        "curation": {check: True for check in CURATION_CHECKS},
    }


def test_exemplar_bank_and_gallery_export_are_provenance_gated(tmp_path):
    record = _record(tmp_path)
    source_manifest = tmp_path / "sources.jsonl"
    source_manifest.write_text(json.dumps(record) + "\n")
    bank = build_exemplar_bank(source_manifest, tmp_path / "bank")
    assert len(validate_bank_manifest(bank)) == 1

    candidate = tmp_path / "base.png"
    output = tmp_path / "bundle"
    report = forge_candidate(
        candidate,
        tmp_path / "bank" / "medieval-scout.json",
        theme_id="medieval",
        output_dir=output,
    )
    candidate.write_bytes(b"unreviewed replacement")
    with pytest.raises(ValueError, match="candidate digest"):
        forge_candidate(candidate, bank.parent / "medieval-scout.json", theme_id="medieval")
    gallery_item = json.loads((output / "gallery-item.json").read_text())
    assert report["status"] == "EXPORT_GATES_PASS"
    assert gallery_item == {
        "id": "medieval-scout",
        "name": "Medieval Scout",
        "grid_size": "32x32",
        "palette": "Pixel16-Medieval-32",
        "asset_url": "/assets/predefined-avatars/medieval-scout.png",
    }
    with Image.open(output / "medieval-scout.png") as sprite:
        assert sprite.size == (32, 32)
        assert set(sprite.getchannel("A").get_flattened_data()) <= {0, 255}


def test_exemplar_bank_rejects_game_asset_provenance(tmp_path):
    source_manifest = tmp_path / "sources.jsonl"
    source_manifest.write_text(json.dumps(_record(tmp_path, source_id="Eastward sprite")) + "\n")
    with pytest.raises(ValueError, match="prohibited game or training source"):
        build_exemplar_bank(source_manifest, tmp_path / "bank")


@pytest.mark.parametrize("theme_id", ["medieval", "darkfantasy"])
def test_forge_generation_plan_is_original_and_cpu_only(theme_id):
    template = Path("ml/themes/templates") / (
        "medieval-chibi.svg" if theme_id == "medieval" else "darkfantasy-tall.svg"
    )
    config = Path("ml/themes/lora") / f"{theme_id}.json"
    plan = validate_generation_plan(theme_id, template, config)
    assert plan["theme_id"] == theme_id
    assert plan["lora_config"]["device_policy"] == "cpu-dry-run-only"
