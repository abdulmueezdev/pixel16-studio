"""Local MediaPipe masks, prompt colors and sprite audits."""

from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage

from engine.color import oklab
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


def remove_key(image, theme):
    """Flood only border-connected key pixels and replace contaminated edge RGB."""
    rgb = np.array(image.convert("RGB"))
    key = np.array(list(bytes.fromhex(KEYS[theme][1:])))
    match = np.linalg.norm(rgb - key, axis=-1) < 75
    seeds = np.zeros_like(match)
    seeds[[0, -1]] = True
    seeds[:, [0, -1]] = True
    bg = ndimage.binary_propagation(seeds & match, mask=match)
    interior = ndimage.binary_erosion(~bg, border_value=1)
    if not bg.any() or not interior.any():
        raise ValueError("missing chroma key or foreground")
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
