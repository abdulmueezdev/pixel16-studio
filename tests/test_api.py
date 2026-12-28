import base64
import json
import struct
import threading
import zlib
from concurrent.futures import ThreadPoolExecutor

import numpy as np
import pytest
from fastapi.testclient import TestClient
from jsonschema import Draft202012Validator
from test_engine import MOCK, decode, fixture

from api import main, upload
from engine.export import encode, hex_file

client = TestClient(main.app)
URL = "/api/v1/convert"


def image(preset):
    frame = fixture(preset, MOCK["formFields"][preset]["grid_size"])
    return base64.b64decode(encode(frame.repeat(3, 0).repeat(3, 1)))


def check(response, status):
    assert response.status_code == status, response.text[:160]
    path = response.request.url.path
    operation = upload.CONTRACT["paths"][path][response.request.method.lower()]
    schema = operation["responses"][str(status)]["content"]["application/json"][
        "schema"
    ]
    payload = response.json()
    Draft202012Validator(
        dict(schema, components=upload.CONTRACT["components"])
    ).validate(payload)
    return payload


def post(preset="avatar", data=None, mime="image/png", extras=(), **changes):
    fields = dict(MOCK["formFields"][preset], **changes)
    parts = [
        (k, (None, str(v).lower() if isinstance(v, bool) else str(v)))
        for k, v in fields.items()
    ]
    return client.post(
        URL,
        files=[
            ("image", ("input", image(preset) if data is None else data, mime)),
            *parts,
            *extras,
        ],
    )


def test_routes(tmp_path, monkeypatch):
    monkeypatch.setattr(main, "models", main.framing.Models())
    monkeypatch.setattr(main, "student", None)
    assert client.get("/openapi.json").json() == upload.CONTRACT
    assert check(client.get("/api/v1/health"), 200) == dict.fromkeys(
        MOCK["health"], False
    )
    assert check(client.get("/api/v1/palettes"), 200) == MOCK["listPalettes"]
    path = tmp_path / "catalog.json"
    monkeypatch.setattr(main, "catalog", path)
    url = "/api/v1/avatars/predefined"
    assert check(client.get(url), 200) == MOCK["emptyGallery"]
    catalog = MOCK["listPredefinedAvatars"]
    path.write_text(json.dumps(catalog))
    assert check(client.get(url), 200) == catalog
    for bad in (
        "{",
        json.dumps({"avatars": catalog["avatars"] * 2}),
        json.dumps({"avatars": [{}]}),
    ):
        path.write_text(bad)
        assert check(client.get(url), 500)["error"]["code"] == "catalog_unavailable"


def circle_models():
    def cutout(rgb):
        h, w = rgb.shape[:2]
        y, x = np.indices((h, w))
        return (((x - w / 2) / (w * 0.42)) ** 2 + ((y - h / 2) / (h * 0.46)) ** 2 < 1.0).astype(
            np.float32
        )

    return main.framing.Models(isnet_cpu=cutout)


@pytest.mark.parametrize("preset", MOCK["formFields"])
def test_conversion(preset, monkeypatch):
    monkeypatch.setattr(main, "models", circle_models())
    result = check(post(preset), 200)
    fields = MOCK["formFields"][preset]
    manifest = result["manifest"]
    colors = result["palette_hex"]
    assert manifest == {
        key: fields[key] for key in manifest if key != "palette_hex"
    } | {"palette_hex": colors}
    assert hex_file(manifest) == "".join(c[1:] + "\n" for c in colors)
    assert len(colors) == result["telemetry"]["unique_colors"] <= fields["max_colors"]
    native = decode(result)
    assert native.shape[:2] == tuple(map(int, fields["grid_size"].split("x")))[::-1]
    assert set(np.unique(native[..., 3])) <= {0, 255}
    assert {
        "#" + bytes(c).hex().upper() for c in native[native[..., 3] == 255, :3]
    } == set(colors)
    n = fields["scale_factor"]
    assert np.array_equal(
        decode(result, "scaled_nx_png"), native.repeat(n, 0).repeat(n, 1)
    )


