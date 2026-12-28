import json
import re
from pathlib import Path

import numpy as np

from .theme import grade, smooth

PALETTES = Path(__file__).resolve().parents[1] / "assets/palettes"
BRAND = PALETTES / "pixel16-32.json"
THEMED = {
    "Pixel16-Medieval-32": PALETTES / "medieval-32.json",
    "Pixel16-DarkFantasy-32": PALETTES / "darkfantasy-32.json",
}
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


def brand(palette="Pixel16-32"):
    """Load an approved locked palette as ordered RGB bytes."""
    path = BRAND if palette == "Pixel16-32" else THEMED.get(palette)
    if path is None:
        raise ValueError("Uncleared palette")
    data = json.loads(path.read_text())
    colors = data["colors"]
    if (
        data["id"] != palette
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


def adaptive(points, k, weights=None):
    samples, inv = np.unique(points, axis=0, return_inverse=True)
    if weights is None:
        counts = np.bincount(inv).astype(float)
    else:
        counts = np.bincount(inv, weights=weights).astype(float)
    target = min(k, len(samples))
    rng = np.random.default_rng(0)
    # Deterministic K-Means++ spreads centers across skin, hair, eyes, and clothing.
    first = int(rng.choice(len(samples), p=counts / counts.sum()))
    chosen = [first]
    min_dist = np.sum((samples - samples[first]) ** 2, axis=1)
    while len(chosen) < target:
        probs = counts * min_dist
        total = probs.sum()
        if total > 0:
            nxt = int(rng.choice(len(samples), p=probs / total))
        else:
            remaining = np.setdiff1d(
                np.arange(len(samples)), chosen, assume_unique=True
            )
            nxt = int(rng.choice(remaining))
        chosen.append(nxt)
        dist = np.sum((samples - samples[nxt]) ** 2, axis=1)
        min_dist = np.minimum(min_dist, dist)
    centers = samples[chosen].copy()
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
    # Cool deep shadows toward indigo and gently warm highlights without green-shifting skin.
    centers[:, 2] += 0.018 * np.maximum(0.0, centers[:, 0] - 0.55) - 0.022 * np.maximum(
        0.0, 0.45 - centers[:, 0]
    )
    centers[:, 1] += 0.005 * np.maximum(0.0, 0.45 - centers[:, 0])
    return np.unique(np.rint(srgb(centers) * 255).astype(np.uint8), axis=0)


def project(
    rgb,
    visible,
    k,
    palette,
    strength,
    outline,
    *,
    preset=None,
    face_mask=None,
    theme_id="none",
):
    """Snap native normalized RGB to a budgeted table and return indices and bytes."""
    source = oklab(rgb)
    lab = grade(source, theme_id)
    if theme_id == "medieval":
        strength = 0.075
    elif theme_id == "darkfantasy":
        strength = 0
    points = lab[visible]
    avatar_silhouette = preset == "avatar" and outline and not visible.all()
    if palette == ADAPTIVE:
        weights = None
        if face_mask is not None:
            in_face = face_mask[visible]
            if in_face.any() and (~in_face).any():
                frac = float(in_face.mean())
                boost = float(np.clip(1.2 * (1.0 - frac) / max(frac, 0.05), 1.5, 4.0))
                weights = np.where(in_face, boost, 1.0)
        if avatar_silhouette:
            anchor = brand({"medieval": "Pixel16-Medieval-32", "darkfantasy": "Pixel16-DarkFantasy-32"}.get(theme_id, "Pixel16-32"))[0]
            base = adaptive(points, max(1, k - 1), weights=weights)
            base = base[np.any(base != anchor, axis=1)]
            table = np.vstack([anchor[None], base])[:k]
        else:
            table = adaptive(points, k, weights=weights)
    else:
        table = brand(palette)
        votes = np.bincount(nearest(points, oklab(table / 255)), minlength=len(table))
        if outline:
            votes[0] += len(points) + 1
        table = table[np.sort(np.argsort(-votes, kind="stable")[:k])]
    if strength:
        y, x = np.indices(visible.shape)
        delta = strength * (BAYER[y % 4, x % 4] / 16 - 0.5)
        if theme_id == "medieval":
            delta *= smooth(source[..., 0], visible, face_mask)
            lab[..., 0] = (lab[..., 0] + delta).clip(0.20, 0.95)
        else:
            lab[..., 0] = (lab[..., 0] + delta).clip(0, 1)
    tones = oklab(table / 255)
    ids = nearest(lab, tones)
    if outline:
        if preset == "avatar":
            if avatar_silhouette:
                # Edge padding avoids drawing an artificial bar where shoulders meet the frame edge.
                padded = np.pad(visible, 1, mode="edge")
                silhouette = visible & ~(
                    padded[:-2, 1:-1]
                    & padded[2:, 1:-1]
                    & padded[1:-1, :-2]
                    & padded[1:-1, 2:]
                )
                ids[silhouette] = 0
        else:
            # Shade only exposed lower and right edges, one native texel deep.
            padded = np.pad(visible, 1)
            edge = visible & ~(padded[2:, 1:-1] & padded[1:-1, 2:])
            original = ids.copy()
            for i, tone in enumerate(tones):
                darker = np.flatnonzero(tones[:, 0] < tone[0] - 0.06)
                if darker.size:
                    ids[edge & (original == i)] = darker[nearest(tone, tones[darker])]
    return ids, table
