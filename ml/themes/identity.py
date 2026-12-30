"""Local MediaPipe masks, prompt colors and sprite audits."""

from collections import deque
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage

from engine.color import oklab
from engine.weights import MODELS
from ml.c1_scope import min_component_fraction
from ml.prepare_smoke_sources import canny_edges


class IdentityQualityError(ValueError):
    """Expected image rejection, distinct from model or array failures."""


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


BACKDROPS = dict.fromkeys(KEYS, "plain solid contrasting backdrop")


@lru_cache(maxsize=1)
def isnet():
    from engine.neural import load_models

    model = load_models(MODELS).isnet_cpu
    if model is None:
        raise RuntimeError("verified IS-Net weights required for curation")
    return model


def purge_chroma(rgb, matte, stats):
    """Propagate the nearest clean RGB through the matte in four-connected layers."""
    lab = oklab(rgb[matte] / 255.0)
    dirty = np.zeros_like(matte)
    refs = oklab(np.array([[255, 0, 255], [0, 255, 136]]) / 255.0)
    dirty[matte] = (
        np.minimum.reduce([np.linalg.norm(lab - c, axis=-1) for c in refs]) <= 0.12
    )
    stats["purge_fraction"] = float(dirty.sum() / matte.sum())
    if not dirty.any():
        return
    if dirty.sum() > 0.06 * matte.sum():
        raise IdentityQualityError("chroma_contamination")
    frontier = deque(
        zip(*np.nonzero(matte & ~dirty & ndimage.binary_dilation(dirty)), strict=True)
    )
    while frontier:
        y, x = frontier.popleft()
        for j, i in ((y - 1, x), (y + 1, x), (y, x - 1), (y, x + 1)):
            if 0 <= j < dirty.shape[0] and 0 <= i < dirty.shape[1] and dirty[j, i]:
                rgb[j, i] = rgb[y, x]
                dirty[j, i] = False
                frontier.append((j, i))
    if dirty.any():
        # A disconnected, entirely keyed island has no clean four-neighbor seed.
        matte[dirty] = False


def border_fallback(rgb):
    ring = np.zeros(rgb.shape[:2], bool)
    ring[[0, -1]] = True
    ring[:, [0, -1]] = True
    reference = oklab(np.median(rgb[ring], axis=0) / 255.0)
    close = np.linalg.norm(oklab(rgb / 255.0) - reference, axis=-1) <= 0.20
    return ~ndimage.binary_propagation(ring & close, mask=close)


def centered_components(mask, stats):
    h, w = mask.shape
    labels, count = ndimage.label(mask, np.ones((3, 3)))
    sizes = np.bincount(labels.ravel(), minlength=count + 1)
    overlaps = np.bincount(
        labels[h // 4 : 3 * h // 4, w // 4 : 3 * w // 4].ravel(), minlength=count + 1
    )
    keep = overlaps > 0
    keep[0] = False
    # Corner figures can graze the center box with a hand or edge of a robe.
    if keep.sum() > 1:
        primary = overlaps[1:].argmax() + 1
        substantial = sizes >= 0.05 * sizes[primary]
        keep &= ~(
            substantial & (overlaps < 0.10 * sizes) & (np.arange(count + 1) != primary)
        )
    stats["removed"] = int(count - keep.sum())
    largest = int(sizes[keep].max(initial=0))
    stats["largest_component_fraction"] = largest / mask.size
    if largest and stats["largest_component_fraction"] < min_component_fraction():
        raise IdentityQualityError("blob_crop")
    return keep[labels]


def remove_key(image, theme, *, segment=None, stats=None, bust=False):
    """Segment once. Only a degenerate model mask permits a border estimate."""
    if theme not in KEYS:
        raise ValueError("invalid theme")
    if stats is None:
        stats = {}
    rgb = np.array(image.convert("RGB"))
    prediction = np.asarray((segment if segment is not None else isnet())(rgb))
    if prediction.shape != rgb.shape[:2] or not np.isfinite(prediction).all():
        raise ValueError("invalid IS-Net output")
    matte = prediction >= 0.5
    stats["fallback"] = not 0.05 <= matte.mean() <= 0.95
    if stats["fallback"]:
        matte = border_fallback(rgb)
    matte = centered_components(matte, stats)
    if bust:
        # Restore enclosed clothing and face pixels before RGB cleanup.
        matte = ndimage.binary_fill_holes(matte)
    stats["coverage"] = float(matte.mean())
    if not 0.05 <= stats["coverage"] <= 0.95:
        raise IdentityQualityError("foreground area")
    purge_chroma(rgb, matte, stats)
    interior = ndimage.binary_erosion(matte)
    if interior.any():
        rim = matte & ~interior
        idx = ndimage.distance_transform_edt(
            ~interior, return_distances=False, return_indices=True
        )
        rgb[rim] = rgb[idx[0][rim], idx[1][rim]]
    rgb[~matte] = 0
    sprite = Image.fromarray(np.dstack((rgb, matte.astype(np.uint8) * 255)))
    bbox = sprite.getbbox()
    if bbox is None:
        raise IdentityQualityError("foreground area")
    x, y, r, b = bbox
    width, height = sprite.size
    mx, my = int(np.ceil(width * 0.075)), int(np.ceil(height * 0.075))
    if x < mx or y < my or r > width - mx or b > height - my:
        subject = sprite.crop((x, y, r, b))
        subject.thumbnail((width - 2 * mx, height - 2 * my), Image.Resampling.NEAREST)
        sprite = Image.new("RGBA", sprite.size)
        sprite.paste(
            subject, ((width - subject.width) // 2, (height - subject.height) // 2)
        )
    return sprite


def colors(image, masks):
    lab = oklab(np.asarray(image.convert("RGB")) / 255.0)
    result = {}
    for slot, mask in masks.items():
        samples = lab[mask]
        if not len(samples):
            raise IdentityQualityError(f"no confident {slot} pixels")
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
            mask = masks[-1].numpy_view()
            expected = rgb.shape[:2]
            if mask.shape == (*expected, 1):
                mask = mask[..., 0]
            if mask.shape != expected:
                raise ValueError(
                    f"{name} confidence mask must be {expected} or {(*expected, 1)}, "
                    f"got {mask.shape}"
                )
            return mask > 0.6

    with vision.FaceLandmarker.create_from_options(
        vision.FaceLandmarkerOptions(base_options=base("face"), num_faces=3)
    ) as model:
        faces = model.detect(src).face_landmarks
    if len(faces) != 1:
        raise IdentityQualityError("expected one face")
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
