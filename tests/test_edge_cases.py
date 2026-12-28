from io import BytesIO

import numpy as np
import png
import pytest
from PIL import Image, ImageOps
from test_api import check, chunk, image, post

from api.upload import LIMIT, decode
from engine import framing


def encoded(pic, fmt="PNG", **options):
    stream = BytesIO()
    pic.save(stream, fmt, **options)
    return stream.getvalue()


def marked(size=(9, 5), mode="RGB"):
    pic = Image.new(mode, size)
    pic.putpixel((0, 0), 255 if mode == "L" else (255, 0, 0))
    return pic


@pytest.mark.parametrize("orientation", range(1, 9))
def test_orientation_before_detector(orientation):
    pic = marked()
    exif = pic.getexif()
    exif[274] = orientation
    data = encoded(pic, exif=exif)
    with Image.open(BytesIO(data)) as source:
        expected = np.asarray(ImageOps.exif_transpose(source).convert("RGBA"))
    frame = decode(data, "image/png")
    np.testing.assert_array_equal(frame, expected)
    seen = []

    def detector(rgb):
        seen.append(rgb)
        return [[0, 0, 2, 2] + [0] * 11]

    crop, _ = framing.prepare(
        frame, "avatar", "32x32", False, True, framing.Models(yunet=detector)
    )
    np.testing.assert_array_equal(seen[0], expected[..., :3])
    np.testing.assert_array_equal(crop, expected[:3, :3])


@pytest.mark.parametrize("w,h", [(8, 64), (16, 64), (64, 64), (64, 16), (64, 8)])
def test_scene_edges(w, h):
    frame = np.zeros((h, w, 4), np.uint8)
    frame[..., 3] = 255
    frame[0, :, 0], frame[-1, :, 0] = 1, 2
    frame[:, 0, 1], frame[:, -1, 1] = 3, 4
    args = frame, "scene", "64x64", False, False
    default, _ = framing.prepare(*args)
    contain, _ = framing.prepare(*args, framing="contain")
    cover, _ = framing.prepare(*args, framing="cover")
    np.testing.assert_array_equal(default, contain)
    y, x = (64 - h) // 2, (64 - w) // 2
    np.testing.assert_array_equal(contain[y : y + h, x : x + w], frame)
    side = min(h, w)
    y, x = (h - side) // 2, (w - side) // 2
    np.testing.assert_array_equal(cover, frame[y : y + side, x : x + side])


@pytest.mark.parametrize("size", [(1, 1), (3, 3)])
def test_nearest(size, monkeypatch):
    frame = decode(encoded(marked(size)), "image/png")
    seen = []
    convert = framing.convert

    def capture(image, **fields):
        seen.append(image)
        return convert(image, **fields)

    monkeypatch.setattr(framing, "convert", capture)
    check(post("scene", data=encoded(marked(size)), grid_size="8x8"), 200)
    x, y = [((np.arange(8) + 0.5) * n / 8).astype(int) for n in size]
    np.testing.assert_array_equal(seen[0], frame[y[:, None], x])


def test_pixel_limit():
    exact = encoded(marked((4096, 4096), "L"))
    assert decode(exact, "image/png").shape == (4096, 4096, 4)
    assert 24929 * 673 == 16777217
    check(post(data=encoded(marked((24929, 673), "L"))), 413)


@pytest.mark.parametrize("extra,status", [(0, 200), (1, 413)])
def test_file_limit(extra, status):
    data = image("scene")
    pad = chunk(b"paDd", bytes(LIMIT + extra - len(data) - 12))
    padded = data[:-12] + pad + data[-12:]
    assert len(padded) == LIMIT + extra
    check(post("scene", data=padded), status)


@pytest.mark.parametrize(
    "mode", ["L", "P", "I;16", "CMYK", "progressive", "interlaced"]
)
def test_color_inputs(mode):
    mime = "image/png"
    if mode == "interlaced":
        buf = BytesIO()
        png.Writer(9, 5, greyscale=True, interlace=True).write(
            buf, [[255] + [0] * 8] * 5
        )
        data = buf.getvalue()
        assert data[28] == 1
    elif mode in ("CMYK", "progressive"):
        mime = "image/jpeg"
        data = encoded(
            marked().convert("CMYK" if mode == "CMYK" else "RGB"),
            "JPEG",
            progressive=mode == "progressive",
        )
    else:
        data = encoded(marked(mode="L").convert(mode))
    frame = decode(data, mime)
    assert frame.shape == (5, 9, 4) and frame.dtype == np.uint8
    assert (frame[..., 3] == 255).all()
    assert frame[0, 0, 0] > frame[-1, -1, 0]


def test_unsupported():
    for fmt, mime in [("GIF", "image/gif"), ("WEBP", "image/webp")]:
        check(post(data=encoded(marked(), fmt), mime=mime), 415)
    animated = encoded(
        marked(),
        save_all=True,
        append_images=[marked().transpose(Image.Transpose.FLIP_TOP_BOTTOM)],
    )
    check(post(data=animated), 415)


def test_invalid_inputs():
    data = encoded(marked())
    for bad in (data[:-1], data[:8] + b"spoof"):
        check(post(data=bad), 400)
    for mode, color in [("RGBA", 0), ("RGB", "white")]:
        check(post(data=encoded(Image.new(mode, (8, 8), color))), 422)
    check(post("icon", data=data, remove_bg=False), 422)
    for field in ("preset", "unknown"):
        check(post(extras=[(field, (None, "avatar"))]), 422)


@pytest.mark.parametrize("axis", [7, 8, 512, 513, 519])
def test_grid(axis):
    for grid in (f"{axis}x8", f"8x{axis}", f"{axis}x{axis}"):
        check(
            post("scene", grid_size=grid, scale_factor=2),
            200 if axis in (8, 512) else 422,
        )
