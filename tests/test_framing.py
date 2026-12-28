import numpy as np
import pytest
from test_engine import MOCK, decode, fixture, options

from engine.export import GRIDS, convert
from engine.framing import CutoutUnavailable, Models, prepare, prepare_with_roi, render
from engine.spatial import CREAM, SSIM_FLOORS, collapse, ssim


def face(x, y, size):
    return [x, y, size, size] + [x + size / 2, y + size / 2] * 5 + [0.99]


@pytest.mark.parametrize(
    "preset,grid", [(p, g) for p, grids in GRIDS.items() for g in grids]
)
def test_smoke(preset, grid):
    f = fixture(preset, grid)
    if preset == "scene":
        f[:10, :, 3] = 0
    opts = dict(MOCK["formFields"][preset], grid_size=grid, scale_factor=2)
    if preset == "avatar":
        opts["remove_bg"] = False
    result, _ = render(f, **opts)
    native = decode(result)
    assert native.shape == f.shape
    assert set(np.unique(native[..., 3])) <= {0, 255}
    assert np.array_equal(
        decode(result, "scaled_nx_png"), native.repeat(2, 0).repeat(2, 1)
    )
    if preset == "scene":
        assert native[..., 3].min() == 255
    if preset == "icon":
        assert not native[[0, -1], :, 3].any() and not native[:, [0, -1], 3].any()


def test_avatar_cutout_64_sel_out():
    f = fixture("avatar", "64x64")
    y, x = np.indices((64, 64))
    fg = ((x - 32) / 22) ** 2 + ((y - 34) / 26) ** 2 < 1.0
    models = Models(None, lambda rgb: fg.astype(np.float32))
    result, score = render(
        f,
        models=models,
        **dict(MOCK["formFields"]["avatar"], grid_size="64x64", max_colors=20),
    )
    assert np.isfinite(score)
    native = decode(result)
    assert native.shape == (64, 64, 4)
    assert set(np.unique(native[..., 3])) == {0, 255}
    assert "#0E1326" in result["palette_hex"]


@pytest.mark.parametrize("bad", [None, np.nan, 0, 1])
def test_recovery(bad):
    f = fixture("icon", "16x16")
    opaque = f.copy()
    opaque[..., 3] = 255

    def lite(data):
        assert data.shape == (512, 512, 3) and data.dtype == np.float16
        return None if bad is None else np.full((512, 512), bad)

    models = Models(lite, lambda rgb: f[..., 3] / 255)
    assert models.capabilities == {"cutout": True, "yunet": False}
    opts = MOCK["formFields"]["icon"]
    assert render(opaque, models=models, **opts) == render(f, **opts)
    with pytest.raises(CutoutUnavailable):
        render(opaque, models=Models(lite), **opts)
    with pytest.raises(ValueError):
        render(opaque, **dict(opts, remove_bg=False))


@pytest.mark.parametrize(
    "faces,x,y,s,has_roi",
    [
        ([], 16, 0, 64, False),
        ([face(0, 0, 16)], 0, 0, 27, True),
        ([face(40, 24, 16), face(70, 24, 20)], 62, 18, 34, True),
        ([face(0, 0, 16), face(40, 24, 16)], 34, 19, 27, True),
        ([face(56, 24, 16), face(24, 24, 16)], 18, 19, 27, True),
    ],
)
def test_registration(faces, x, y, s, has_roi):
    f = (
        np.arange(64 * 96 * 4, dtype=np.uint8)
        .reshape(96, 64, 4)
        .transpose(1, 0, 2)
        .copy()
    )
    f[..., 3] = 255
    image, m, roi = prepare_with_roi(
        f,
        "avatar",
        "32x32",
        True,
        True,
        Models(None, lambda rgb: np.indices(rgb.shape[:2]).sum(0) % 2, lambda rgb: faces),
    )
    assert np.array_equal(image, f[y : y + s, x : x + s])
    assert np.array_equal(m, (np.indices((s, s)).sum(0) % 2) * 255)
    if has_roi:
        assert roi is not None and len(roi) == 4
        assert all(0.0 <= v <= 1.0 for v in roi)
        assert roi[2] > roi[0] and roi[3] > roi[1]
    else:
        assert roi is None


