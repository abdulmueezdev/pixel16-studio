import base64
import hashlib

import numpy as np
import pytest
from test_api import check, post
from test_engine import MOCK, fixture

from engine import color, framing, theme
from engine.export import grid_dimensions

# Native and scaled PNG bytes captured at 3c8bc68.
BASELINE = {
    "avatar": (
        "aea4b4612b035885d9ca90686869366c7dd94665f91881b233529019adc54f85",
        "46fad7f0debaa44ab9921143f1e57bfd53ca0783c1da809f78563eb3491768ff",
    ),
    "icon": (
        "200573c7c17aae4343c715dcdccb69ec81ba5ed2059538ee98145d65b7ed5a70",
        "6b283026798790873c7adaa9be6491c26e1177d1efd1a0a9954bf6c3779b1d17",
    ),
    "scene": (
        "ef2876cc4ad0e09f1811f2b4d162ee3d48771d45381184257d9ab2c9cce6e61e",
        "4b32b7833380022f272691d1717b3a071b8020941fa55b1b34d870842c6ac868",
    ),
}


@pytest.mark.parametrize("preset", BASELINE)
def test_legacy_bytes(preset):
    fields = dict(MOCK["formFields"][preset], remove_bg=False, theme_id="none")
    frame = fixture(preset, fields["grid_size"])
    if preset == "scene":
        frame = frame[:, :125]
        fields["framing"] = "cover"
    result, _ = framing.render(frame, **fields)
    assert (
        tuple(
            hashlib.sha256(base64.b64decode(result[key])).hexdigest()
            for key in ("native_1x_png", "scaled_nx_png")
        )
        == BASELINE[preset]
    )
    assert result["manifest"] == {
        key: fields[key]
        for key in ("preset", "grid_size", "scale_factor", "palette_id", "max_colors")
    } | {"palette_hex": result["palette_hex"]}


def test_locked_distances():
    for table in MOCK["listPalettes"]["palettes"][:3]:
        lab = color.oklab(color.brand(table["id"]) / 255)
        distances = np.linalg.norm(lab[:, None] - lab, axis=-1)
        assert distances[np.triu_indices(32, 1)].min() >= 0.03


def test_grades():
    lab = np.array([[0.3, 0, 0], [0.82, 0.04, 0.15]])
    warm = theme.grade(lab, "medieval")
    dark = theme.grade(lab, "darkfantasy")
    assert warm[0, 0] > lab[0, 0] > dark[0, 0]
    assert warm[0, 2] > 0
    np.testing.assert_array_equal(dark[1], lab[1])


@pytest.mark.parametrize("style,index", [("medieval", 2), ("darkfantasy", 1)])
def test_independent_theme_and_palette(style, index):
    palette = MOCK["listPalettes"]["palettes"][index]
    fields = {
        "palette_id": palette["id"],
        "framing": "contain",
        "scale_factor": 3,
        "max_colors": 64,
    }
    result = check(post("scene", theme_id=style, **fields), 200)
    assert set(result["palette_hex"]) <= set(palette["colors"])
    assert (
        result["native_1x_png"] != check(post("scene", **fields), 200)["native_1x_png"]
    )


def test_scene_default_contains_both_edges():
    frame = np.full((80, 20, 4), 255, np.uint8)
    frame[0, :, :3], frame[-1, :, :3] = color.brand()[:2]
    scene, _ = framing.prepare(frame, "scene", "160x80", False, False)
    np.testing.assert_array_equal(scene[:, 70:90], frame)
    assert (scene[:, :70] == [247, 243, 234, 255]).all()
    assert (scene[:, 90:] == [247, 243, 234, 255]).all()


def test_grid_bounds():
    assert grid_dimensions("512x512") == (512, 512)
    for n in (7, 513, 519):
        for grid in (f"{n}x8", f"8x{n}"):
            with pytest.raises(ValueError):
                grid_dimensions(grid)


def test_grading_limits_and_feature_protection():
    lab = np.array([[0., 0., 0.], [0.18, 0.09, 0.0], [1., 0., 0.], [0.5, .15, .04]])
    warm = theme.grade(lab, "medieval")
    assert warm[:, 0].min() >= .20 and warm[:, 0].max() <= .95
    dark = theme.grade(lab, "darkfantasy")
    assert np.linalg.norm(dark[1, 1:]) <= .05
    np.testing.assert_array_equal(dark[-1], lab[-1])
    light = np.full((20, 20), .5)
    light[:, 15:] = .9
    visible = np.ones_like(light, bool)
    face = np.zeros_like(visible)
    face[2:18, 3:13] = True
    allowed = theme.smooth(light, visible, face)
    assert not allowed[:, 14:16].any()
    assert allowed[4, 6] and not allowed[9, 6] and not allowed[14, 6]


def test_palette_distributions():
    warm, dark = [color.oklab(color.brand(name) / 255) for name in color.THEMED]
    assert .19 < warm[:, 0].min() < .21
    assert .11 < dark[:, 0].min() < .13
    chroma = np.linalg.norm(dark[:, 1:], axis=1)
    assert .025 < np.median(chroma) < .04 and .17 < chroma.max() < .19
