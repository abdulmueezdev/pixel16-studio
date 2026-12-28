"""Preset routing for decoded, EXIF-oriented sRGB RGBA input."""

from collections.abc import Callable
from dataclasses import dataclass

import numpy as np

from . import detect, foreground
from .export import GRIDS, convert, grid_dimensions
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
    if _transparent(frame):
        return None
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
            coverage = np.where(_resize(mask, *rgb.shape[:2]) >= 0.5, 255, 0).astype(
                np.uint8
            )
            if (
                coverage.min() < 128 <= coverage.max()
                and (coverage.astype(float) * frame[..., 3] >= 255**2 / 2).any()
            ):
                return coverage
        except (RuntimeError, ValueError, TypeError, OSError):
            continue
    raise CutoutUnavailable("Supply transparent input or disable cutout")


def _transparent(frame):
    alpha = frame[..., 3]
    return alpha.min() < 128 <= alpha.max()


def _portrait_with_face(rgb, detector):
    h, w = rgb.shape[:2]
    side = min(h, w)
    left, top = (w - side) // 2, (h - side) // 2
    if detector is None:
        return top, left, side, None
    try:
        faces = np.asarray(detector(rgb), float).reshape(-1, 15)
    except (ValueError, RuntimeError, OSError, TypeError):
        return top, left, side, None
    candidates = []
    for row in faces:
        x, y, a, b = row[:4]
        if not np.isfinite(row).all() or min(a, b) <= 0 or a > w or b > h:
            continue
        distance = (x + a / 2 - w / 2) ** 2 + (y + b / 2 - h / 2) ** 2
        candidates.append(((-a * b, distance, y, x), row))
    if not candidates:
        return top, left, side, None
    face = min(candidates, key=lambda item: item[0])[1]
    fx, fy, fw, fh = face[:4]
    # Leave room for hair and shoulders before fitting the retained component.
    lo, hi = 0, w
    for _, other in candidates:
        ox, _, ow = other[:3]
        if ox + ow <= fx:
            lo = max(lo, int(np.ceil(ox + ow)))
        elif ox >= fx + fw:
            hi = min(hi, int(ox))
    side = min(side, hi - lo, max(1, round(1.7 * max(fw, fh))))
    left = int(np.clip(round(fx - (side - fw) / 2), lo, hi - side))
    top = int(np.clip(round(fy - 0.30 * fh), 0, h - side))
    y0 = float(np.clip((fy - top) / side, 0.0, 1.0))
    x0 = float(np.clip((fx - left) / side, 0.0, 1.0))
    y1 = float(np.clip((fy + fh - top) / side, 0.0, 1.0))
    x1 = float(np.clip((fx + fw - left) / side, 0.0, 1.0))
    face_roi = (y0, x0, y1, x1) if (y1 > y0 and x1 > x0) else None
    return top, left, side, face_roi


def _portrait(rgb, detector):
    return _portrait_with_face(rgb, detector)[:3]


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


def _rescue_dark_hair(crop_rgb, mask, face_roi):
    """Restore dark crown hair clipped when dark hair meets a dark background."""
    if mask is None or face_roi is None:
        return mask
    h, w = mask.shape
    y0, x0, y1, x1 = face_roi
    fh = y1 - y0
    fw = x1 - x0
    cy0 = max(0, int((y0 - 0.18 * fh) * h))
    cy1 = min(h, max(cy0 + 1, int((y0 + 0.04 * fh) * h)))
    cx0 = max(0, int((x0 + 0.12 * fw) * w))
    cx1 = min(w, max(cx0 + 1, int((x1 - 0.12 * fw) * w)))
    if (mask[cy0:cy1, cx0:cx1] >= 128).mean() >= 0.35:
        return mask
    yy, xx = np.indices((h, w), dtype=np.float32)
    ecx = (x0 + x1) * 0.5 * w
    ecy = (y0 + 0.26 * fh) * h
    rx = max(1.0, 0.68 * fw * w)
    ry = max(1.0, 0.56 * fh * h)
    dome = ((xx - ecx) / rx) ** 2 + ((yy - ecy) / ry) ** 2 <= 1.0
    luma = (
        crop_rgb[..., 0] * 0.2126
        + crop_rgb[..., 1] * 0.7152
        + crop_rgb[..., 2] * 0.0722
    ) / 255.0
    rescued = mask.copy()
    rescued[dome & (luma < 0.28)] = 255
    return rescued


