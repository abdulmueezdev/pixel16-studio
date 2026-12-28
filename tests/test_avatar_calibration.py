import numpy as np
from test_engine import decode, fixture, options
from test_framing import face

from engine.export import convert
from engine.framing import Models, prepare_with_roi
from engine.spatial import CREAM, SSIM_FLOORS, collapse, ssim


def calibrate(n, case):
    grid = f"{n}x{n}"
    f = fixture("avatar", grid).repeat(3, 0).repeat(3, 1)
    left = 0 if case == "edge" else n
    if case == "edge":
        f = f[:, n // 4 :]
    f = np.pad(f, ((0, 0), (left, 2 * n - left), (0, 0)), mode="edge")
    box = face(left + 0.45 * n - (n // 4 if case == "edge" else 0), 0.45 * n, 2.1 * n)
    models = Models(
        None, lambda rgb: np.any(rgb != rgb[0, 0], axis=2), lambda rgb: [box]
    )
    image, mask, roi = prepare_with_roi(
        f, "avatar", grid, case == "masked", True, models
    )
    opts = dict(options("avatar", grid), palette_id="Pixel16-32", outline_mode="none")
    result, score = convert(image, mask=mask, face_roi=roi, **opts)
    rgb = decode(result)[..., :3] / 255
    ref, _, vis = collapse(image, n, n, mask)

    def measure(x):
        return float(ssim(ref, x, vis))

    failed = [measure(np.roll(rgb, k, axis=1)) for k in (1, n // 4)]
    y0, x0, y1, x1 = roi
    y, x = np.indices(vis.shape)
    u = ((x + 0.5) / n - x0) / (x1 - x0)
    v = ((y + 0.5) / n - y0) / (y1 - y0)
    missing = rgb.copy()
    skin = rgb[int(n * (y0 + 0.63 * (y1 - y0))), int(n * (x0 + 0.5 * (x1 - x0)))]
    for region in [
        (abs(v - 0.5) < 0.10) & (abs(abs(u - 0.5) - 0.22) < 0.10),
        (abs(v - 0.77) < 0.09) & (abs(u - 0.5) < 0.18),
    ]:
        assert (rgb[region] != skin).any()
        missing[region] = skin
    failed.append(measure(missing))
    if not vis.all():
        assert np.count_nonzero(vis.any(axis=1)) >= 0.85 * n
        inside = vis.copy()
        for axis in (0, 1):
            for k in (-1, 1):
                inside &= np.roll(vis, k, axis)
        failed.append(measure(np.where(inside[..., None], rgb, CREAM)))
    print(n, case, score, failed)
    return score, max(failed)


def test_avatar_separation():
    scores = [
        calibrate(n, c) for n in (32, 48, 64) for c in ("center", "edge", "masked")
    ]
    weakest = min(s[0] for s in scores)
    worst = max(s[1] for s in scores)
    assert worst < weakest
    assert SSIM_FLOORS["avatar"] == np.nextafter(worst, 1.0)


def test_neighbor_and_detached_mask():
    f = np.zeros((100, 160, 4), np.uint8)
    f[..., 3] = 255
    f[:, 91:, 0] = 255

    def segment(rgb):
        m = np.zeros(rgb.shape[:2], bool)
        m[6:-6, 8:-8] = True
        m[1:3, 10:12] = True
        return m

    image, mask, roi = prepare_with_roi(
        f,
        "avatar",
        "32x32",
        True,
        True,
        Models(None, segment, lambda rgb: [face(40, 24, 48), face(91, 27, 40)]),
    )
    assert not image[..., 0].any()
    assert mask.any() and not mask[0].any()
    assert np.count_nonzero(mask.any(axis=1)) >= 0.85 * len(mask)
    assert roi[2] > roi[0]
