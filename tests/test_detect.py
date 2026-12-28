import numpy as np
import pytest
from test_api import check, circle_models, main, post
from test_framing import face

from engine.detect import subject
from engine.framing import Models


def unavailable(rgb):
    raise RuntimeError("unavailable")


def test_face_precedes_segmentation():
    def unexpected(rgb):
        pytest.fail("IS-Net ran after a face was detected")

    models = Models(yunet=lambda rgb: [face(2, 2, 5)], isnet_cpu=unexpected)
    assert subject(np.full((10, 10, 4), 255, np.uint8), models) == "human"


@pytest.mark.parametrize(
    "segment",
    [None, unavailable, lambda rgb: np.eye(10), lambda rgb: np.ones((10, 10))],
)
def test_no_dominant_subject(segment):
    models = Models(yunet=unavailable, isnet_cpu=segment)
    assert subject(np.full((10, 10, 4), 255, np.uint8), models) == "unknown"


def test_scene_bytes_independent_of_subject(monkeypatch):
    outputs = []
    for models, expected in [
        (Models(), "unknown"),
        (Models(yunet=unavailable, isnet_cpu=circle_models().isnet_cpu), "character"),
        (Models(yunet=lambda rgb: [face(2, 2, 5)]), "human"),
    ]:
        monkeypatch.setattr(main, "models", models)
        result = check(post("scene"), 200)
        assert result.pop("telemetry")["subject"] == expected
        outputs.append(result)
    assert outputs[0] == outputs[1] == outputs[2]