def prepare_with_roi(
    frame,
    preset,
    grid_size,
    remove_bg,
    face_crop,
    models=Models(),
    *,
    framing="contain",
):
    """Return registered RGBA, optional byte coverage, and normalized face ROI."""
    if (
        frame.dtype != np.uint8
        or frame.ndim != 3
        or frame.shape[-1] != 4
        or not frame.size
        or preset not in GRIDS
        or framing not in ("contain", "cover")
        or (framing == "cover" and preset != "scene")
        or type(remove_bg) != bool
        or type(face_crop) != bool
        or (face_crop and preset != "avatar")
        or (remove_bg and preset == "scene")
    ):
        raise ValueError("Invalid framing controls or input")
    width, height = grid_dimensions(grid_size)
    h, w = frame.shape[:2]
    if preset == "avatar":
        y, x, s, face_roi = _portrait_with_face(frame[..., :3], models.yunet)
        detected = face_roi
        if not face_crop:
            y, x, s, face_roi = _portrait_with_face(frame[..., :3], None)
        cropped = frame[y : y + s, x : x + s]
        mask = _cutout(cropped, models) if remove_bg else None
        detect.record(frame, detected, mask)
        mask = _rescue_dark_hair(cropped[..., :3], mask, face_roi)
        if face_roi is not None and remove_bg:
            return foreground.fit(cropped, cropped[..., 3] if mask is None else mask, face_roi)
        return cropped, mask, face_roi
    mask = _cutout(frame, models) if remove_bg else None
    detect.record(frame, mask=mask)
    if preset == "icon":
        if mask is None and not _transparent(frame):
            raise ValueError("Icon requires transparent input")
        if mask is not None:
            frame = frame.copy()
            frame[..., 3] = np.rint(frame[..., 3] * (mask / 255)).astype(np.uint8)
        return _contain(frame, min(width, height)), None, None
    if framing == "cover":
        ch = min(h, max(1, round(w * height / width)))
        cw = min(w, max(1, round(h * width / height)))
        y, x = (h - ch) // 2, (w - cw) // 2
        frame = frame[y : y + ch, x : x + cw]
    result = frame.copy()
    alpha = result[..., 3:] / 255
    result[..., :3] = np.rint(result[..., :3] * alpha + CREAM * 255 * (1 - alpha))
    result[..., 3] = 255
    if framing == "contain" and w * height != h * width:
        # Fit inside the grid instead of padding an unbounded source panorama.
        scale = min(width / w, height / h)
        rh, rw = max(1, round(h * scale)), max(1, round(w * scale))
        fitted = _resize(result, rh, rw) if scale >= 1 else area(result, rh, rw).round()
        result = np.empty((height, width, 4), np.uint8)
        result[..., :3] = np.rint(CREAM * 255)
        result[..., 3] = 255
        y, x = (height - rh) // 2, (width - rw) // 2
        result[y : y + rh, x : x + rw] = fitted
    return result, None, None


def prepare(
    frame,
    preset,
    grid_size,
    remove_bg,
    face_crop,
    models=Models(),
    *,
    framing="contain",
):
    """Return registered RGBA and optional byte coverage for the requested grid."""
    return prepare_with_roi(
        frame, preset, grid_size, remove_bg, face_crop, models, framing=framing
    )[:2]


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
    theme_id="none",
    framing="contain",
):
    """Route decoded ConvertRequest fields to verified artifacts and diagnostic SSIM."""
    if type(dither_strength) not in (float, int):
        raise ValueError("Invalid dither strength")
    image, mask, face_roi = prepare_with_roi(
        frame, preset, grid_size, remove_bg, face_crop, models, framing=framing
    )
    # A crop of a larger source keeps the established area projection.
    width, height = grid_dimensions(grid_size)
    if frame.shape[0] < height and frame.shape[1] < width:
        image = _resize(image, height, width)
        if mask is not None:
            mask = _resize(mask, height, width)
    return convert(
        image,
        mask=mask,
        face_roi=face_roi,
        preset=preset,
        grid_size=grid_size,
        palette_id=palette_id,
        max_colors=max_colors,
        dither_strength=dither_strength,
        outline_mode=outline_mode,
        scale_factor=scale_factor,
        theme_id=theme_id,
    )