@pytest.mark.parametrize(
    "preset,change",
    [
        ("scene", {"remove_bg": True}),
        ("icon", {"face_crop": True}),
        ("avatar", {"face_crop": 1}),
        ("avatar", {"dither_strength": False}),
        ("scene", {"dither_strength": 0.14}),
        ("icon", {"outline_mode": "none"}),
        ("avatar", {"grid_size": "7x16"}),
        ("scene", {"max_colors": 65}),
    ],
)
def test_rejection(preset, change):
    opts = MOCK["formFields"][preset]
    with pytest.raises(ValueError):
        render(fixture(preset, opts["grid_size"]), **dict(opts, **change))


@pytest.mark.parametrize(
    "case", ["center", "edge", "masked", "avatar48", "avatar64", "icon", "scene", "opaque"]
)
def test_framed_calibration(case):
    preset = (
        "scene" if case == "opaque" else case if case in ("icon", "scene") else "avatar"
    )
    grid = (
        "48x48"
        if case == "avatar48"
        else "64x64"
        if case == "avatar64"
        else GRIDS[preset][0]
    )
    f = fixture(preset, grid).repeat(3, 0).repeat(3, 1)
    if preset == "avatar":
        left = 0 if case == "edge" else 24
        f = np.pad(f, ((0, 0), (left, 48 - left), (0, 0)), mode="edge")
    if case == "scene":
        f[:9, :, 3] = 0
    face_box = face(12, 12, 56) if case == "edge" else face(20, 14, 48)
    models = Models(
        None,
        lambda rgb: np.any(rgb != rgb[0, 0], axis=2),
        lambda rgb: [face_box],
    )
    image, mask = prepare(f, preset, grid, case == "masked", case == "edge", models)
    opts = dict(options(preset, grid))
    if preset == "avatar":
        opts.update(palette_id="Pixel16-32", outline_mode="none")
    result, score = convert(image, mask=mask, **opts)
    rgb = decode(result)[..., :3] / 255
    ref, _, visible = collapse(image, rgb.shape[0], rgb.shape[1], mask)

    def measure(a):
        return ssim(ref, a, visible)

    missing = rgb.copy()
    if preset == "avatar":
        h = rgb.shape[0]
        missing[
            round(15 * h / 32) : round(18 * h / 32),
            round(9 * h / 32) : round(24 * h / 32),
        ] = rgb[round(19 * h / 32), h // 2]
    elif preset == "icon":
        missing[6:11, 6:11] = rgb[5, 5]
    else:
        missing[:, 32:74] = rgb[:, 20:21]
    shift = max(1, rgb.shape[1] // 32) if preset == "avatar" else 1
    failures = [measure(np.roll(rgb, k, axis=1)) for k in (rgb.shape[1] // 4, shift)]
    missing_score = measure(missing)
    if not visible.all():
        interior = visible.copy()
        for axis in (0, 1):
            for k in (-1, 1):
                interior &= np.roll(visible, k, axis)
        failures.append(measure(np.where(interior[..., None], rgb, CREAM)))
    if preset == "avatar" and rgb.shape[0] > 32:
        # Fixed 7x7 native SSIM windows weight a small proportional eye band less at 48/64px.
        print(case, grid, score, failures, missing_score)
        assert score >= SSIM_FLOORS[preset] > max(failures)
        assert score > missing_score
    else:
        failures.append(missing_score)
        print(case, grid, score, failures)
        assert score >= SSIM_FLOORS[preset] > max(failures)


def test_lite_and_contain():
    source = np.full((20, 40, 4), 255, np.uint8)

    def lite(data):
        return np.indices(data.shape[:2])[1] < 256

    image, _ = prepare(source, "icon", "16x16", True, False, Models(lite))
    assert image.shape == (46, 46, 4)
    assert np.count_nonzero(image[..., 3]) == 400
    render(source, models=Models(lite), **MOCK["formFields"]["icon"])
    scene, _ = prepare(source * 0, "scene", "160x90", False, False, framing="cover")
    assert scene.shape == (20, 36, 4)
    assert (scene == [247, 243, 234, 255]).all()
