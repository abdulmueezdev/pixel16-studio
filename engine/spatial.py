import numpy as np
from numpy.lib.stride_tricks import sliding_window_view

from .color import linear

CREAM = np.array([247, 243, 234]) / 255
LUMA = np.array([0.2126, 0.7152, 0.0722])

# First float above each maximum structural failure in TASK-02 (avatar recalibrated in TASK-10).
SSIM_FLOORS = {
    "avatar": 0.8901706384198982,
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


def _cel_smooth(rgb, alpha, passes=3, sigma=0.10):
    """Mask-aware edge-preserving 8-neighbor bilateral smoothing in normalized RGB."""
    cur = rgb.astype(np.float32, copy=True)
    vis = (alpha[..., 0] >= 0.5).astype(np.float32)
    inv_2sig2 = 0.5 / (sigma * sigma)
    pad_rgb = np.pad(cur, ((1, 1), (1, 1), (0, 0)), mode="edge")
    pad_vis = np.pad(vis, ((1, 1), (1, 1)), mode="constant", constant_values=0.0)
    h, w = cur.shape[:2]
    offsets = (
        (-1, 0, 1.0),
        (1, 0, 1.0),
        (0, -1, 1.0),
        (0, 1, 1.0),
        (-1, -1, 0.7),
        (-1, 1, 0.7),
        (1, -1, 0.7),
        (1, 1, 0.7),
    )
    for _ in range(passes):
        acc = cur.copy()
        wsum = np.ones((h, w), np.float32)
        for dy, dx, spatial_w in offsets:
            nb = pad_rgb[1 + dy : 1 + dy + h, 1 + dx : 1 + dx + w]
            diff = nb - cur
            wt = (
                spatial_w
                * pad_vis[1 + dy : 1 + dy + h, 1 + dx : 1 + dx + w]
                * np.exp(-np.sum(diff * diff, axis=-1) * inv_2sig2)
            )
            acc += nb * wt[..., None]
            wsum += wt
        cur = acc / wsum[..., None]
        if passes > 1:
            pad_rgb[1:-1, 1:-1] = cur
            pad_rgb[0, 1:-1] = cur[0]
            pad_rgb[-1, 1:-1] = cur[-1]
            pad_rgb[:, 0] = pad_rgb[:, 1]
            pad_rgb[:, -1] = pad_rgb[:, -2]
    return cur.astype(np.float64)


def _clean_avatar_mask(visible, face_roi=None):
    """Keep the face-overlapping component and fill enclosed transparent holes."""
    h, w = visible.shape
    seen = np.zeros((h, w), bool)
    comps: list[tuple[list[tuple[int, int]], bool]] = []
    ry0 = rx0 = 0
    ry1 = rx1 = -1
    if face_roi is not None:
        y0, x0, y1, x1 = face_roi
        ry0, rx0 = max(0, int(y0 * h)), max(0, int(x0 * w))
        ry1, rx1 = min(h - 1, int(y1 * h)), min(w - 1, int(x1 * w))
    for r in range(h):
        for c in range(w):
            if not visible[r, c] or seen[r, c]:
                continue
            stack = [(r, c)]
            seen[r, c] = True
            pixels = []
            touches_face = False
            while stack:
                cr, cc = stack.pop()
                pixels.append((cr, cc))
                if ry0 <= cr <= ry1 and rx0 <= cc <= rx1:
                    touches_face = True
                for nr, nc in ((cr - 1, cc), (cr + 1, cc), (cr, cc - 1), (cr, cc + 1)):
                    if 0 <= nr < h and 0 <= nc < w and visible[nr, nc] and not seen[nr, nc]:
                        seen[nr, nc] = True
                        stack.append((nr, nc))
            comps.append((pixels, touches_face))
    if not comps:
        return visible
    face_comps = [px for px, hit in comps if hit]
    chosen = max(face_comps if face_comps else [px for px, _ in comps], key=len)
    cleaned = np.zeros((h, w), bool)
    for cr, cc in chosen:
        cleaned[cr, cc] = True
    # Flood exterior background from border pixels; unreached False pixels are holes.
    exterior = np.zeros((h, w), bool)
    stack = []
    for r in range(h):
        for c in (0, w - 1):
            if not cleaned[r, c] and not exterior[r, c]:
                exterior[r, c] = True
                stack.append((r, c))
    for c in range(w):
        for r in (0, h - 1):
            if not cleaned[r, c] and not exterior[r, c]:
                exterior[r, c] = True
                stack.append((r, c))
    while stack:
        cr, cc = stack.pop()
        for nr, nc in ((cr - 1, cc), (cr + 1, cc), (cr, cc - 1), (cr, cc + 1)):
            if 0 <= nr < h and 0 <= nc < w and not cleaned[nr, nc] and not exterior[nr, nc]:
                exterior[nr, nc] = True
                stack.append((nr, nc))
    return ~exterior


def collapse(frame, h, w, mask=None, *, cel_shade=False, face_roi=None):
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
    if cel_shade and mask is not None and not visible.all():
        visible = _clean_avatar_mask(visible, face_roi)
    reference = area(rgb * alpha, h, w) / coverage.clip(min=1e-12)
    if cel_shade and (frame.shape[0] > h or frame.shape[1] > w):
        sh, sw = min(frame.shape[0], h * 3), min(frame.shape[1], w * 3)
        work_alpha = area(alpha, sh, sw)
        work_rgb = area(rgb * alpha, sh, sw) / work_alpha.clip(min=1e-12)
        rgb = _cel_smooth(work_rgb, work_alpha)
        alpha = work_alpha
        del work_rgb
    smooth = rgb * alpha
    # CIE Lab L* guides spatial contrast only. Masked neighbors carry no weight.
    y = linear(rgb) @ LUMA
    light = np.where(y > 0.008856, 116 * np.cbrt(y) - 16, 903.3 * y)
    del y
    mass = alpha.copy()
    dark = rgb.copy()
    low = light.copy()
    for axis in (0, 1):
        if rgb.shape[axis] <= 1:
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
        0.32 * contrast * min(1, max(0, min(len(alpha) / h, alpha.shape[1] / w) - 1))
    )
    dark -= smooth
    dark *= expansion
    smooth += dark
    del dark, low, mass, contrast, expansion
    # Retain extreme tones in high-contrast cells during reduction.
    local = area(light[..., None] * alpha, h, w) / area(alpha, h, w).clip(min=1e-12)
    iy, ix = [
        np.floor((np.arange(n) + 0.5) * m / n).astype(int)
        for n, m in zip(alpha.shape, (h, w))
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
