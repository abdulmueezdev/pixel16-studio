import hashlib
from unittest.mock import Mock

import numpy as np
import onnx
import pytest
from onnx import TensorProto, helper
from test_api import check, client, post
from test_engine import MOCK, decode

from api import main
from engine import export, framing, neural, weights
from engine.spatial import SSIM_FLOORS


@pytest.fixture(autouse=True)
def no_local_files(monkeypatch):
    monkeypatch.setattr(main, "models", framing.Models())
    monkeypatch.setattr(main, "student", None)


def student_graph(directory, op="Identity"):
    shape = [1, 3, 256, 256]
    image = helper.make_tensor_value_info("image", TensorProto.FLOAT16, shape)
    preset = helper.make_tensor_value_info("preset_id", TensorProto.INT64, [1])
    theme = helper.make_tensor_value_info("theme_id", TensorProto.INT64, [1])
    output = helper.make_tensor_value_info("simplified_rgb", TensorProto.FLOAT16, shape)
    names = ["image", "image"] if op == "Sub" else ["image"]
    graph = helper.make_graph(
        [helper.make_node(op, names, ["simplified_rgb"])],
        "student",
        [image, preset, theme],
        [output],
    )
    model = helper.make_model(graph, opset_imports=[helper.make_opsetid("", 18)])
    onnx.checker.check_model(model)
    path = directory / weights.STUDENT
    onnx.save(model, path)
    raw = path.read_bytes()
    return neural.load_student(
        directory, expected_pin=(hashlib.sha256(raw).hexdigest(), len(raw))
    )


def test_unpinned_and_tampered_student_rejected(tmp_path, monkeypatch):
    shape = [1, 3, 256, 256]
    image = helper.make_tensor_value_info("image", TensorProto.FLOAT16, shape)
    preset = helper.make_tensor_value_info("preset_id", TensorProto.INT64, [1])
    theme = helper.make_tensor_value_info("theme_id", TensorProto.INT64, [1])
    output = helper.make_tensor_value_info("simplified_rgb", TensorProto.FLOAT16, shape)
    graph = helper.make_graph(
        [helper.make_node("Identity", ["image"], ["simplified_rgb"])],
        "student",
        [image, preset, theme],
        [output],
    )
    model = helper.make_model(graph, opset_imports=[helper.make_opsetid("", 18)])
    path = tmp_path / weights.STUDENT
    onnx.save(model, path)
    raw = path.read_bytes()
    digest = hashlib.sha256(raw).hexdigest()

    monkeypatch.setattr(weights, "STUDENT_PIN", None)
    assert not weights.verified(path, weights.STUDENT)
    assert neural.load_student(tmp_path) is None

    assert neural.load_student(tmp_path, expected_pin=("0" * 64, len(raw))) is None
    assert neural.load_student(tmp_path, expected_pin=(digest, len(raw) + 1)) is None

    monkeypatch.setattr(weights, "STUDENT_PIN", (digest, len(raw)))
    assert weights.verified(path, weights.STUDENT)
    assert neural.load_student(tmp_path) is not None


def post_gate(preset="avatar", **changes):
    if preset == "avatar":
        changes.setdefault("remove_bg", False)
    return post(preset, **changes)


def test_missing_and_invalid_student(tmp_path, monkeypatch):
    for invalid in (False, True):
        if invalid:
            (tmp_path / "student_fp16.onnx").write_bytes(b"invalid")
        monkeypatch.setattr(main, "student", neural.load_student(tmp_path))
        assert not client.get("/api/v1/health").json()["nafnet_student_v2"]
        assert check(post_gate(), 200)["telemetry"]["engine_mode"] == "v1_deterministic"


@pytest.mark.parametrize("preset", MOCK["formFields"])
def test_real_fp16_session_passes_projection(tmp_path, monkeypatch, preset):
    monkeypatch.setattr(main, "student", student_graph(tmp_path))
    assert client.get("/api/v1/health").json()["nafnet_student_v2"]
    body = check(post_gate(preset), 200)
    expected_mode = "v1_deterministic" if preset == "icon" else "v2_neural"
    assert body["telemetry"]["engine_mode"] == expected_mode
    assert body["telemetry"]["ssim_score"] >= SSIM_FLOORS[preset]
    native = decode(body)
    n = body["manifest"]["scale_factor"]
    assert set(np.unique(native[..., 3])) <= {0, 255}
    assert np.array_equal(
        decode(body, "scaled_nx_png"), native.repeat(n, 0).repeat(n, 1)
    )
    colors = {"#" + bytes(c).hex().upper() for c in native[native[..., 3] == 255, :3]}
    assert colors == set(body["palette_hex"])
    assert len(colors) <= body["manifest"]["max_colors"]


def assert_fallback(baseline):
    body = check(post_gate(), 200)
    assert body["telemetry"].pop("engine_mode") == "v1_fallback"
    baseline["telemetry"].pop("engine_mode")
    for result in (body, baseline):
        result["telemetry"].pop("latency_ms")
    assert body == baseline


def test_projected_drift_retries_once(tmp_path, monkeypatch):
    baseline = check(post_gate(), 200)
    student = student_graph(tmp_path, "Sub")
    assert student is not None
    monkeypatch.setattr(main, "student", student)
    scores = []
    original = export.ssim

    def record(*args):
        scores.append(original(*args))
        return scores[-1]

    monkeypatch.setattr(export, "ssim", record)
    assert_fallback(baseline)
    assert len(scores) == 2 and scores[0] < SSIM_FLOORS["avatar"] <= scores[1]


