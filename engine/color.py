import json
import re
from pathlib import Path

import numpy as np

BRAND = Path(__file__).resolve().parents[1] / "assets/palettes/duokhata-32.json"
ADAPTIVE = "Adaptive Oklab K-Means"
BAYER = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]])
LMS = np.array(
    [
        [0.4122214708, 0.5363325363, 0.0514459929],
        [0.2119034982, 0.6806995451, 0.1073969566],
        [0.0883024619, 0.2817188376, 0.6299787005],
    ]
)
LAB = np.array(
    [
        [0.2104542553, 0.793617785, -0.0040720468],
        [1.9779984951, -2.428592205, 0.4505937099],
        [0.0259040371, 0.7827717662, -0.808675766],
    ]
)


def linear(rgb):
    return np.where(rgb <= 0.04045, rgb / 12.92, ((rgb + 0.055) / 1.055) ** 2.4)


def oklab(rgb):
    """Convert normalized sRGB triples to Oklab."""
    return np.cbrt(linear(rgb) @ LMS.T) @ LAB.T


def srgb(lab):
    """Return gamut-clipped normalized sRGB triples."""
    x = ((lab @ np.linalg.inv(LAB).T) ** 3 @ np.linalg.inv(LMS).T).clip(0, 1)
    return np.where(x <= 0.0031308, 12.92 * x, 1.055 * x ** (1 / 2.4) - 0.055)


def brand():
    data = json.loads(BRAND.read_text())
    colors = data["colors"]
    if (
        data["id"] != "DuoKhata-32"
        or len(colors) != 32
        or len(set(colors)) != 32
        or not all(re.fullmatch("#[0-9A-F]{6}", c) for c in colors)
    ):
        raise ValueError("Invalid brand table")
    return np.array([list(bytes.fromhex(c[1:])) for c in colors], np.uint8)


def nearest(points, centers):
    """Return indices of first minimum squared Oklab distances."""
    distances = np.stack([np.sum((points - c) ** 2, axis=-1) for c in centers], axis=-1)
    return distances.argmin(axis=-1)


def adaptive(points, k):
    samples, counts = np.unique(points, axis=0, return_counts=True)
    rng = np.random.default_rng(0)
    centers = samples[
        rng.choice(
            len(samples), min(k, len(samples)), replace=False, p=counts / counts.sum()
        )
    ]
    for _ in range(24):
        labels = nearest(samples, centers)
        updated = centers.copy()
        for i in range(len(centers)):
            mask = labels == i
            if mask.any():
                updated[i] = np.average(samples[mask], axis=0, weights=counts[mask])
        if np.array_equal(updated, centers):
            break
        centers = updated
    # Bias shadow ramps toward indigo and highlights toward gold.
    centers[:, 2] += 0.075 * (centers[:, 0] - 0.5)
    centers[:, 1] += 0.012
    return np.unique(np.rint(srgb(centers) * 255).astype(np.uint8), axis=0)


def project(rgb, visible, k, palette, strength, outline):
    """Snap native normalized RGB to a budgeted table and return indices and bytes."""
    lab = oklab(rgb)
    points = lab[visible]
    if palette == ADAPTIVE:
        table = adaptive(points, k)
    elif palette == "DuoKhata-32":
        table = brand()
        votes = np.bincount(nearest(points, oklab(table / 255)), minlength=len(table))
        if outline:
            votes[0] += len(points) + 1
        table = table[np.sort(np.argsort(-votes, kind="stable")[:k])]
    else:
        raise ValueError("Uncleared palette")
    if strength:
        y, x = np.indices(visible.shape)
        lab[..., 0] = (lab[..., 0] + strength * (BAYER[y % 4, x % 4] / 16 - 0.5)).clip(
            0, 1
        )
    tones = oklab(table / 255)
    ids = nearest(lab, tones)
    if outline:
        # Shade only exposed lower and right edges, one native texel deep.
        padded = np.pad(visible, 1)
        edge = visible & ~(padded[2:, 1:-1] & padded[1:-1, 2:])
        original = ids.copy()
        for i, tone in enumerate(tones):
            darker = np.flatnonzero(tones[:, 0] < tone[0] - 0.06)
            if darker.size:
                ids[edge & (original == i)] = darker[nearest(tone, tones[darker])]
    return ids, table
