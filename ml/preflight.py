"""Validate M6 sources and every external model artifact without allocating a GPU."""

from __future__ import annotations

import argparse
import importlib.util
import json
from pathlib import Path

from PIL import Image

from ml.gen_pairs import (
    _load_rgba,
    _resolve_asset,
    _verify_source,
    pixel_hash,
    verify_dinov2_bundle,
)
from ml.teachers import verify_artifact_manifest, verify_directory_manifest
from ml.train_student import verify_lpips_bundle


def _path(root: Path, raw: str) -> Path:
    path = Path(raw)
    return path if path.is_absolute() else root / path


def preflight(config_path: str | Path) -> dict:
    config_path = Path(config_path).resolve()
    root = config_path.parent
    config = json.loads(config_path.read_text())
    source_manifest = _path(root, config["source_manifest"])
    teacher_config_path = _path(root, config["teacher_config"])
    teacher_config = json.loads(teacher_config_path.read_text())
    base = _path(teacher_config_path.parent, teacher_config["base_dir"])
    base_manifest = _path(teacher_config_path.parent, teacher_config["base_license_manifest"])
    unet = _path(teacher_config_path.parent, teacher_config["unet_checkpoint"])
    adapter = _path(teacher_config_path.parent, teacher_config["adapter_dir"])
    adapter_manifest = _path(teacher_config_path.parent, teacher_config["adapter_license_manifest"])
    if teacher_config.get("kind") != "sdxl-lightning-4step-t2i-adapter":
        raise ValueError("M6 teacher must be the supported four-step SDXL-Lightning adapter")
    verify_directory_manifest(base, base_manifest, "CreativeML Open RAIL++-M")
    verify_artifact_manifest(unet, "CreativeML Open RAIL++-M")
    verify_directory_manifest(adapter, adapter_manifest, "Apache-2.0")
    if teacher_config.get("adapter_kind") not in {"canny", "depth"}:
        raise ValueError("teacher adapter_kind must be canny or depth")

    seen_sources = set()
    rows = [json.loads(line) for line in source_manifest.read_text().splitlines() if line.strip()]
    for row in rows:
        _verify_source(row)
        image_path = _resolve_asset(source_manifest.parent, row["image"])
        control_path = _resolve_asset(source_manifest.parent, row["control_image"])
        with Image.open(image_path) as image:
            image.verify()
        with Image.open(control_path) as control:
            control.verify()
        if row.get("control_kind") != teacher_config["adapter_kind"]:
            raise ValueError("source control_kind and T2I-Adapter kind differ")
        seen_sources.add(pixel_hash(_load_rgba(image_path)))
    minimum = int(config.get("min_pairs", 5000))
    if len(rows) < minimum or len(seen_sources) < minimum:
        raise ValueError(f"preflight needs at least {minimum} unique source images before teacher filtering")

    dino_bundle = _path(root, config["dinov2_bundle"])
    dino_manifest = _path(root, config["dinov2_manifest"])
    verify_dinov2_bundle(dino_bundle, dino_manifest)
    lpips_bundle = _path(root, config["lpips_bundle"])
    lpips_manifest = _path(root, config["lpips_manifest"])
    lpips = verify_lpips_bundle(lpips_bundle, lpips_manifest)
    factory_module = lpips["factory"].partition(":")[0]
    if importlib.util.find_spec(factory_module) is None:
        raise ValueError(f"LPIPS feature factory module is missing: {factory_module}")
    return {"status": "PREFLIGHT_PASS", "source_rows": len(rows),
            "unique_source_files": len(seen_sources), "min_pairs": minimum,
            "teacher": "SDXL-Lightning-4-step + T2I-Adapter", "gpu_allocated": False}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", required=True)
    args = parser.parse_args()
    print(json.dumps(preflight(args.config), sort_keys=True))


if __name__ == "__main__":
    main()
