import base64
import re
from io import BytesIO

import numpy as np
import png

from .color import project
from .spatial import collapse, ssim

GRIDS = {
    "avatar": ("32x32", "48x48", "64x64"),
    "icon": ("16x16", "24x24"),
    "scene": ("160x90", "256x144", "320x180"),
}


def grid_dimensions(grid):
    """Parse a decimal grid and return validated width and height."""
    if not isinstance(grid, str) or not re.fullmatch(
        r"^\d{1,3}x\d{1,3}$", grid, re.ASCII
    ):
        raise ValueError("Invalid grid")
    w, h = map(int, grid.split("x"))
    if not (8 <= w <= 512 and 8 <= h <= 512 and w * h <= 262144):
        raise ValueError("Invalid grid")
    return w, h


def verify(native, scaled, table, k, h, w, n):
    """Raise ValueError for invalid RGBA pairs and return used palette indices."""
    if (
        n not in (2, 3, 4, 8)
        or native.shape != (h, w, 4)
        or scaled.shape != (h * n, w * n, 4)
        or native.dtype != np.uint8
        or scaled.dtype != np.uint8
    ):
        raise ValueError("Invalid dimensions or bytes")
    if not np.all(scaled.reshape(h, n, w, n, 4) == native[:, None, :, None, :]):
        raise ValueError("Broken replication")
    visible = native[..., 3] == 255
    if not visible.any() or native[~visible].any():
        raise ValueError("Invalid alpha or hidden RGB")
    colors = set(map(tuple, native[visible, :3]))
    used = [i for i, c in enumerate(table) if tuple(c) in colors]
    if len(used) != len(colors) or len(colors) > k:
        raise ValueError("Invalid palette or budget")
    return used


def encode(image):
    stream = BytesIO()
    h, w, _ = image.shape
    png.Writer(w, h, greyscale=False, alpha=True).write(
        stream, image.reshape(h, -1)
    )
    return base64.b64encode(stream.getvalue()).decode("ascii")


def hex_file(manifest):
    """Serialize ordered manifest swatches for .hex download."""
    return "".join(c[1:] + "\n" for c in manifest["palette_hex"])


def convert(
    frame,
    *,
    preset,
    grid_size,
    max_colors,
    scale_factor=4,
    palette_id="Pixel16-32",
    dither_strength=0,
    outline_mode="none",
    mask=None,
    face_roi=None,
    student=None,
    theme_id="none",
):
    """Convert framed uint8 RGBA and optional byte mask to artifacts and diagnostic SSIM."""
    k, n = max_colors, scale_factor
    if (
        frame.ndim != 3
        or frame.shape[-1] != 4
        or frame.dtype != np.uint8
        or not frame.size
        or preset not in GRIDS
        or type(n) != int
        or n not in (2, 3, 4, 8)
    ):
        raise ValueError("Invalid frame, grid or scale")
    w, h = grid_dimensions(grid_size)
    lower = {"avatar": 12, "icon": 6, "scene": 24}[preset]
    if type(k) != int or not lower <= k <= 64:
        raise ValueError("Invalid budget")
    outline = outline_mode == "sel-out"
    if (
        outline_mode not in ("none", "sel-out")
        or (preset == "icon" and not outline)
        or (preset == "scene" and outline)
        or (
            dither_strength != 0
            and (preset != "scene" or not 0.15 <= dither_strength <= 0.30)
        )
    ):
        raise ValueError("Invalid projection controls")
    ref, rgb, visible = collapse(
        frame, h, w, mask, cel_shade=(preset == "avatar"), face_roi=face_roi
    )
    if preset == "scene" and not visible.all():
        raise ValueError("Scene requires flattened input")
    if preset == "icon" and (visible[[0, -1]].any() or visible[:, [0, -1]].any()):
        raise ValueError("Missing transparent margin")
    if student is not None:
        rgb = student(np.where(visible[..., None], rgb, 0), preset, theme_id)
        if (
            rgb.shape != ref.shape
            or not np.isfinite(rgb).all()
            or rgb.min() < 0
            or rgb.max() > 1
        ):
            raise ValueError("Invalid native student RGB")
    face_mask = None
    if preset == "avatar" and face_roi is not None:
        y0, x0, y1, x1 = face_roi
        ry0, rx0 = max(0, int(np.floor(y0 * h))), max(0, int(np.floor(x0 * w)))
        ry1, rx1 = min(h, int(np.ceil(y1 * h))), min(w, int(np.ceil(x1 * w)))
        if ry1 > ry0 and rx1 > rx0:
            face_mask = np.zeros((h, w), bool)
            face_mask[ry0:ry1, rx0:rx1] = True
    ids, table = project(
        rgb,
        visible,
        k,
        palette_id,
        dither_strength,
        outline,
        preset=preset,
        face_mask=face_mask,
        theme_id=theme_id,
    )
    native = np.zeros((h, w, 4), np.uint8)
    native[visible, :3] = table[ids[visible]]
    native[visible, 3] = 255
    scaled = native.repeat(n, 0).repeat(n, 1)
    used = verify(native, scaled, table, k, h, w, n)
    colors = ["#" + bytes(table[i]).hex().upper() for i in used]
    manifest = {
        "preset": preset,
        "grid_size": grid_size,
        "scale_factor": n,
        "palette_id": palette_id,
        "max_colors": k,
        "palette_hex": colors,
    }
    score = ssim(ref, native[..., :3] / 255, visible)
    return {
        "native_1x_png": encode(native),
        "scaled_nx_png": encode(scaled),
        "palette_hex": colors,
        "manifest": manifest,
    }, score
