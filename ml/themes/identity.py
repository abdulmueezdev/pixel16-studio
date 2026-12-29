"""Local MediaPipe masks, prompt colors and sprite audits."""

from collections import deque
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage

from engine.color import oklab
from ml.c1_scope import chroma_limit
from ml.prepare_smoke_sources import canny_edges

SCALES = {
    "portrait": {
        "down": {"block_1": [0.35, 0.35], "block_2": [0.55, 0.70]},
        "mid": 0.55,
        "up": {"block_0": [0.35, 0.0, 0.25]},
    },
    "body": {
        "down": {"block_1": [0.25, 0.25], "block_2": [0.45, 0.20]},
        "mid": 0.50,
        "up": {"block_0": [0.30, 0.0, 0.20]},
    },
}

KEYS = {"medieval": "#FF00FF", "darkfantasy": "#00FF88"}


BACKDROPS = {"medieval": "bright magenta", "darkfantasy": "bright green"}


def purge_chroma(rgb, matte, distance):
    """Propagate the nearest clean RGB through the matte in four-connected layers."""
    dirty = matte & (distance < chroma_limit())
    if not dirty.any():
        return
    if dirty.sum() > 0.06 * matte.sum():
        raise ValueError("chroma_contamination")
    frontier = deque(
        zip(*np.nonzero(matte & ~dirty & ndimage.binary_dilation(dirty)), strict=True)
    )
    while frontier:
        y, x = frontier.popleft()
        for j, i in ((y - 1, x), (y + 1, x), (y, x - 1), (y, x + 1)):
            if dirty[j, i]:
                rgb[j, i] = rgb[y, x]
                dirty[j, i] = False
                frontier.append((j, i))
    if dirty.any():
        raise ValueError("chroma_contamination")


def remove_key(image, theme, tolerance=0.12):
    """Remove the dominant border-connected matte, purging enclosed backdrop spill."""
    if theme not in BACKDROPS or not 0.08 <= tolerance <= 0.15:
        raise ValueError("invalid matte parameters")
    rgb = np.array(image.convert("RGB"))
    ring = np.zeros(rgb.shape[:2], dtype=bool)
    ring[[0, -1]] = True
    ring[:, [0, -1]] = True
    median = np.median(rgb[ring], axis=0)
    distance = np.linalg.norm(oklab(rgb / 255.0) - oklab(median / 255.0), axis=-1)
    labels, _ = ndimage.label(distance <= tolerance)
    counts = np.bincount(labels[ring])[1:]
    if not counts.size or counts.max() < 0.99 * ring.sum():
        raise ValueError("inconsistent border")
    bg = np.isin(labels, np.flatnonzero(counts) + 1)
    if not 0.05 <= (~bg).mean() <= 0.95:
        raise ValueError("foreground area")
    y, x = ndimage.find_objects((~bg).astype(np.uint8))[0]
    if any(
        min(axis.start, size - axis.stop) < size * 0.075
        for axis, size in zip((y, x), bg.shape, strict=True)
    ):
        raise ValueError("outside safe box")
    purge_chroma(rgb, ~bg, distance)
    interior = ndimage.binary_erosion(~bg)
    if not interior.any():
        raise ValueError("empty interior")
    indices = ndimage.distance_transform_edt(
        ~interior, return_distances=False, return_indices=True
    )
    rgb[bg] = 0
    rim = ~bg & ~interior
    rgb[rim] = rgb[indices[0][rim], indices[1][rim]]
    return Image.fromarray(np.dstack((rgb, (~bg).astype(np.uint8) * 255)))


def colors(image, masks):
    lab = oklab(np.asarray(image.convert("RGB")) / 255.0)
    result = {}
    for slot, mask in masks.items():
        samples = lab[mask]
        if not len(samples):
            raise ValueError(f"no confident {slot} pixels")
        low, high = np.quantile(samples[:, 0], [0.15, 0.85])
        result[slot] = np.median(
            samples[(samples[:, 0] >= low) & (samples[:, 0] <= high)], axis=0
        )
    return result


def prompt_slots(palette):
    slots = []
    for part, (light, a, b) in palette.items():
        value = ["deep", "dark", "medium", "light", "pale"][min(4, int(light * 5))]
        hue = "neutral" if np.hypot(a, b) < 0.025 else ("warm" if b > 0 else "cool")
        slots.append(f"{value} {hue} {part}")
    return ", ".join(slots)


def border_delta(lightness):
    """Worst mean absolute lightness change across the four outer seams."""
    return max(
        float(np.abs(edge[0] - edge[1]).mean())
        for edge in (lightness, lightness[::-1], lightness.T, lightness.T[::-1])
    )


def audit(image, source, candidate):
    lab = oklab(np.asarray(image.convert("RGB")) / 255.0)
    seam = border_delta(lab[..., 0])
    errors = {
        part: float(abs(source[part][0] - candidate[part][0]))
        for part in ("skin", "hair")
    }
    return {
        "border_dL": seam,
        "median_dL": errors,
        "pass": seam <= 0.03 and max(errors.values()) <= 0.08,
    }


def analyze(image: Image.Image, paths: dict[str, Path]):
    """Return aligned head crop, trimmed color slots and selfie-masked Canny."""
    import mediapipe as mp

    vision = mp.tasks.vision
    rgb = np.asarray(image.convert("RGB"))
    src = mp.Image(image_format=mp.ImageFormat.SRGB, data=np.ascontiguousarray(rgb))

    def base(name):
        return mp.tasks.BaseOptions(
            model_asset_path=str(paths["mediapipe_" + name]),
            delegate=mp.tasks.BaseOptions.Delegate.CPU,
        )

    def segment(name):
        opts = vision.ImageSegmenterOptions(
            base_options=base(name), output_confidence_masks=True
        )
        with vision.ImageSegmenter.create_from_options(opts) as model:
            result = model.segment(src)
            masks = result.confidence_masks
            return masks[-1].numpy_view().copy() > 0.6

    with vision.FaceLandmarker.create_from_options(
        vision.FaceLandmarkerOptions(base_options=base("face"), num_faces=3)
    ) as model:
        faces = model.detect(src).face_landmarks
    if len(faces) != 1:
        raise ValueError("expected one face")
    points = np.array([(p.x * image.width, p.y * image.height) for p in faces[0]])
    region = Image.new("L", image.size)
    for indices in (
        [50, 101, 205, 187, 123],
        [280, 330, 425, 411, 352],
        [67, 10, 297, 334, 105],
    ):
        ImageDraw.Draw(region).polygon([tuple(points[i]) for i in indices], fill=255)
    person = segment("selfie")
    hair = segment("hair") & person
    x, y = points.min(0)
    right, bottom = points.max(0)
    yy, xx = np.indices(person.shape)
    collar = (
        person
        & ~hair
        & (yy > bottom)
        & (yy < bottom + 0.4 * (bottom - y))
        & (xx > x)
        & (xx < right)
    )
    masks = {"skin": (np.asarray(region) > 0) & person & ~hair, "hair": hair}
    if collar.any():
        masks["collar"] = collar
    masked = image.convert("RGBA")
    masked.putalpha(Image.fromarray(person.astype(np.uint8) * 255))
    head = image.crop(
        (
            max(0, int(x)),
            max(0, int(y - 0.25 * (bottom - y))),
            min(image.width, int(right)),
            min(image.height, int(bottom)),
        )
    )
    return head, colors(image, masks), canny_edges(masked)
