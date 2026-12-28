import json
import re
import subprocess
from pathlib import Path

import numpy as np
from fastapi import Request
from jsonschema import Draft202012Validator
from python_multipart.exceptions import MultipartParseError
from starlette.datastructures import Headers, UploadFile
from starlette.formparsers import MultiPartException, MultiPartParser

ROOT = Path(__file__).resolve().parents[1]
CONTRACT = json.loads((ROOT / "contracts/api_contract.json").read_text())
LIMIT = 10 * 1024**2
BODY_LIMIT = LIMIT + 65536
DECODER = ROOT / "api/decoder/target/release/pixel16-decode"


def validator(name):
    return Draft202012Validator(
        dict(CONTRACT["components"]["schemas"][name], components=CONTRACT["components"])
    )


FORM = validator("ConvertRequest")


class Failure(Exception):
    def __init__(self, status=422, field=None):
        self.status = status
        self.field = field


async def bounded(request):
    size = 0
    async for chunk in request.stream():
        size += len(chunk)
        if size > BODY_LIMIT:
            raise Failure(413)
        yield chunk


class MemoryForm(MultiPartParser):
    spool_max_size = BODY_LIMIT
    complete = False

    def on_headers_finished(self):
        super().on_headers_finished()
        part = self._current_part
        mime = Headers(raw=part.item_headers).getlist("content-type")
        if len(mime) > 1 or (
            not part.file
            and mime
            and mime[0].split(";")[0].strip().lower() != "text/plain"
        ):
            raise Failure()

    def on_end(self):
        self.complete = True


async def read_form(request: Request):
    if (
        request.headers.get("content-type", "").split(";")[0].strip().lower()
        != "multipart/form-data"
    ):
        raise Failure(415)
    parser = MemoryForm(
        request.headers, bounded(request), max_files=1, max_fields=len(FORM.schema["properties"]) - 1, max_part_size=256
    )
    try:
        form = await parser.parse()
    except (MultiPartException, MultipartParseError, ValueError, KeyError):
        raise Failure() from None
    try:
        if not parser.complete or len(form.multi_items()) != len(form):
            raise Failure()
        fields = dict(form)
        image = fields.pop("image", None)
        if not isinstance(image, UploadFile) or not image.size:
            raise Failure(field="image")
        if image.size > LIMIT:
            raise Failure(413)
        if not all(isinstance(v, str) for v in fields.values()):
            raise Failure()
        return await image.read(), image.content_type, controls(fields)
    finally:
        await form.close()


def controls(fields):
    for key in ("max_colors", "scale_factor", "dither_strength"):
        value = fields.get(key, "")
        pattern = r"[0-9]+(?:[.][0-9]+)?" if key == "dither_strength" else r"[0-9]+"
        if not re.fullmatch(pattern, value):
            raise Failure(field=key)
        fields[key] = float(value) if key == "dither_strength" else int(value)
    for key in ("remove_bg", "face_crop"):
        if fields.get(key) not in ("true", "false"):
            raise Failure(field=key)
        fields[key] = fields[key] == "true"
    if not FORM.is_valid(dict(fields, image="")):
        raise Failure(
            field="dither_strength"
            if fields.get("preset") == "avatar" and fields["dither_strength"]
            else None
        )
    return fields


def _animation_chunks(data):
    # An orphan acTL alone is malformed, not a framed animation.
    offset = 8
    animated = False
    while offset + 12 <= len(data):
        size = int.from_bytes(data[offset : offset + 4], "big")
        kind = data[offset + 4 : offset + 8]
        offset += size + 12
        if offset > len(data) or kind == b"IEND":
            break
        if kind == b"acTL" and size == 8:
            animated = True
        if animated and kind == b"fcTL" and size == 26:
            return True
    return False


def decode(data, mime):
    signature = {"image/png": b"\x89PNG\r\n\x1a\n", "image/jpeg": b"\xff\xd8\xff"}.get(
        mime
    )
    if not signature or not data.startswith(signature):
        raise Failure(415)
    result = subprocess.run(
        [DECODER], input=data, capture_output=True, timeout=15, check=False
    )
    if result.returncode:
        if result.returncode == 1 and mime == "image/png" and _animation_chunks(data):
            raise Failure(415)
        raise Failure({2: 413, 1: 400}.get(result.returncode, 500))
    width = int.from_bytes(result.stdout[:4], "little")
    frame = np.frombuffer(result.stdout, np.uint8, offset=4).reshape(-1, width, 4)
    if frame[..., 3].max() < 128:
        raise Failure(field="image")
    pixels = frame.view(np.uint32).reshape(-1)
    if pixels.size > 1 and np.all(pixels == pixels[0]):
        raise Failure(field="image")
    return frame