def test_avatar_64_max_colors_24(monkeypatch):
    monkeypatch.setattr(main, "models", circle_models())
    data = base64.b64decode(encode(fixture("avatar", "64x64").repeat(3, 0).repeat(3, 1)))
    result = check(post("avatar", data=data, grid_size="64x64", max_colors=24), 200)
    assert result["manifest"]["grid_size"] == "64x64"
    assert result["manifest"]["max_colors"] == 24
    assert "#0E1326" in result["palette_hex"]
    assert decode(result).shape == (64, 64, 4)


def chunk(name, data):
    return (
        struct.pack(">I", len(data))
        + name
        + data
        + struct.pack(">I", zlib.crc32(name + data))
    )


def test_inputs(monkeypatch):
    monkeypatch.setattr(main, "models", main.framing.Models())
    png = image("avatar")
    huge = (
        png[:8] + chunk(b"IHDR", struct.pack(">II", 4097, 4096) + png[24:29]) + png[33:]
    )
    animated = png[:33] + chunk(b"acTL", struct.pack(">II", 2, 0)) + png[33:]
    for status, response in [
        (400, post(data=png[:20], remove_bg=False)),
        (400, post(data=animated, remove_bg=False)),
        (413, post(data=huge, remove_bg=False)),
        (413, post(data=b"x" * (upload.LIMIT + 1), remove_bg=False)),
        (413, post(data=b"x" * upload.BODY_LIMIT, remove_bg=False)),
        (415, post(mime="image/jpeg", remove_bg=False)),
        (422, post(dither_strength=0.2, remove_bg=False)),
        (503, post(remove_bg=True)),
    ]:
        assert check(response, status) == MOCK["errors"][str(status)]

    def fail(*args, **kwargs):
        raise ValueError("secret")

    monkeypatch.setattr(main.framing, "render", fail)
    assert check(post(remove_bg=False), 500) == MOCK["errors"]["500"]


def test_invalid_requests():
    for response in [
        post(data=b""),
        post(data=base64.b64decode(encode(np.zeros((8, 8, 4), np.uint8)))),
        post(extras=[("preset", (None, "avatar"))]),
        post(extra="x"),
        post(face_crop="True"),
        post(max_colors="1e1"),
        post(grid_size="513x16"),
        post("scene", dither_strength="0.14"),
        post("icon", data=image("avatar"), remove_bg=False),
        post(palette_id="Sweetie 16"),
        post("scene", remove_bg=True),
    ]:
        check(response, 422)


def test_orientation():
    png = image("icon")
    exif = b"II*\x00" + struct.pack("<IH" + "HHII" + "I", 8, 1, 274, 3, 1, 6, 0)
    rotated = png[:33] + chunk(b"eXIf", exif) + png[33:]
    assert np.array_equal(
        upload.decode(rotated, "image/png"),
        np.rot90(upload.decode(png, "image/png"), -1),
    )


def test_convert_concurrency_limit(monkeypatch):
    monkeypatch.setattr(main, "models", circle_models())
    original = main.process
    lock = threading.Lock()
    entered = 0
    both_entered = threading.Event()
    release = threading.Event()

    def slow_process(*args, **kwargs):
        nonlocal entered
        with lock:
            entered += 1
            if entered == main.MAX_CONCURRENT_CONVERSIONS:
                both_entered.set()
        release.wait(timeout=5)
        return original(*args, **kwargs)

    monkeypatch.setattr(main, "process", slow_process)
    try:
        with ThreadPoolExecutor(max_workers=2) as pool:
            futures = [pool.submit(post, "avatar") for _ in range(2)]
            assert both_entered.wait(timeout=5)
            busy = post("avatar")
            assert busy.headers.get("retry-after") == "1"
            payload = check(busy, 503)
            assert payload["error"]["field"] is None
            release.set()
            assert all(future.result(timeout=5).status_code == 200 for future in futures)
    finally:
        release.set()

    def boom(*args, **kwargs):
        raise RuntimeError("boom")

    monkeypatch.setattr(main, "process", boom)
    assert check(post("avatar"), 500) == MOCK["errors"]["500"]
    monkeypatch.setattr(main, "process", original)
    assert check(post("avatar"), 200)["telemetry"]["engine_mode"] == "v1_deterministic"
