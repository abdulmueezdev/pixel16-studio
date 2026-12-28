"""Best-effort subject telemetry independent of rendering controls."""

import numpy as np

from .framing import CutoutUnavailable, Models, _cutout, _portrait_with_face


def subject(frame: np.ndarray, models: Models) -> str:
    """Classify an oriented RGBA frame using the loaded YuNet and IS-Net adapters."""
    if _portrait_with_face(frame[..., :3], models.yunet)[3] is not None:
        return "human"
    if models.isnet_cpu is None:
        return "unknown"
    try:
        mask = _cutout(frame, Models(isnet_cpu=models.isnet_cpu))
    except CutoutUnavailable:
        return "unknown"
    if mask is not None:
        # Require substantial foreground and some distinct background.
        fraction = np.count_nonzero(mask) / mask.size
        if 0.25 <= fraction <= 0.90:
            return "character"
    return "unknown"
