"""Run real CPU identity inference before spending any pair attempts."""

import argparse
import json
from pathlib import Path

from PIL import Image

from ml.gen_pairs import _resolve_asset, _verify_source
from ml.remote_weights import _stream_verified
from ml.teachers import verify_artifact_manifest
from ml.themes.clearance import PINS, verify_pins
from ml.themes.identity import analyze

FIXTURE = Path(__file__).parent / "fixtures/portrait.jpg"
CACHE = Path("work/mediapipe")


class InfraError(RuntimeError):
    """An analysis failure that must never enter the quality census."""


def weights(directory: Path) -> dict[str, Path]:
    """Reuse or fetch just the three pinned CPU models."""
    verify_pins()
    paths = {}
    for key, item in PINS["approved"].items():
        if key.startswith("mediapipe_"):
            path = (directory / item["path"]).resolve()
            if directory.resolve() not in path.parents:
                raise ValueError("recipe path escapes model directory")
            _stream_verified(item["url"], path, item["sha256"], item["bytes"])
            paths[key] = path
    return paths


def portrait(manifest: Path | None) -> Path:
    if manifest is None:
        verify_artifact_manifest(FIXTURE, "CC0-1.0")
        return FIXTURE
    with manifest.open() as rows:
        for line in rows:
            if line.strip():
                row = json.loads(line)
                if row["preset"] == "avatar":
                    _verify_source(row)
                    return _resolve_asset(manifest.parent.resolve(), row["image"])
    raise ValueError("no avatar in source manifest")


def canary(manifest=None, paths=None, *, cache=CACHE):
    """C1 checks its first licensed avatar. C2 carries only a public CC0 photo."""
    try:
        source = portrait(manifest)
        if paths is None:
            paths = weights(cache)
        with Image.open(source) as image:
            head, palette, edges = analyze(image, paths)
            if (
                min(head.size) <= 0
                or not {"skin", "hair"} <= palette.keys()
                or edges.size != image.size
                or not edges.getbbox()
            ):
                raise ValueError("incomplete identity output")
            print(f"[identity] PASS head={head.size} edges={edges.size}", flush=True)
    except Exception as exc:
        raise InfraError(f"INFRA_ERROR identity canary: {exc}") from exc


if __name__ == "__main__":
    from ml.c1_scope import selected_stages

    parser = argparse.ArgumentParser()
    parser.add_argument("--manifest", type=Path)
    parser.add_argument("--c1", action="store_true")
    args = parser.parse_args()
    if not args.c1 or "pairs" in selected_stages():
        canary(args.manifest)
