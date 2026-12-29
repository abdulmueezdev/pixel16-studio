"""Run 5 geometry, matte, style and stage control regressions."""

import numpy as np
import pytest
from PIL import Image

from ml.c1_artifacts import downloads
from ml.c1_scope import selected_stages
from ml.forge import full_body, mannequin
from ml.prepare_smoke_sources import canny_edges
from ml.themes.exemplars import template
from ml.themes.identity import KEYS, remove_key
from ml.themes.style import GRIDS, prompt_for, snap, training_canvas


@pytest.fixture(autouse=True)
def synthetic_mask(monkeypatch):
    # Flat test frames deliberately exercise the degenerate-mask fallback.
    monkeypatch.setattr(
        "ml.themes.identity.isnet", lambda: lambda rgb: np.zeros(rgb.shape[:2])
    )


@pytest.mark.parametrize("kind", ["medieval", "darkfantasy", "bust"])
def test_c1_canny_safe_box(kind, monkeypatch):
    monkeypatch.delenv("C1_FIGURE_HEIGHT_FRAC", raising=False)
    pose = (
        mannequin({"template": template("medieval")}, bust=True)
        if kind == "bust"
        else full_body(kind)
    )
    x, y, r, b = pose.getbbox()
    assert (
        b - y == round(0.78 * 1024)
        and abs(x + r - 1024) <= 1
        and abs(y + b - 1024) <= 1
    )
    x, y, r, b = canny_edges(pose).getbbox()
    assert max(r - x, b - y) <= 0.85 * 1024 and min(x, y, 1024 - r, 1024 - b) >= 64


@pytest.mark.parametrize(("value", "expected"), [("0.4", 0.70), (".98", 0.85)])
def test_c1_height_clamp(monkeypatch, value, expected):
    monkeypatch.setenv("C1_FIGURE_HEIGHT_FRAC", value)
    _, top, _, bottom = full_body("medieval").getbbox()
    assert bottom - top == round(1024 * expected)


def frame():
    img = Image.new("RGB", (100, 100), KEYS["medieval"])
    img.paste("#336699", (20, 20, 80, 80))
    return img


def test_c1_chroma_speckles():
    image = frame()
    image.paste("#fa01fb", (45, 45, 55, 55))
    assert (
        remove_key(image, "medieval").tobytes()
        == remove_key(frame(), "medieval").tobytes()
    )


def test_c1_clean_matte_bytes():
    expected = Image.new("RGBA", (100, 100))
    expected.paste("#336699", (20, 20, 80, 80))
    assert remove_key(frame(), "medieval").tobytes() == expected.tobytes()


def test_c1_heavy_bleed():
    image = frame()
    image.paste("#ff00ff", (42, 42, 58, 58))
    with pytest.raises(ValueError, match="chroma_contamination"):
        remove_key(image, "medieval")


@pytest.mark.parametrize("kind", GRIDS)
def test_c1_snap_idempotent_zero_mixel(kind):
    sprite = Image.new("RGBA", (320, 320))
    sprite.paste("#423561", (122, 40, 188, 280))
    sprite.paste("#fedcab", (133, 70, 151, 111))
    native = snap(sprite, kind)
    assert (
        native.size == GRIDS[kind] and snap(native, kind).tobytes() == native.tobytes()
    )
    canvas = training_canvas(native, "medieval")
    assert canvas.size == (1024, 1024)
    pixels = np.asarray(canvas)
    assert np.all(
        pixels.reshape(256, 4, 256, 4, 3) == pixels[::4, ::4][:, None, :, None, :]
    )
    assert set(np.unique(np.asarray(native)[..., 3])) == {0, 255}


@pytest.mark.parametrize(
    ("theme", "field"), [("medieval", "magenta"), ("darkfantasy", "green")]
)
def test_c1_style_prompt(theme, field):
    prompt = prompt_for(theme, "archer", "body")
    assert prompt.startswith(f"uniform flat solid bright {field} background,")
    assert "single centered full-body figure" in prompt and "archer" in prompt
    assert "no " not in prompt and "#" not in prompt
    import re

    assert len(re.findall(r"[A-Za-z]+|[0-9]|[^\w\s]", prompt)) <= 40


def test_c1_stage_selection(monkeypatch):
    monkeypatch.setenv("C1_STAGES", "exemplars,lora")
    assert selected_stages() == ("exemplars", "lora")
    monkeypatch.setenv("C1_STAGES", "lora,invalid")
    with pytest.raises(ValueError, match="C1_STAGES"):
        selected_stages()


def test_c1_aborted_download_inventory():
    report = {
        "stages": [{"name": "1/3 medieval exemplars", "status": "failed"}],
        "medieval": {"raw_samples": ["2026.png"]},
        "artifacts": [
            "medieval/raw/2026.png",
            "medieval/rejects.json",
            "darkfantasy/training.json",
            "medieval.tar",
            "../x",
        ],
    }
    assert set(downloads(report)) == {"medieval/raw/2026.png", "medieval/rejects.json"}
