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


def test_exemplar_bank_and_sprite_export_are_provenance_gated(tmp_path):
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
        forge_candidate(
            candidate, bank.parent / "medieval-scout.json", theme_id="medieval"
        )
    sprite_item = json.loads((output / "sprite-item.json").read_text())
    assert report["status"] == "EXPORT_GATES_PASS"
    assert sprite_item == {
        "id": "medieval-scout",
        "name": "Medieval Scout",
        "grid_size": "32x32",
        "palette": "Pixel16-Medieval-32",
        "file": "medieval-scout.png",
    }
    with Image.open(output / "medieval-scout.png") as sprite:
        assert sprite.size == (32, 32)
        assert set(sprite.getchannel("A").get_flattened_data()) <= {0, 255}


def test_exemplar_bank_rejects_game_asset_provenance(tmp_path):
    source_manifest = tmp_path / "sources.jsonl"
    source_manifest.write_text(
        json.dumps(_record(tmp_path, source_id="Eastward sprite")) + "\n"
    )
    with pytest.raises(ValueError, match="prohibited game or training source"):
        build_exemplar_bank(source_manifest, tmp_path / "bank")


@pytest.mark.parametrize("theme_id", ["medieval", "darkfantasy"])
def test_forge_generation_plan_is_original_and_l4_first(theme_id):
    template = Path("ml/themes/templates") / (
        "medieval-chibi.svg" if theme_id == "medieval" else "darkfantasy-tall.svg"
    )
    config = Path("ml/themes/lora") / f"{theme_id}.json"
    plan = validate_generation_plan(theme_id, template, config)
    assert plan["theme_id"] == theme_id
    assert plan["lora_config"]["device_policy"] == "L4-first-T4-fallback"


def test_recipe_clearance(tmp_path):
    from ml.themes.clearance import PINS, screen, verify_pins

    assert not verify_pins()
    with pytest.raises(ValueError, match="missing"):
        verify_pins(tmp_path)
    for banned in [
        "plus-face",
        "FaceID",
        "PhotoMaker",
        "PuLID",
        "InstantID",
        "OpenPose",
        "LPC",
        "ConsiStory",
        "StoryDiffusion",
        *PINS["denied"],
    ]:
        with pytest.raises(ValueError, match="prohibited"):
            screen({"alias": [banned]})


def test_hero_selection_and_cleanup():
    from ml.themes.hero import SCALES, best
    from ml.themes.identity import audit, remove_key

    raw = Image.new("RGB", (16, 16), "#FF00FF")
    raw.paste("#654321", (2, 2, 14, 14))
    raw.putpixel((7, 7), (255, 0, 255))
    raw.putpixel((2, 3), (180, 45, 100))
    clean = remove_key(raw, "medieval")
    assert clean.getpixel((0, 0)) == (0, 0, 0, 0)
    assert clean.getpixel((7, 7)) == (255, 0, 255, 255)
    assert clean.getpixel((2, 3)) == clean.getpixel((3, 3))
    colors = {"skin": [0.5], "hair": [0.25]}
    assert not audit(clean, colors, dict(colors, hair=[0.34]))["pass"]
    for stage, floor in [("portrait", 0.72), ("body", 0.65)]:
        assert SCALES[stage]["up"]["block_0"][1] == 0
        scores = iter([floor - 0.01, floor + 0.03, floor])
        _, report = best(
            stage,
            lambda n: raw,
            lambda img: (img, colors, None),
            lambda a, b, scores=scores: next(scores),
            raw,
            colors,
            "medieval",
            7,
        )
        assert report["chosen"] == 8
        assert [r["pass"] for r in report["attempts"]] == [False, True, True]


def test_lora_dry_run(tmp_path):
    from ml.themes.train_lora import train

    manifest = tmp_path / "rows.jsonl"
    manifest.write_text(json.dumps(_record(tmp_path)))
    bank = build_exemplar_bank(manifest, tmp_path / "bank")
    base = tmp_path / "base"
    base.mkdir()
    (base / "test").write_bytes(b"test")
    proof = tmp_path / "license.json"
    proof.write_text(
        json.dumps(
            {
                "license": "CreativeML Open RAIL++-M",
                "use_restrictions_included": True,
                "repo_id": "stabilityai/stable-diffusion-xl-base-1.0",
                "files": [
                    {"path": "test", "sha256": hashlib.sha256(b"test").hexdigest()}
                ],
            }
        )
    )
    report = train("medieval", bank, base, proof, tmp_path / "output")
    assert not report["gpu_allocated"] and not (tmp_path / "output").exists()
    assert report["config"]["checkpoints"] == [450, 600, 750]


@pytest.mark.parametrize(("theme", "ratio"), [("medieval", 3), ("darkfantasy", 6)])
def test_cc0_full_body_pose(theme, ratio):
    import numpy as np

    from ml.forge import canny_edges, full_body
    from ml.themes.exemplars import silhouette

    pose = full_body(theme)
    assert pose.size == (1024, 1024)
    assert silhouette(pose, theme) == ratio
    assert pose.tobytes() == full_body(theme).tobytes()
    edges = canny_edges(pose)
    assert edges.mode == "RGB" and edges.size == pose.size
    assert set(np.unique(edges)) == {0, 255}
    assert edges.getbbox()[1] > 76 and edges.getbbox()[3] < 948


def test_trimmed_hero_slots():
    import numpy as np

    from engine.color import oklab
    from ml.themes.identity import colors, prompt_slots

    pixels = np.array(
        [[[161, 82, 41]] * 8 + [[0, 0, 0], [255, 255, 255]]], dtype=np.uint8
    )
    palette = colors(
        Image.fromarray(pixels),
        {k: np.ones((1, 10), bool) for k in ("skin", "hair", "collar")},
    )
    for part, lab in palette.items():
        np.testing.assert_allclose(lab, oklab(pixels[0, 0] / 255.0))
        assert part in prompt_slots(palette)
