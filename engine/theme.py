"""Grade native Oklab samples before palette selection."""

import numpy as np
from scipy import ndimage


def grade(lab, theme_id):
    """Preserve unstyled samples and classify accents before changing chroma."""
    if theme_id == "none":
        return lab
    result = lab.copy()
    light, red, yellow = np.moveaxis(result, -1, 0)
    if theme_id == "medieval":
        lift = 4 * light * (1 - light)
        light[:] = 0.20 + 0.75 * light + 0.065 * lift
        red += 0.018 * lift
        yellow += 0.044 * lift
    elif theme_id == "darkfantasy":
        chroma = np.hypot(red, yellow)
        hue = np.degrees(np.arctan2(yellow, red))
        gold = (hue >= 50) & (hue <= 105) & (light >= 0.55)
        crimson = (hue >= -12) & (hue <= 35)
        stone = ~((gold | crimson) & (chroma >= 0.10))
        result[..., 1:][stone] *= np.minimum(0.54, 0.05 / chroma[stone].clip(1e-8))[
            :, None
        ]
        light[stone] = np.interp(
            light[stone], [0, 0.18, 0.28, 0.7, 1], [0.10, 0.12, 0.165, 0.52, 0.9]
        )
    else:
        raise ValueError("Invalid theme")
    return result


def smooth(light, visible, face):
    """Exclude contours, strong source edges and facial feature bands from Bayer."""
    gradient = np.hypot(*(ndimage.sobel(light, axis=i) for i in (0, 1)))
    allowed = ndimage.binary_erosion(visible) & (gradient <= 0.18)
    if face is not None and face.any():
        rows = np.flatnonzero(face.any(axis=1))
        position = (np.arange(len(face)) - rows[0] + 0.5) / (rows[-1] - rows[0] + 1)
        features = ((position >= 0.25) & (position <= 0.60)) | (
            (position >= 0.65) & (position <= 0.92)
        )
        allowed &= ~(face & features[:, None])
    return allowed
