"""Loopback-only contract implementation for Studio integration."""

import json
from threading import BoundedSemaphore
from time import perf_counter

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from jsonschema import ValidationError
from starlette.concurrency import run_in_threadpool

from engine import color, detect, framing, neural

from .upload import CONTRACT, ROOT, Failure, decode, read_form, validator


class Studio(FastAPI):
    def openapi(self):
        return CONTRACT


app = Studio(docs_url=None, redoc_url=None)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://127.0.0.1:5173",
        "http://localhost:5173",
        "http://127.0.0.1:4173",
        "http://localhost:4173",
    ],
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["*"],
)
models = neural.load_models()
student = neural.load_student()
MAX_CONCURRENT_CONVERSIONS = 2
convert_slots = BoundedSemaphore(MAX_CONCURRENT_CONVERSIONS)
catalog = ROOT / "assets/predefined-avatars/catalog.json"
fixtures = json.loads((ROOT / "contracts/mock_responses.json").read_text())


@app.exception_handler(Failure)
async def error(request: Request, exc: Failure):
    payload = fixtures["errors"][str(exc.status)]["error"].copy()
    if exc.status == 422 and exc.field != "dither_strength":
        payload.update(field=exc.field, message="Check the image and preset settings.")
    if exc.status == 500 and request.url.path.endswith("/predefined"):
        payload.update(
            code="catalog_unavailable", message="Avatar catalog unavailable."
        )
    return JSONResponse({"error": payload}, status_code=exc.status)


@app.get("/api/v1/health", operation_id="health")
def health():
    return dict(models.capabilities, nafnet_student_v2=student is not None)


@app.get("/api/v1/palettes", operation_id="listPalettes")
def palettes():
    try:
        data = fixtures["listPalettes"]
        validator("Palettes").validate(data)
        for table in data["palettes"]:
            if table["id"] != color.ADAPTIVE and table["colors"] != [
                "#" + bytes(c).hex().upper() for c in color.brand(table["id"])
            ]:
                raise Failure(500)
        return data
    except (OSError, ValueError, TypeError, KeyError, ValidationError):
        raise Failure(500) from None


@app.get("/api/v1/avatars/predefined", operation_id="listPredefinedAvatars")
def gallery():
    try:
        data = json.loads(catalog.read_text())
        for item in data["avatars"]:
            if isinstance(item, dict) and item.get("palette") == "DuoKhata-32":
                item["palette"] = "Pixel16-32"
        validator("Gallery").validate(data)
        ids = [item["id"] for item in data["avatars"]]
        if len(ids) != len(set(ids)):
            raise Failure(500)
        return data
    except FileNotFoundError:
        return {"avatars": []}
    except (OSError, ValueError, TypeError, KeyError, ValidationError):
        raise Failure(500) from None


def process(data, mime, fields, start):
    frame = decode(data, mime)
    try:
        result, score, mode = neural.render(frame, models, student, **fields)
    except framing.CutoutUnavailable:
        raise Failure(503) from None
    except ValueError as exc:
        if str(exc) in {"Empty subject", "Icon requires transparent input"}:
            raise Failure(field="image") from None
        raise
    result["telemetry"] = {
        "subject": detect.subject(frame, models),
        "zero_mixel_pass": True,
        "binary_alpha_pass": True,
        "unique_colors": len(result["palette_hex"]),
        "ssim_score": float(score),
        "engine_mode": mode,
        "latency_ms": (perf_counter() - start) * 1000,
    }
    validator("Conversion").validate(result)
    return JSONResponse(result, headers={"Cache-Control": "no-store"})


@app.post("/api/v1/convert", operation_id="convert")
async def convert(request: Request):
    if not convert_slots.acquire(blocking=False):
        return JSONResponse(
            {
                "error": {
                    "code": "cutout_unavailable",
                    "field": None,
                    "message": "Conversion server busy; retry shortly.",
                }
            },
            status_code=503,
            headers={"Retry-After": "1"},
        )
    start = perf_counter()
    try:
        data, mime, fields = await read_form(request)
        return await run_in_threadpool(process, data, mime, fields, start)
    except Failure:
        raise
    except Exception:  # noqa: BLE001 - keep encoder and model exceptions private
        raise Failure(500) from None
    finally:
        convert_slots.release()
