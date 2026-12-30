"""Run 5 geometry, matte, style and stage control regressions."""

import numpy as np
import pytest
from PIL import Image

from ml.c1_artifacts import downloads
from ml.c1_scope import selected_stages
from ml.forge import full_body, mannequin
from ml.prepare_smoke_sources import canny_edges
from ml.themes.exemplars import curate, template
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


@pytest.mark.parametrize("theme", ["medieval", "darkfantasy"])
def test_c1_style_prompt(theme):
    prompt = prompt_for(theme, "archer", "body")
    lead = {
        "medieval": "warm earthy ochre, terracotta, leather, brass trim, dark plum outlines",
        "darkfantasy": "deep crimson, obsidian, bone, tarnished silver, old gold accents",
    }
    assert prompt.startswith(lead[theme])
    assert "gray" not in prompt and "solid contrasting backdrop" in prompt
    assert "magenta" not in prompt and "green" not in prompt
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


@pytest.mark.parametrize("theme", ["medieval", "darkfantasy"])
@pytest.mark.parametrize(("kind", "scale"), [("bust", 12), ("body", 4)])
def test_c1_neutral_canvas_and_scale(theme, kind, scale):
    native = Image.new("RGBA", GRIDS[kind], "#193049")
    native.putpixel((7, 11), (106, 82, 43, 255))
    canvas = training_canvas(native, theme)
    gray = (224, 224, 224)
    expected = Image.new("RGB", (1024, 1024), gray)
    w, h = native.width * scale, native.height * scale
    expected.paste(
        native.convert("RGB").resize((w, h), Image.Resampling.NEAREST),
        ((1024 - w) // 2, (1024 - h) // 2),
    )
    assert canvas.tobytes() == expected.tobytes()


def test_c1_component_threshold(monkeypatch):
    from ml.c1_scope import profile
    from ml.themes.identity import centered_components

    monkeypatch.delenv("C1_RAW_PER_THEME", raising=False)
    monkeypatch.delenv("C1_MIN_COMPONENT_FRAC", raising=False)
    assert profile()["C1_RAW_PER_THEME"] == 130
    assert profile()["C1_MIN_COMPONENT_FRAC"] == 0.15
    mask = np.zeros((100, 100), bool)
    mask[20:70, 10:40] = True
    mask[20:70, 60:88] = True
    assert np.array_equal(centered_components(mask, {}), mask)
    mask[20, 10] = False
    with pytest.raises(ValueError, match="blob_crop"):
        centered_components(mask, {})
    monkeypatch.setenv("C1_MIN_COMPONENT_FRAC", "0.05")
    assert profile()["C1_MIN_COMPONENT_FRAC"] == 0.10
    assert np.array_equal(centered_components(mask, {}), mask)
    monkeypatch.setenv("C1_MIN_COMPONENT_FRAC", "0.8")
    assert profile()["C1_MIN_COMPONENT_FRAC"] == 0.20


@pytest.mark.parametrize(
    "capability, expected", [((7, 5), "fp16"), ((8, 0), "bf16"), ((8, 9), "bf16")]
)
def test_lora_native_precision(capability, expected):
    from unittest.mock import Mock

    from ml.themes.train_lora import _training_dtype

    torch = Mock(spec=["cuda", "float16", "bfloat16"], float16="fp16", bfloat16="bf16")
    torch.cuda = Mock(spec=["get_device_capability"])
    torch.cuda.get_device_capability.return_value = capability
    assert _training_dtype(torch) == expected


def test_c1_restore_only_enclosed_bust_pixels():
    frame = Image.new("RGB", (100, 100), "white")
    frame.paste("#98122c", (15, 15, 85, 85))
    mask = np.zeros((100, 100), dtype=bool)
    mask[15:85, 15:85] = True
    mask[40:60, 40:60] = False
    mask[70:, 40:60] = False
    for kind in ("bust", "body"):
        sprite = curate(frame, "darkfantasy", kind, {}, segment=lambda rgb: mask)
        assert sprite.getpixel((50, 75))[3] == 0
        assert sprite.getpixel((50, 50)) == (
            (152, 18, 44, 255) if kind == "bust" else (0, 0, 0, 0)
        )


def test_native_integrity_before_compositing():
    sprite = Image.new("RGBA", GRIDS["body"])
    sprite.paste("#423561", (20, 20, 70, 220))
    sprite.paste("#423561", (90, 50, 92, 110))
    with pytest.raises(ValueError, match="fragmented"):
        training_canvas(sprite, "darkfantasy")
    sprite.paste("#423561", (70, 60, 90, 64))
    training_canvas(sprite, "darkfantasy")


def test_bust_control_has_neck_and_tapered_shoulders():
    pose = mannequin({"template": template("darkfantasy")}, bust=True)
    mask = np.asarray(pose.crop(pose.getbbox()))[..., 3] > 0
    widths = mask.sum(axis=1)
    assert widths[int(len(mask) * 0.60)] < widths[len(mask) // 4]
    assert widths[-1] < widths.max() // 2


def test_c1_secular_prompts_and_exact_olive_slots():
    import re

    from ml.themes.style import ROLES

    triggers = {"saint", "holy", "icon", "portrait", "medallion", "shrine", "illuminated", "halo", "sacred", "altar", "arch", "frame"}
    for theme in ("medieval", "darkfantasy"):
        for index in range(160):
            kind = "bust" if index % 2 else "body"
            prompt = prompt_for(theme, ROLES[index % len(ROLES)], kind, index=index)
            words = set(re.findall("[a-z]+", prompt.lower()))
            assert not words & triggers
            forced = theme == "medieval" and index % 5 == 0
            garment = "cloak" if kind == "bust" else "tunic"
            assert prompt.startswith(f"olive green {garment}, warm earthy ochre") == forced
            assert ("olive" in words) == forced


def test_c1_lightning_uses_positive_prompt_only(monkeypatch):
    from types import SimpleNamespace
    from unittest.mock import Mock

    from ml import teachers

    teacher = object.__new__(teachers.SDXLLightningAdapterTeacher)
    teacher.pipeline = Mock(_execution_device="cpu")
    teacher.strength = 1.0
    teacher.adapter_conditioning_scale = 0.8
    frame = Image.new("RGB", (32, 32))
    teacher.pipeline.return_value = SimpleNamespace(images=frame)
    monkeypatch.setattr(teachers, "decode_latents", lambda pipe, image: image)
    prompt = prompt_for("medieval", "scout", "body", index=0)
    teacher.generate(frame, frame, prompt=prompt, seed=2026)
    kwargs = teacher.pipeline.call_args.kwargs
    assert kwargs["prompt"] == prompt and kwargs["guidance_scale"] == 0.0
    assert not any(key.startswith("negative_prompt") for key in kwargs)