@pytest.mark.parametrize("preset", ("avatar", "scene"))
def test_exact_floor_and_next_float_below(preset, monkeypatch):
    monkeypatch.setattr(main, "student", lambda rgb, preset, theme_id: rgb)
    floor = SSIM_FLOORS[preset]
    scores = Mock(side_effect=[floor, np.nextafter(floor, 0), 0.55])
    monkeypatch.setattr(export, "ssim", scores)
    assert check(post_gate(preset), 200)["telemetry"]["engine_mode"] == "v2_neural"
    retry = check(post_gate(preset), 200)["telemetry"]
    assert retry["engine_mode"] == "v1_fallback" and retry["ssim_score"] == 0.55


@pytest.mark.parametrize("bad", [RuntimeError("runtime failure"), np.nan, 1.1])
def test_student_error_or_invalid_values(monkeypatch, bad):
    baseline = check(post_gate(), 200)

    def predict(rgb, preset, theme_id):
        if isinstance(bad, Exception):
            raise bad
        return np.full_like(rgb, bad)

    monkeypatch.setattr(main, "student", predict)
    assert_fallback(baseline)


@pytest.mark.parametrize("failure", ["block", "alpha", "palette", "both"])
def test_invariant_rejection_and_failed_retry(monkeypatch, failure):
    baseline = check(post_gate(), 200)
    monkeypatch.setattr(main, "student", lambda rgb, preset, theme_id: rgb)
    original = export.verify
    calls = 0

    def corrupt(native, scaled, table, k, h, w, n):
        nonlocal calls
        calls += 1
        if calls == 1 or failure == "both":
            if failure == "block":
                scaled[0, 0, 0] ^= 1
            else:
                native[0, 0] = (1, 2, 3, 127 if failure == "alpha" else 255)
                scaled[:n, :n] = native[0, 0]
        return original(native, scaled, table, k, h, w, n)

    monkeypatch.setattr(export, "verify", corrupt)
    if failure == "both":
        assert check(post_gate(), 500) == MOCK["errors"]["500"]
    else:
        assert_fallback(baseline)
    assert calls == 2


def test_icon_routes_v1_by_default_and_honors_override(monkeypatch):
    student = Mock(side_effect=lambda rgb, preset, theme_id: rgb)
    monkeypatch.setattr(main, "student", student)
    body = check(post("icon"), 200)
    assert body["telemetry"]["engine_mode"] == "v1_deterministic"
    assert student.call_count == 0

    fields = dict(MOCK["formFields"]["icon"])
    icon_frame = np.zeros((48, 48, 4), dtype=np.uint8)
    icon_frame[10:38, 10:38] = (200, 120, 60, 255)
    _, _, mode = neural.render(
        icon_frame,
        framing.Models(),
        lambda rgb, preset, theme_id: rgb,
        use_neural_for_icons=True,
        **fields,
    )
    assert mode == "v2_neural"

    floor = SSIM_FLOORS["icon"]
    monkeypatch.setattr(export, "ssim", Mock(side_effect=[np.nextafter(floor, 0), floor]))
    _, _, fallback_mode = neural.render(
        icon_frame,
        framing.Models(),
        lambda rgb, preset, theme_id: rgb,
        use_neural_for_icons=True,
        **fields,
    )
    assert fallback_mode == "v1_fallback"


@pytest.mark.parametrize(("theme", "index"), [("none", 0), ("medieval", 1), ("darkfantasy", 2)])
def test_theme_routing_matrix(tmp_path, monkeypatch, theme, index):
    student_graph(tmp_path)
    monkeypatch.setattr(weights, "STUDENT_PIN", None)
    assert neural.load_student(tmp_path) is None
    assert not client.get("/api/v1/health").json()["nafnet_student_v2"]
    baseline = check(post_gate(theme_id=theme), 200)
    assert baseline["telemetry"]["engine_mode"] == "v1_deterministic"

    path = tmp_path / weights.STUDENT
    pin = (hashlib.sha256(path.read_bytes()).hexdigest(), path.stat().st_size)
    monkeypatch.setattr(weights, "STUDENT_PIN", pin)
    session = neural._session(path)
    run = Mock(wraps=session.run)
    monkeypatch.setattr(session, "run", run)
    monkeypatch.setattr(neural, "_session", lambda _: session)
    monkeypatch.setattr(main, "student", neural.load_student(tmp_path))
    assert client.get("/api/v1/health").json()["nafnet_student_v2"]
    check(post_gate(theme_id=theme), 200)
    run.assert_called_once()
    feeds = run.call_args.args[1]
    assert set(feeds) == {"image", "preset_id", "theme_id"}
    assert feeds["theme_id"].dtype == np.int64
    assert feeds["theme_id"].tolist() == [index]
    assert feeds["preset_id"].tolist() == [0]

    run.side_effect = RuntimeError("runtime failure")
    fallback = check(post_gate(theme_id=theme), 200)
    assert fallback["telemetry"]["engine_mode"] == "v1_fallback"
    for field in ("native_1x_png", "scaled_nx_png", "palette_hex", "manifest"):
        assert fallback[field] == baseline[field]


@pytest.mark.parametrize("malformed", ["missing", "wrong_type", "wrong_shape"])
def test_invalid_theme_input_is_not_servable(tmp_path, malformed):
    student_graph(tmp_path)
    path = tmp_path / weights.STUDENT
    model = onnx.load(path)
    theme = model.graph.input[-1].type.tensor_type
    if malformed == "missing":
        del model.graph.input[-1]
    elif malformed == "wrong_type":
        theme.elem_type = TensorProto.FLOAT
    else:
        theme.shape.dim[0].dim_value = 2
    onnx.save(model, path)
    pin = (hashlib.sha256(path.read_bytes()).hexdigest(), path.stat().st_size)
    assert neural.load_student(tmp_path, expected_pin=pin) is None
