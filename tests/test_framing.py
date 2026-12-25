import numpy as np
import pytest
from test_engine import MOCK, decode, fixture, options

from engine.export import GRIDS, convert
from engine.framing import CutoutUnavailable, Models, prepare, render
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
    result, _ = render(
        f, **dict(MOCK["formFields"][preset], grid_size=grid, scale_factor=2)
    )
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
    "faces,x,y,s",
    [
        ([], 16, 0, 64),
        ([face(0, 0, 16)], 0, 0, 32),
        ([face(40, 24, 16), face(70, 24, 20)], 56, 18, 40),
        ([face(0, 0, 16), face(40, 24, 16)], 32, 19, 32),
        ([face(56, 24, 16), face(24, 24, 16)], 16, 19, 32),
    ],
)
def test_registration(faces, x, y, s):
    f = (
        np.arange(64 * 96 * 4, dtype=np.uint8)
        .reshape(96, 64, 4)
        .transpose(1, 0, 2)
        .copy()
    )
    f[..., 3] = 255
    mask = np.indices(f.shape[:2]).sum(0) % 2
    image, m = prepare(
        f,
        "avatar",
        "32x32",
        True,
        True,
        Models(None, lambda rgb: mask, lambda rgb: faces),
    )
    assert np.array_equal(image, f[y : y + s, x : x + s])
    assert np.array_equal(m, mask[y : y + s, x : x + s] * 255)


@pytest.mark.parametrize(
    "preset,change",
    [
        ("scene", {"remove_bg": True}),
        ("icon", {"face_crop": True}),
        ("avatar", {"face_crop": 1}),
        ("avatar", {"dither_strength": False}),
        ("scene", {"dither_strength": 0.14}),
        ("icon", {"outline_mode": "none"}),
        ("avatar", {"grid_size": "16x16"}),
        ("scene", {"max_colors": 33}),
    ],
)
def test_rejection(preset, change):
    opts = MOCK["formFields"][preset]
    with pytest.raises(ValueError):
        render(fixture(preset, opts["grid_size"]), **dict(opts, **change))


@pytest.mark.parametrize(
    "case", ["center", "edge", "masked", "icon", "scene", "opaque"]
)
def test_framed_calibration(case):
    preset = (
        "scene" if case == "opaque" else case if case in ("icon", "scene") else "avatar"
    )
    grid = GRIDS[preset][0]
    f = fixture(preset, grid).repeat(3, 0).repeat(3, 1)
    if preset == "avatar":
        left = 0 if case == "edge" else 24
        f = np.pad(f, ((0, 0), (left, 48 - left), (0, 0)), mode="edge")
    if case == "scene":
        f[:9, :, 3] = 0
    models = Models(
        None,
        lambda rgb: np.any(rgb != rgb[0, 24], axis=2),
        lambda rgb: [face(20, 14, 48)],
    )
    image, mask = prepare(f, preset, grid, case == "masked", case == "edge", models)
    result, score = convert(image, mask=mask, **options(preset, grid))
    rgb = decode(result)[..., :3] / 255
    ref, _, visible = collapse(image, rgb.shape[0], rgb.shape[1], mask)

    def measure(a):
        return ssim(ref, a, visible)

    missing = rgb.copy()
    if preset == "avatar":
        missing[15:18, 9:24] = rgb[19, 16]
    elif preset == "icon":
        missing[6:11, 6:11] = rgb[5, 5]
    else:
        missing[:, 32:74] = rgb[:, 20:21]
    failures = [measure(np.roll(rgb, k, axis=1)) for k in (rgb.shape[1] // 4, 1)]
    failures.append(measure(missing))
    if not visible.all():
        interior = visible.copy()
        for axis in (0, 1):
            for k in (-1, 1):
                interior &= np.roll(visible, k, axis)
        failures.append(measure(np.where(interior[..., None], rgb, CREAM)))
    print(case, score, failures)
    assert score >= SSIM_FLOORS[preset] > max(failures)


def test_lite_and_contain():
    source = np.full((20, 40, 4), 255, np.uint8)

    def lite(data):
        return np.indices(data.shape[:2])[1] < 256

    image, _ = prepare(source, "icon", "16x16", True, False, Models(lite))
    assert image.shape == (46, 46, 4)
    assert np.count_nonzero(image[..., 3]) == 400
    render(source, models=Models(lite), **MOCK["formFields"]["icon"])
    scene, _ = prepare(source * 0, "scene", "160x90", False, False)
    assert scene.shape == (20, 36, 4)
    assert (scene == [247, 243, 234, 255]).all()
