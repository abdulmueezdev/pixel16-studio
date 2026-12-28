"""Grade native Oklab samples before palette selection."""

import numpy as np


def grade(lab, theme_id):
    """Return graded Oklab, keeping the unstyled path byte-stable."""
    if theme_id == "none":
        return lab
    result = lab.copy()
    light, red, yellow = np.moveaxis(result, -1, 0)
    if theme_id == "medieval":
        lift = 4 * light * (1 - light)
        light += 0.055 * lift
        red += 0.012 * lift
        yellow += 0.036 * lift
    elif theme_id == "darkfantasy":
        gold = (light >= 0.68) & (yellow > 0.07) & (red < yellow)
        light[~gold] **= 1.45
        yellow[~gold] -= 0.018 * (1 - light[~gold])
    else:
        raise ValueError("Invalid theme")
    return result
