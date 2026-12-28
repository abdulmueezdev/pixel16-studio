"""Run against the local Uvicorn server from the repository root."""

import base64
import json
import subprocess
from math import ceil

from test_engine import MOCK, decode, fixture

from engine.export import encode

BASE = "http://127.0.0.1:8000/api/v1/"


def curl(path, *args, data=b""):
    result = subprocess.run(
        ["curl", "-fsS", "--max-time", "30", BASE + path, *args],
        input=data,
        check=True,
        capture_output=True,
    )
    return json.loads(result.stdout)


if __name__ == "__main__":
    print(curl("health"))
    assert curl("palettes") == MOCK["listPalettes"]
    print(len(curl("avatars/predefined")["avatars"]), "avatars")
    for preset, fields in MOCK["formFields"].items():
        frame = fixture(preset, fields["grid_size"]).repeat(3, 0).repeat(3, 1)
        png = base64.b64decode(encode(frame))
        args = ["-F", "image=@-;type=image/png"]
        for key, value in fields.items():
            if isinstance(value, bool):
                value = str(value).lower()
            args.extend(["-F", f"{key}={value}"])
        times = []
        for _ in range(22):
            result = curl("convert", *args, data=png)
            assert result["telemetry"]["subject"] in {"human", "character", "unknown"}
            times.append(result["telemetry"]["latency_ms"])
        assert decode(result).size
        samples = sorted(times[2:])
        print(
            preset,
            frame.shape,
            len(png),
            len(samples),
            samples[ceil(0.95 * len(samples)) - 1],
            "ms",
        )
