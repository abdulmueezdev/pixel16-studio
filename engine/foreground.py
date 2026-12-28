"""Keep the component underneath the target face and fit its visible bounds."""

import numpy as np
from scipy import ndimage


def fit(image, mask, roi):
    """Return a square crop, cleaned coverage and ROI relative to that crop."""
    side = len(image)
    y0, x0, y1, x1 = np.array(roi) * side
    keep = mask >= 128
    margin = min((x1 - x0) * 0.48, max(0, x0), max(0, side - x1))
    keep[:, : max(0, int(x0 - margin))] = False
    keep[:, int(np.ceil(x1 + margin)) :] = False
    labels, count = ndimage.label(keep, np.ones((3, 3), bool))
    votes = labels[int(y0) : int(np.ceil(y1)), int(x0) : int(np.ceil(x1))]
    areas = np.bincount(votes.ravel(), minlength=count + 1)
    if not areas[1:].any():
        raise ValueError("Empty subject")
    component = labels == 1 + areas[1:].argmax()
    eroded = ndimage.binary_erosion(component, border_value=1)
    if eroded.any():
        component = eroded
    rows, cols = ndimage.find_objects(component.astype(np.uint8))[0]
    height = rows.stop - rows.start
    size = min(side, max(height, int(height / 0.90)))
    y = int(np.clip((rows.start + rows.stop - size) // 2, 0, side - size))
    x = (cols.start + cols.stop - size) // 2
    # At a source edge, pad with transparency instead of revealing a neighbor.
    left, right = max(0, -x), max(0, x + size - side)
    if left or right:
        image = np.pad(image, ((0, 0), (left, right), (0, 0)))
        component = np.pad(component, ((0, 0), (left, right)))
    box = np.s_[y : y + size, x + left : x + left + size]
    transformed = (np.array([y0, x0, y1, x1]) - [y, x, y, x]) / size
    return (
        image[box],
        component[box].astype(np.uint8) * 255,
        tuple(transformed.clip(0, 1)),
    )
