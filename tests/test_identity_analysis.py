"""Exercise the complete mask path with both shape variants and real CPU models."""

import json
import sys
from contextlib import nullcontext
from types import SimpleNamespace as NS

import numpy as np
import pytest
from PIL import Image

from ml import c1_job, pair_canary
from ml.themes import hero, identity


def stub_models(monkeypatch, selfie, hair):
    points = [NS(x=0.25, y=0.3)] * 478
    points[101] = NS(x=0.75, y=0.3)
    points[205] = NS(x=0.5, y=0.75)
    face = NS(detect=lambda src: NS(face_landmarks=[points]))
    masks = iter((selfie, hair))

    def segment(src):
        mask = next(masks)
        return NS(confidence_masks=[NS(numpy_view=lambda: mask)])

    class Base:
        Delegate = NS(CPU="cpu")

        def __init__(self, **kwargs):
            assert kwargs["delegate"] == "cpu"

    vision = NS(
        FaceLandmarkerOptions=dict,
        FaceLandmarker=NS(create_from_options=lambda opts: nullcontext(face)),
        ImageSegmenterOptions=dict,
        ImageSegmenter=NS(
            create_from_options=lambda opts: nullcontext(NS(segment=segment))
        ),
    )
    mp = NS(
        tasks=NS(vision=vision, BaseOptions=Base), Image=dict, ImageFormat=NS(SRGB=1)
    )
    monkeypatch.setitem(sys.modules, "mediapipe", mp)
    return dict.fromkeys(
        ("mediapipe_face", "mediapipe_selfie", "mediapipe_hair"), "stub"
    )


@pytest.mark.parametrize("singleton", [False, True])
def test_analyze_complete(monkeypatch, singleton):
    person = np.zeros((40, 60))
    person[:, 5:55] = 1
    hair = np.zeros_like(person)
    hair[:8] = 1
    if singleton:
        person, hair = person[..., None], hair[..., None]
    paths = stub_models(monkeypatch, person, hair)
    head, palette, edges = identity.analyze(Image.new("RGB", (60, 40), "red"), paths)
    assert head.size == (30, 23)
    assert palette.keys() == {"hair", "skin", "collar"}
    assert all(color.shape == (3,) for color in palette.values())
    assert edges.size == (60, 40) and edges.getbbox()


@pytest.mark.parametrize("shape", [(40, 60, 3), (1, 40, 60), (60, 40), (40,)])
def test_bad_mask_aborts_before_pairs(monkeypatch, tmp_path, shape):
    paths = stub_models(monkeypatch, np.ones((40, 60)), np.ones(shape))
    image = Image.new("RGB", (60, 40))
    with pytest.raises(ValueError, match="hair confidence mask must be") as exc:
        identity.analyze(image, paths)
    assert str(shape) in str(exc.value)
    paths = stub_models(monkeypatch, np.ones((40, 60)), np.ones(shape))
    with pytest.raises(pair_canary.InfraError, match="hair confidence mask"):
        hero.render_stages(
            None,
            {"theme_id": "medieval"},
            image,
            None,
            None,
            paths,
            "cpu",
            0,
            "portrait",
        )

    report = {"stages": []}
    paths = stub_models(monkeypatch, np.ones((256, 250, 3)), None)
    with (
        pytest.raises(pair_canary.InfraError, match="INFRA_ERROR"),
        c1_job.stage(tmp_path, report, "identity_canary"),
    ):
        pair_canary.canary(paths=paths)
    saved = json.loads((tmp_path / "report.json").read_text())
    assert saved["status"] == "INFRA_ERROR"
    assert "ValueError: selfie confidence mask" in saved["stages"][0]["traceback"]
    assert "identity_audit" not in str(saved)


@pytest.mark.weights_required
def test_real_mediapipe_cc0():
    paths = pair_canary.weights(pair_canary.CACHE)
    with Image.open(pair_canary.portrait(None)) as image:
        head, palette, edges = identity.analyze(image, paths)
        assert 0 < head.width < image.width and 0 < head.height < image.height
        assert {"skin", "hair"} <= palette.keys()
        assert all(np.isfinite(color).all() for color in palette.values())
        assert edges.size == image.size and edges.getbbox()
