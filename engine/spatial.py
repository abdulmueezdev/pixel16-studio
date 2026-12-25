import numpy as np
from numpy.lib.stride_tricks import sliding_window_view

from .color import linear

CREAM = np.array([247, 243, 234]) / 255
LUMA = np.array([0.2126, 0.7152, 0.0722])

# First float above each maximum structural failure in TASK-02.
SSIM_FLOORS = {
    "avatar": 0.8276064572765718,
    "icon": 0.8944220200894524,
    "scene": 0.8044620169399483,
}


def area(image, h, w):
    """Integrate piecewise constant samples over fractional destination cells."""
    for axis, n in enumerate((h, w)):
        rows = np.moveaxis(image, axis, 0)
        if len(rows) == n:
            continue
        edges = np.linspace(0, len(rows), n + 1)
        i = edges.astype(int)
        total = np.concatenate([np.zeros_like(rows[:1]), rows.cumsum(axis=0)])
        integral = (
            total[i] + rows[i.clip(max=len(rows) - 1)] * (edges - i)[:, None, None]
        )
        image = np.moveaxis(np.diff(integral, axis=0) * (n / len(rows)), 0, axis)
    return image


def collapse(frame, h, w, mask=None):
    """Return area reference, contrast-reduced RGB and intersected native visibility."""
    rgb = frame[..., :3] / 255
    alpha = frame[..., 3:] / 255
    if mask is not None:
        if mask.shape != frame.shape[:2] or mask.dtype != np.uint8:
            raise ValueError("Expected byte coverage")
        alpha *= mask[..., None] / 255
    coverage = area(alpha, h, w)
    visible = coverage[..., 0] >= 0.5
    if not visible.any():
        raise ValueError("Empty subject")
    smooth = rgb * alpha
    reference = area(smooth, h, w) / coverage.clip(min=1e-12)
    # CIE Lab L* guides spatial contrast only. Masked neighbors carry no weight.
    y = linear(rgb) @ LUMA
    light = np.where(y > 0.008856, 116 * np.cbrt(y) - 16, 903.3 * y)
    del y
    mass = alpha.copy()
    dark = rgb.copy()
    low = light.copy()
    for axis in (0, 1):
        if frame.shape[axis] <= 1:
            continue
        for step in (-1, 1):
            if axis == 0:
                dst: tuple[slice, slice] = (
                    (slice(1, None), slice(None))
                    if step == 1
                    else (slice(None, -1), slice(None))
                )
                src: tuple[slice, slice] = (
                    (slice(None, -1), slice(None))
                    if step == 1
                    else (slice(1, None), slice(None))
                )
            else:
                dst = (
                    (slice(None), slice(1, None))
                    if step == 1
                    else (slice(None), slice(None, -1))
                )
                src = (
                    (slice(None), slice(None, -1))
                    if step == 1
                    else (slice(None), slice(1, None))
                )
            neighbor = light[src]
            weight = alpha[src].copy()
            pick = (neighbor < low[dst]) & (weight[..., 0] >= 0.5)
            dark[dst][pick] = rgb[src][pick]
            low[dst][pick] = neighbor[pick]
            weight *= np.exp(-(((neighbor - light[dst]) / 10) ** 2))[..., None]
            for c in range(3):
                smooth[dst][..., c] += weight[..., 0] * rgb[src][..., c]
            mass[dst] += weight
    del rgb
    smooth /= mass.clip(min=1e-12)
    contrast = ((light - low - 12) / 55).clip(0, 1)[..., None]
    expansion = (
        0.32 * contrast * min(1, max(0, min(len(frame) / h, frame.shape[1] / w) - 1))
    )
    dark -= smooth
    dark *= expansion
    smooth += dark
    del dark, low, mass, contrast, expansion
    # Retain extreme tones in high-contrast cells during reduction.
    local = area(light[..., None] * alpha, h, w) / coverage.clip(min=1e-12)
    iy, ix = [
        np.floor((np.arange(n) + 0.5) * m / n).astype(int)
        for n, m in zip(frame.shape, (h, w))
    ]
    weights = alpha * (1 + abs(light[..., None] - local[iy[:, None], ix]) / 40)
    smooth *= weights
    reduced = area(smooth, h, w) / area(weights, h, w).clip(min=1e-12)
    return reference, reduced, visible


def ssim(reference, result, visible):
    """Mean valid-window population SSIM for normalized native RGB under one mask."""

    def mean(x):
        return sliding_window_view(x, (7, 7)).mean(axis=(-2, -1))

    x, y = [np.where(visible[..., None], a, CREAM) @ LUMA for a in (reference, result)]
    a, b = mean(x), mean(y)
    cov = mean(x * y) - a * b
    variance = mean(x * x) + mean(y * y) - a * a - b * b
    score = (
        (2 * a * b + 0.0001)
        * (2 * cov + 0.0009)
        / ((a * a + b * b + 0.0001) * (variance + 0.0009))
    ).mean()
    if not np.isfinite(score):
        raise ValueError("Invalid SSIM")
    return float(np.clip(score, -1, 1))
