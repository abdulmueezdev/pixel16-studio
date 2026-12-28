import base64
import hashlib
import json
from pathlib import Path

import numpy as np
import png
import pytest

from engine import color
from engine.export import GRIDS, convert, hex_file, verify
from engine.spatial import area, collapse, ssim

MOCK = json.loads(Path("contracts/mock_responses.json").read_text())
RECORDS = [
    "e4a891edde76d2684e75e35e57a33451b78c4fae86b6f9bf89a1a69af7ceea7d",
    "1fddd11d906dfd8560c79ec7c2431a7dc942d2df8d311267a8239cf0c40a3eef",
    "856c98bd579842dbcdd8915e419f4e040d9bff5f8164b1564d1e05a31ceba675",
    "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
]


def decode(result, key="native_1x_png"):
    w, h, rows, _ = png.Reader(bytes=base64.b64decode(result[key])).asRGBA8()
    return np.array(list(rows), np.uint8).reshape(h, w, 4)


def fixture(preset, grid):
    w, h = map(int, grid.split("x"))
    y, x = np.indices((h, w))
    frame = np.zeros((h, w, 4), np.uint8)
    frame[..., 3] = 255
    rgb = frame[..., :3]
    table = color.brand()
    if preset == "avatar":
        s = w / 32
        rgb[:] = table[4]
        rgb[(x - w // 2) ** 2 + (y - h // 2) ** 2 < (w * 0.39) ** 2] = table[12]
        rgb[(x - w // 2) ** 2 + (y - h // 2) ** 2 < (w * 0.38) ** 2] = table[13]
        rgb[
            ((x - w // 2) ** 2 + (y - h // 2) ** 2 < (w * 0.41) ** 2) & (y < h * 0.37)
        ] = table[1]
        rgb[
            (abs(abs(x - w // 2) - round(5 * s)) <= round(s))
            & (abs(y - h // 2) <= round(s))
        ] = table[0]
        rgb[(abs(x - w // 2) <= round(3 * s)) & (abs(y - (h // 2 + round(6 * s))) < max(1, round(s)))] = table[9]
    elif preset == "icon":
        frame[:] = 0
        frame[2:-2, 2:-2] = [*table[16], 255]
        rgb[3:5, 3:-4] = table[18]
        rgb[6:-5, 6:-5] = table[1]
    else:
        rgb[:] = np.linspace(table[2], table[6], h)[:, None]
        rgb[(x - w // 3) ** 2 + (y - h // 3) ** 2 < (h // 5) ** 2] = table[16]
        rgb[y > h * 0.7 + np.sin(x / 12) * 6] = table[1]
    return frame


def options(preset, grid):
    opts = MOCK["formFields"][preset].copy()
    for key in ("remove_bg", "face_crop"):
        del opts[key]
    return dict(opts, grid_size=grid)


def test_tables(tmp_path, monkeypatch):
    schema = json.loads(Path("contracts/api_contract.json").read_text())["components"][
        "schemas"
    ]
    tables = MOCK["listPalettes"]["palettes"]
    assert [p["id"] for p in tables] == schema["LockedId"]["enum"] + [color.ADAPTIVE]
    for p, n, digest in zip(tables, (32, 32, 32, 0), RECORDS, strict=True):
        assert len(set(p["colors"])) == len(p["colors"]) == n
        assert hashlib.sha256("".join(p["colors"]).encode()).hexdigest() == digest
    data = json.loads(color.BRAND.read_text())
    assert data["colors"] == tables[0]["colors"]
    f = np.full((32, 32, 4), 255, np.uint8)
    f[..., :3] = color.brand()[0]
    opts = options("avatar", "32x32") | {"palette_id": "Pixel16-32"}
    before = convert(f, **opts)[0]
    path = tmp_path / "palette.json"
    data["colors"][0] = "#0E1327"
    path.write_text(json.dumps(data))
    monkeypatch.setattr(color, "BRAND", path)
    assert before["palette_hex"] != convert(f, **opts)[0]["palette_hex"] == ["#0E1327"]


def test_color():
    rgb = np.random.default_rng(0).random((1000, 3))
    assert abs(color.srgb(color.oklab(rgb)) - rgb).max() < 1e-4
    assert np.allclose(
        color.oklab(np.array([1.0, 0, 0])), [0.627955, 0.224863, 0.125846], atol=1e-6
    )
    assert color.nearest(np.zeros(3), np.array([[1, 0, 0], [-1, 0, 0]])) == 0


def test_bayer(monkeypatch):
    rgb = np.full((8, 8, 3), 0.5)
    seen = []
    original = color.nearest

    def capture(points, centers):
        seen.append(points.copy())
        return original(points, centers)

    monkeypatch.setattr(color, "nearest", capture)
    for strength in (0, 0.2):
        color.project(rgb, np.ones((8, 8), bool), 32, "Pixel16-32", strength, False)
        matrix = np.array(
            [[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]
        )
        assert np.allclose(
            seen[-1][..., 0],
            color.oklab(rgb)[..., 0] + strength * (np.tile(matrix, (2, 2)) / 16 - 0.5),
        )


@pytest.mark.parametrize("preset,grid", [(p, g) for p in GRIDS for g in GRIDS[p]])
@pytest.mark.parametrize("n", [2, 3, 4, 8])
def test_exports(preset, grid, n):
    opts = dict(options(preset, grid), palette_id="Pixel16-32", scale_factor=n)
    result, score = convert(fixture(preset, grid), **opts)
    assert np.isfinite(score)
    native = decode(result)
    scaled = decode(result, "scaled_nx_png")
    w, h = map(int, grid.split("x"))
    indices = verify(native, scaled, color.brand(), opts["max_colors"], h, w, n)
    expected = [bytes(color.brand()[i]).hex().upper() for i in indices]
    manifest = json.loads(json.dumps(result["manifest"]))
    assert hex_file(manifest) == "".join(c + "\n" for c in expected)
    assert (
        result["palette_hex"] == manifest["palette_hex"] == ["#" + c for c in expected]
    )
    if preset == "icon":
        assert not native[0].any() and np.any(
            native[-3, 2:-2, :3] != native[-4, 2:-2, :3]
        )


@pytest.mark.parametrize("grid,k", [("32x32", 16), ("48x48", 16), ("64x64", 20), ("64x64", 24)])
def test_avatar_adaptive_silhouette(grid, k):
    f = fixture("avatar", grid)
    f[:4, :, 3] = 0
    f[:, :4, 3] = 0
    f[:, -4:, 3] = 0
    result, score = convert(
        f,
        preset="avatar",
        grid_size=grid,
        palette_id=color.ADAPTIVE,
        max_colors=k,
        scale_factor=4,
        dither_strength=0,
        outline_mode="sel-out",
        face_roi=(0.2, 0.25, 0.8, 0.75),
    )
    assert np.isfinite(score)
    native = decode(result)
    scaled = decode(result, "scaled_nx_png")
    w, h = map(int, grid.split("x"))
    table = np.array(
        [list(bytes.fromhex(c[1:])) for c in result["palette_hex"]], np.uint8
    )
    verify(native, scaled, table, k, h, w, 4)
    assert "#0E1326" in result["palette_hex"]
    assert tuple(native[4, 4, :3]) == (0x0E, 0x13, 0x26)
    assert len(result["palette_hex"]) <= k


def test_adaptive():
    f = fixture("avatar", "32x32")
    opts = dict(options("avatar", "32x32"), palette_id=color.ADAPTIVE)
    f[:4, :, 3] = 0
    a = convert(f, **opts)
    f[:4, :, :3] = 255
    assert a == convert(f, **opts)
    assert len(a[0]["palette_hex"]) <= 16


def test_coverage():
    f = np.full((32, 32, 4), 255, np.uint8)
    mask = f[..., 3].copy()
    mask[0, :2] = [127, 128]
    f[0, 2, 3] = 127
    assert collapse(f, 32, 32, mask)[2][0, :3].tolist() == [False, True, False]
    assert np.allclose(
        area(np.arange(3).reshape(3, 1, 1), 2, 1).ravel(), [1 / 3, 5 / 3]
    )


@pytest.mark.parametrize("k", [0, 11, 65, 12.5])
def test_budget(k):
    with pytest.raises(ValueError):
        convert(
            fixture("avatar", "32x32"), **dict(options("avatar", "32x32"), max_colors=k)
        )


def test_corruption():
    a = np.full((2, 2, 4), 255, np.uint8)
    b = a.repeat(2, 0).repeat(2, 1)
    table = np.array([[255, 255, 255]])
    b[0, 0, 0] = 1
    with pytest.raises(ValueError):
        verify(a, b, table, 1, 2, 2, 2)
    for channel in (0, 3):
        bad = a.copy()
        bad[0, 0, channel] = 127
        with pytest.raises(ValueError):
            verify(bad, bad.repeat(2, 0).repeat(2, 1), table, 1, 2, 2, 2)


@pytest.mark.parametrize(
    "preset,grid",
    [
        ("avatar", "32x32"),
        ("avatar", "48x48"),
        ("avatar", "64x64"),
        ("icon", "16x16"),
        ("scene", "160x90"),
    ],
)
def test_calibration(preset, grid, tmp_path):
    f = fixture(preset, grid).repeat(3, 0).repeat(3, 1)
    result, score = convert(
        f, **dict(options(preset, grid), palette_id="Pixel16-32", outline_mode="none" if preset == "avatar" else options(preset, grid)["outline_mode"])
    )
    ref, _, visible = collapse(f, *[int(v) for v in grid.split("x")[::-1]])
    for key in ("native_1x_png", "scaled_nx_png"):
        (tmp_path / key).write_bytes(base64.b64decode(result[key]))
    rgb = decode(result)[..., :3] / 255
    shifted = ssim(ref, np.roll(rgb, rgb.shape[1] // 4, axis=1), visible)
    print(preset, grid, score, shifted, tmp_path)
    assert score >= 0.71 > shifted


@pytest.mark.parametrize("palette", ["Endesga 32", "DawnBringer 32", "Sweetie 16"])
def test_uncleared(palette):
    with pytest.raises(ValueError, match="Uncleared"):
        convert(
            fixture("avatar", "32x32"),
            **dict(options("avatar", "32x32"), palette_id=palette),
        )


def test_saved_gradient(tmp_path):
    frame = fixture("scene", "160x90")
    opts = dict(
        options("scene", "160x90"),
        palette_id=color.ADAPTIVE,
        max_colors=24,
        dither_strength=0.2,
    )
    result, _ = convert(frame, **opts)
    for key in ("native_1x_png", "scaled_nx_png"):
        path = tmp_path / key
        path.write_bytes(base64.b64decode(result[key]))
        result[key] = base64.b64encode(path.read_bytes())
    native = decode(result)
    scaled = decode(result, "scaled_nx_png")
    table = np.array(
        [list(bytes.fromhex(c[1:])) for c in result["palette_hex"]], np.uint8
    )
    verify(native, scaled, table, 24, 90, 160, 4)
    assert hex_file(result["manifest"]).splitlines() == [
        c[1:] for c in result["palette_hex"]
    ]
    print(tmp_path)
