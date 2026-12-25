"""Preset routing for decoded, EXIF-oriented sRGB RGBA input."""

from collections.abc import Callable
from dataclasses import dataclass

import numpy as np

from .export import GRIDS, convert
from .spatial import CREAM, area


class CutoutUnavailable(ValueError):
    code = "cutout_unavailable"


@dataclass(frozen=True)
class Models:
    """Loaded, provenance-checked adapters. Segmenters return normalized H×W masks."""

    birefnet: Callable | None = None
    isnet_cpu: Callable | None = None
    yunet: Callable | None = None

    @property
    def capabilities(self):
        return {
            "yunet": self.yunet is not None,
            "cutout": self.birefnet is not None or self.isnet_cpu is not None,
        }


def _resize(image, h, w):
    y, x = [
        ((np.arange(n) + 0.5) * m / n).astype(int) for n, m in zip((h, w), image.shape)
    ]
    return image[y[:, None], x]


def _cutout(frame, models):
    rgb = frame[..., :3]
    for model, lite in ((models.birefnet, True), (models.isnet_cpu, False)):
        if model is None:
            continue
        try:
            data = _resize(rgb, 512, 512).astype(np.float16) / 255 if lite else rgb
            mask = np.asarray(model(data), dtype=float)
            if (
                mask.shape != data.shape[:2]
                or not np.isfinite(mask).all()
                or mask.min() < 0
                or mask.max() > 1
            ):
                continue
            coverage = np.rint(_resize(mask, *rgb.shape[:2]) * 255).astype(np.uint8)
            if (
                coverage.min() < 128 <= coverage.max()
                and (coverage.astype(float) * frame[..., 3] >= 255**2 / 2).any()
            ):
                return coverage
        except (RuntimeError, ValueError, TypeError, OSError):
            continue
    if not _transparent(frame):
        raise CutoutUnavailable("Supply transparent input or disable cutout")
    return None


def _transparent(frame):
    alpha = frame[..., 3]
    return alpha.min() < 128 <= alpha.max()


def _portrait(rgb, detector):
    h, w = rgb.shape[:2]
    side = min(h, w)
    left, top = (w - side) // 2, (h - side) // 2
    if detector is None:
        return top, left, side
    try:
        faces = np.asarray(detector(rgb), float).reshape(-1, 15)
    except (ValueError, RuntimeError, OSError, TypeError):
        return top, left, side
    candidates = []
    for row in faces:
        x, y, a, b = row[:4]
        if not np.isfinite(row).all() or min(a, b) <= 0 or a > w or b > h:
            continue
        distance = (x + a / 2 - w / 2) ** 2 + (y + b / 2 - h / 2) ** 2
        candidates.append(((-a * b, distance, y, x), row))
    if candidates:
        face = min(candidates, key=lambda item: item[0])[1]
        cx, cy = face[4:14].reshape(5, 2).mean(axis=0)
        side = min(side, max(1, round(2 * max(face[2:4]))))
        left = int(np.clip(round(cx - side / 2), 0, w - side))
        top = int(np.clip(round(cy - side * 0.4), 0, h - side))
    return top, left, side


def _contain(frame, n):
    h, w = frame.shape[:2]
    # Bound the padded square even for very narrow panoramas.
    if max(h, w) > 4 * n:
        scale = 4 * n / max(h, w)
        alpha = frame[..., 3:] / 255
        reduced = area(
            np.dstack((frame[..., :3] * alpha, alpha)),
            max(1, round(h * scale)),
            max(1, round(w * scale)),
        )
        reduced[..., :3] /= reduced[..., 3:].clip(min=1e-12)
        reduced[..., 3] *= 255
        frame = reduced.round().astype(np.uint8)
        h, w = frame.shape[:2]
    side = max(h, w)
    margin = (side + n - 1) // n
    alpha = frame[..., 3]
    if (
        h != w
        or alpha[:margin].any()
        or alpha[-margin:].any()
        or alpha[:, :margin].any()
        or alpha[:, -margin:].any()
    ):
        side += 2 * ((side + n - 3) // (n - 2))
    out = np.zeros((side, side, 4), np.uint8)
    y, x = (side - h) // 2, (side - w) // 2
    out[y : y + h, x : x + w] = frame
    return out


def prepare(frame, preset, grid_size, remove_bg, face_crop, models=Models()):
    """Return registered RGBA and optional byte coverage for the requested grid."""
    if (
        frame.dtype != np.uint8
        or frame.ndim != 3
        or frame.shape[-1] != 4
        or not frame.size
        or grid_size not in GRIDS.get(preset, ())
        or type(remove_bg) != bool
        or type(face_crop) != bool
        or (face_crop and preset != "avatar")
        or (remove_bg and preset == "scene")
    ):
        raise ValueError("Invalid framing controls or input")
    h, w = frame.shape[:2]
    mask = _cutout(frame, models) if remove_bg else None
    if preset == "avatar":
        y, x, s = _portrait(frame[..., :3], models.yunet if face_crop else None)
        region = np.s_[y : y + s, x : x + s]
        return frame[region], None if mask is None else mask[region]
    if preset == "icon":
        if mask is None and not _transparent(frame):
            raise ValueError("Icon requires transparent input")
        if mask is not None:
            frame = frame.copy()
            frame[..., 3] = np.rint(frame[..., 3] * (mask / 255)).astype(np.uint8)
        return _contain(frame, int(grid_size.split("x")[0])), None
    ch, cw = min(h, max(1, round(w * 9 / 16))), min(w, max(1, round(h * 16 / 9)))
    y, x = (h - ch) // 2, (w - cw) // 2
    result = frame[y : y + ch, x : x + cw].copy()
    alpha = result[..., 3:] / 255
    result[..., :3] = np.rint(result[..., :3] * alpha + CREAM * 255 * (1 - alpha))
    result[..., 3] = 255
    return result, None


def render(
    frame,
    *,
    models=Models(),
    remove_bg,
    face_crop,
    preset,
    grid_size,
    palette_id,
    max_colors,
    dither_strength,
    outline_mode,
    scale_factor,
):
    """Route decoded ConvertRequest fields to verified artifacts and diagnostic SSIM."""
    if type(dither_strength) not in (float, int):
        raise ValueError("Invalid dither strength")
    image, mask = prepare(frame, preset, grid_size, remove_bg, face_crop, models)
    return convert(
        image,
        mask=mask,
        preset=preset,
        grid_size=grid_size,
        palette_id=palette_id,
        max_colors=max_colors,
        dither_strength=dither_strength,
        outline_mode=outline_mode,
        scale_factor=scale_factor,
    )
