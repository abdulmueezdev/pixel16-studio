import numpy as np
import pytest
from test_api import check, circle_models, main, post
from test_engine import MOCK, fixture
from test_framing import face

from engine.detect import subject
from engine.framing import Models, render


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


@pytest.mark.parametrize(("preset", "label"), [("scene", "unknown"), ("icon", "character")])
def test_nonportrait_bytes_independent_of_models(monkeypatch, preset, label):
    def unexpected(rgb):
        pytest.fail(f"{preset} invoked an unnecessary model")

    outputs = []
    for models in (Models(), Models(yunet=unexpected, isnet_cpu=unexpected), Models(isnet_cpu=unexpected)):
        monkeypatch.setattr(main, "models", models)
        result = check(post(preset), 200)
        assert result.pop("telemetry")["subject"] == label
        outputs.append(result)
    assert outputs[0] == outputs[1] == outputs[2]


@pytest.mark.parametrize("hit", [False, True])
def test_subgrid_avatar_shares_inference(hit):
    calls = []

    def faces(rgb):
        calls.append(("face", rgb.shape))
        return [face(2, 2, 5)] if hit else []

    def segment(rgb):
        calls.append(("mask", rgb.shape))
        return circle_models().isnet_cpu(rgb)

    models = Models(yunet=faces, isnet_cpu=segment)
    frame = fixture("avatar", "12x12")
    render(frame, models=models, **dict(MOCK["formFields"]["avatar"], face_crop=False))
    assert subject(frame, models) == ("human" if hit else "character")
    assert calls == [("face", (12, 12, 3)), ("mask", (12, 12, 3))]
