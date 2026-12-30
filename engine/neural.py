"""CPU adapters for approved local ONNX files and a single deterministic retry."""

import logging
import os
from pathlib import Path

import numpy as np
import onnxruntime as ort

from . import export, framing, weights
from .spatial import SSIM_FLOORS, area
from .weights import ISNET, MODELS, YUNET, verified

LOG = logging.getLogger(__name__)
PRESETS = ("avatar", "icon", "scene")
THEMES = ("none", "medieval", "darkfantasy")
NEURAL_PRESETS = frozenset({"avatar", "scene"})


def _session(path: Path):
    options = ort.SessionOptions()
    options.intra_op_num_threads = min(4, max(2, (os.cpu_count() or 2) // 2))
    if path.name == ISNET:
        # Reuse the arena instead of retaining a second fixed-shape memory plan.
        options.enable_mem_pattern = False
    return ort.InferenceSession(
        path.read_bytes(), sess_options=options, providers=["CPUExecutionProvider"]
    )


def _faces(session, rgb):
    """Decode YuNet's three stride levels into the source-space 15-column format."""
    h, w = rgb.shape[:2]
    ratio = 640 / max(h, w)
    rh, rw = max(1, round(h * ratio)), max(1, round(w * ratio))
    canvas = np.zeros((640, 640, 3), np.float32)
    canvas[:rh, :rw] = framing._resize(rgb, rh, rw)[..., ::-1]
    outputs = session.run(None, {"input": canvas.transpose(2, 0, 1)[None]})
    faces = []
    for i, stride in enumerate((8, 16, 32)):
        cls, obj, boxes, landmarks = (out[0] for out in outputs[i::3])
        scores = np.sqrt(cls.clip(0, 1) * obj.clip(0, 1)).ravel()
        for index in np.flatnonzero(scores >= 0.9):
            row, col = divmod(int(index), 640 // stride)
            origin = np.array([col, row])
            step = stride * np.array([w / rw, h / rh])
            center = (origin + boxes[index, :2]) * step
            if not (0 <= center[0] < w and 0 <= center[1] < h):
                continue
            size = np.exp(boxes[index, 2:]) * step
            points = (origin + landmarks[index].reshape(5, 2)) * step
            faces.append(np.r_[center - size / 2, size, points.ravel(), scores[index]])
    return faces


def _bilinear_rgb(rgb, h, w):
    src_h, src_w = rgb.shape[:2]
    ys = np.clip((np.arange(h) + 0.5) * src_h / h - 0.5, 0.0, src_h - 1.0)
    xs = np.clip((np.arange(w) + 0.5) * src_w / w - 0.5, 0.0, src_w - 1.0)
    y0 = np.floor(ys).astype(int)
    x0 = np.floor(xs).astype(int)
    y1 = np.minimum(y0 + 1, src_h - 1)
    x1 = np.minimum(x0 + 1, src_w - 1)
    wy = (ys - y0).astype(np.float32)[:, None, None]
    wx = (xs - x0).astype(np.float32)[None, :, None]
    src = rgb.astype(np.float32)
    top = src[y0[:, None], x0[None, :]] * (1.0 - wx) + src[y0[:, None], x1[None, :]] * wx
    bot = src[y1[:, None], x0[None, :]] * (1.0 - wx) + src[y1[:, None], x1[None, :]] * wx
    return top * (1.0 - wy) + bot * wy


def _mask(session, rgb):
    # Match DIS/rembg IS-Net preprocessing: bilinear 1024x1024, (x/255 - 0.5).
    image = _bilinear_rgb(rgb, 1024, 1024) / 255.0 - 0.5
    inputs = {session.get_inputs()[0].name: image.transpose(2, 0, 1)[None]}
    prediction = session.run([session.get_outputs()[0].name], inputs)[0][0, 0]
    span = np.ptp(prediction)
    if not np.isfinite(span) or span <= 0:
        raise ValueError("Invalid IS-Net mask")
    return framing._resize((prediction - prediction.min()) / span, *rgb.shape[:2])


def _adapter(directory, name, predict):
    path = directory / name
    if not path.is_file():
        return None
    try:
        if not verified(path, name):
            raise ValueError("Unverified weights")
        session = _session(path)
    except Exception:  # noqa: BLE001 - native runtime errors vary by provider
        LOG.warning("Cannot load %s", name)
        return None

    def infer(rgb):
        try:
            return predict(session, rgb)
        except Exception as exc:
            raise RuntimeError(name) from exc

    return infer


def load_models(directory=MODELS):
    """Load verified framing adapters once. Missing or corrupt files stay disabled."""
    return framing.Models(
        yunet=_adapter(directory, YUNET, _faces),
        isnet_cpu=_adapter(directory, ISNET, _mask),
    )


def load_student(directory=MODELS, *, expected_pin: tuple[str, int] | None = None):
    """Load the locally promoted theme-conditioned student, with FP32 or FP16 image I/O."""
    path = Path(directory) / weights.STUDENT
    if not path.is_file():
        return None
    try:
        pin = weights.STUDENT_PIN if expected_pin is None else expected_pin
        if pin is None or not weights.verify_file(path, pin[0], pin[1]):
            raise ValueError("Unverified student weights")
        session = _session(path)
        inputs = {item.name: item for item in session.get_inputs()}
        image = inputs["image"]
        (output,) = session.get_outputs()
        if (
            set(inputs) != {"image", "preset_id", "theme_id"}
            or any(
                inputs[key].type != "tensor(int64)" or inputs[key].shape != [1]
                for key in ("preset_id", "theme_id")
            )
            or image.shape[:2] != [1, 3]
            or len(image.shape) != 4
            or output.name != "simplified_rgb"
            or output.shape != image.shape
            or output.type not in ("tensor(float)", "tensor(float16)")
        ):
            raise ValueError("Invalid student interface")
        dtype = {"tensor(float)": np.float32, "tensor(float16)": np.float16}[image.type]
        height, width = image.shape[2:]
        if not (1 <= height <= 512 and 1 <= width <= 512):
            raise ValueError("Invalid student canvas")
    except Exception:  # noqa: BLE001 - native runtime errors vary by provider
        LOG.warning("Cannot load student_fp16.onnx")
        return None

    def predict(rgb, preset, theme_id="none"):
        # M6 trains on native, byte-rounded RGB. Pad smaller grids without stretching.
        h, w = rgb.shape[:2]
        ratio = min(1, height / h, width / w)
        rh, rw = max(1, round(h * ratio)), max(1, round(w * ratio))
        native = np.rint(rgb.clip(0, 1) * 255) / 255
        canvas = np.pad(
            area(native, rh, rw),
            ((0, height - rh), (0, width - rw), (0, 0)),
            mode="edge",
        )
        (result,) = session.run(
            None,
            {
                "image": canvas.transpose(2, 0, 1)[None].astype(dtype),
                "preset_id": np.array([PRESETS.index(preset)], np.int64),
                "theme_id": np.array([THEMES.index(theme_id)], np.int64),
            },
        )
        if (
            result.shape != (1, 3, height, width)
            or not np.isfinite(result).all()
            or result.min() < 0
            or result.max() > 1
        ):
            raise ValueError("Invalid student RGB")
        return framing._resize(result[0, :, :rh, :rw].transpose(1, 2, 0), h, w).astype(
            float
        )

    return predict


def render(frame, models, student, *, use_neural_for_icons: bool = False, **fields):
    """Return verified artifacts, source SSIM and mode, framing only once."""
    if student is None or (fields["preset"] not in NEURAL_PRESETS and not use_neural_for_icons):
        result, score = framing.render(frame, models=models, **fields)
        return result, score, "v1_deterministic"

    image, mask, face_roi = framing.prepare_with_roi(
        frame,
        fields["preset"],
        fields["grid_size"],
        fields.pop("remove_bg"),
        fields.pop("face_crop"),
        models,
        framing=fields.pop("framing", "contain"),
    )
    try:
        result, score = export.convert(
            image, mask=mask, face_roi=face_roi, student=student, **fields
        )
        if np.isfinite(score) and score >= SSIM_FLOORS[fields["preset"]]:
            return result, score, "v2_neural"
    except Exception:  # noqa: BLE001 - discard any partial candidate, including native runtime errors
        LOG.warning("Student conversion failed, retrying v1")
    result, score = export.convert(image, mask=mask, face_roi=face_roi, **fields)
    return result, score, "v1_fallback"
