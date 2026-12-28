"""Subject telemetry from the current request's framing pass."""

from contextvars import ContextVar
from weakref import ReferenceType, ref

import numpy as np

# The API reads telemetry after render. Keep only the label and a weak identity
# check so concurrent requests cannot share results or retain image buffers.
_result: ContextVar[tuple[ReferenceType, str] | None] = ContextVar("subject", default=None)


def record(frame, face_roi=None, mask=None):
    """Classify the oriented frame using framing's face, cutout or source alpha."""
    label = "unknown"
    if face_roi is not None:
        label = "human"
    else:
        visible = frame[..., 3] >= 128 if mask is None else mask
        if 0.25 <= np.count_nonzero(visible) / visible.size <= 0.90:
            label = "character"
    _result.set((ref(frame), label))


def subject(frame, models):
    """Read the framing result, or check faces for standalone callers."""
    result = _result.get()
    if result is not None and result[0]() is frame:
        return result[1]
    from .framing import _portrait_with_face

    return "human" if _portrait_with_face(frame[..., :3], models.yunet)[3] is not None else "unknown"
