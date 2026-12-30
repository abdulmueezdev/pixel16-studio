"""Validate M6 sources and every external model artifact without allocating a GPU."""

from __future__ import annotations

import argparse
import importlib.util
import json
import os
from pathlib import Path

from PIL import Image

from ml.gen_pairs import (
    _load_rgba,
    pixel_hash,
    validate_manifest_coverage,
    validate_source_geometry,
    validate_source_row,
    verify_dinov2_bundle,
)
from ml.remote_weights import isnet_pin, read_teacher, validate_remote_manifest
from ml.source_hygiene import blacklisted, blocked_seeds
from ml.teachers import verify_artifact_manifest, verify_directory_manifest
from ml.themes.clearance import PINS, screen, verify_pins
from ml.train_student import verify_lpips_bundle


def _path(root: Path, raw: str) -> Path:
    path = Path(raw)
    return path if path.is_absolute() else root / path


def _verify_dir_or_remote(
    directory: Path,
    manifest_path: Path,
    expected_license: str,
    *,
    label: str,
    remote_artifacts: list[str],
    expected_model: str | None = None,
    expected_training_data: str | None = None,
) -> None:
    if manifest_path.is_file():
        screen(json.loads(manifest_path.read_text()))
    if directory.exists():
        if expected_model is not None:
            verify_dinov2_bundle(directory, manifest_path)
        else:
            verify_directory_manifest(directory, manifest_path, expected_license)
        return
    if manifest_path.is_file():
        manifest = json.loads(manifest_path.read_text())
        if manifest.get("remote_fetch") is True:
            validate_remote_manifest(
                manifest,
                expected_license,
                require_files=True,
                expected_model=expected_model,
                expected_training_data=expected_training_data,
            )
            remote_artifacts.append(label)
            return
    if expected_model is not None:
        verify_dinov2_bundle(directory, manifest_path)
    else:
        verify_directory_manifest(directory, manifest_path, expected_license)


def job_inputs(config_path):
    path = Path(config_path).resolve()
    config = json.loads(path.read_text())
    root = path.parent
    if config.get("phase") == "C1":
        from ml.c1_scope import scope
        seeds = config.get("seeds_per_attempt")
        if type(seeds) is not int or seeds < 1:
            raise ValueError("seeds_per_attempt must be a positive integer")
        if config.setdefault("target_mode", "projected_theme") not in ("projected_theme", "v1"):
            raise ValueError("invalid target_mode")
        config.setdefault("source_blacklist", [])
        config["min_pairs"] = config["max_pairs"] = scope()["C1_PAIRS_PER_THEME"]
        root = (root / os.environ.get("C1_INPUT_ROOT", config["input_root"])).resolve()
    return config, root


def preflight(config_path: str | Path) -> dict:
    config, root = job_inputs(config_path)
    source_manifest = _path(root, config["source_manifest"])
    teacher_config, teacher_root = read_teacher(config, root)
    screen([config, teacher_config])
    c1 = config.get("phase") == "C1"
    verify_pins()
    remote_artifacts: list[str] = []
    staged = {}
    if c1 or "recipe_root" in config:
        recipe_root = _path(root, config["recipe_root"])
        if c1 and not recipe_root.exists():
            remote_artifacts.extend(PINS["approved"])
        else:
            staged = verify_pins(recipe_root)
    base = _path(teacher_root, teacher_config["base_dir"])
    base_manifest = _path(teacher_root, teacher_config["base_license_manifest"])
    unet = _path(teacher_root, teacher_config["unet_checkpoint"])
    unet_manifest = Path(str(unet) + ".license.json")
    if unet_manifest.is_file():
        screen(json.loads(unet_manifest.read_text()))
    adapter = _path(teacher_root, teacher_config["adapter_dir"])
    adapter_manifest = _path(teacher_root, teacher_config["adapter_license_manifest"])
    if teacher_config.get("kind") != "sdxl-lightning-4step-t2i-adapter":
        raise ValueError(
            "M6 teacher must be the supported four-step SDXL-Lightning adapter"
        )
    if c1:
        evidence = json.loads(base_manifest.read_text())
        if (
            teacher_config["adapter_kind"] != "canny"
            or evidence["repo_id"] != "stabilityai/stable-diffusion-xl-base-1.0"
            or not any(
                f["path"] == "unet/diffusion_pytorch_model.fp16.safetensors"
                and f.get("bytes") == 5135149760
                and f["sha256"]
                == "83e012a805b84c7ca28e5646747c90a243c65c8ba4f070e2d7ddc9d74661e139"
                for f in evidence["files"]
            )
        ):
            raise ValueError("C1 needs Canny and the pinned SDXL base UNet")
        for key in ("max_pairs", "max_attempts", "max_seconds"):
            if type(config.get(key)) is not int or config[key] < 1:
                raise ValueError(f"missing or invalid C1 cap {key}")
    _verify_dir_or_remote(
        base, base_manifest, "CreativeML Open RAIL++-M", label="sdxl_base", remote_artifacts=remote_artifacts
    )
    if not unet.exists() and unet_manifest.is_file() and json.loads(unet_manifest.read_text()).get("remote_fetch") is True:
        validate_remote_manifest(json.loads(unet_manifest.read_text()), "CreativeML Open RAIL++-M", require_files=False)
        remote_artifacts.append("sdxl_lightning_unet")
    else:
        verify_artifact_manifest(unet, "CreativeML Open RAIL++-M")
    _verify_dir_or_remote(
        adapter, adapter_manifest, "Apache-2.0", label="t2i_adapter", remote_artifacts=remote_artifacts
    )
    if teacher_config.get("adapter_kind") not in {"canny", "depth"}:
        raise ValueError("teacher adapter_kind must be canny or depth")

    minimum = int(config.get("min_pairs", 5000))
    if minimum < 1:
        raise ValueError("min_pairs must be at least 1")
    max_pairs = config.get("max_pairs")
    if max_pairs is not None and int(max_pairs) < minimum:
        raise ValueError("max_pairs must be >= min_pairs")
    max_attempts = config.get("max_attempts")
    if max_attempts is not None and int(max_attempts) < minimum:
        raise ValueError("max_attempts must be >= min_pairs")
    max_seconds = config.get("max_seconds")
    if max_seconds is not None and float(max_seconds) <= 0:
        raise ValueError("max_seconds must be positive")
    pair_floors = config.get("pair_ssim_floors")
    if pair_floors is not None:
        if not isinstance(pair_floors, dict) or set(pair_floors) != {"avatar", "icon", "scene"}:
            raise ValueError("pair_ssim_floors must define avatar, icon, and scene")
        for key, value in pair_floors.items():
            if isinstance(value, bool) or not isinstance(value, (int, float)) or not 0.0 < float(value) <= 1.0:
                raise ValueError(f"invalid pair_ssim_floors value for {key}: {value!r}")
    dino_floors = config.get("dinov2_min_cosine")
    if dino_floors is not None:
        if not isinstance(dino_floors, dict) or set(dino_floors) != {"avatar", "icon", "scene"}:
            raise ValueError("dinov2_min_cosine must define avatar, icon, and scene")
        for key, value in dino_floors.items():
            if isinstance(value, bool) or not isinstance(value, (int, float)) or not 0.0 < float(value) <= 1.0:
                raise ValueError(f"invalid dinov2_min_cosine value for {key}: {value!r}")

    seen_sources = set()
    row_hashes: list[str] = []
    rows = [json.loads(line) for line in source_manifest.read_text().splitlines() if line.strip()]
    screen(rows)
    blocked = blocked_seeds(config.get("source_blacklist", []))
    eligible = []
    excluded = []
    portrait_index = 0
    for index, row in enumerate(rows):
        planned_seed = None
        if not c1:
            planned_seed = int(config.get("seed", 2026)) + index
        elif row.get("preset") == "avatar" and row.get("source_kind") == "photo":
            planned_seed = config["seed"] + config["seeds_per_attempt"] * portrait_index
            portrait_index += 1
        if blacklisted(row, blocked, seed=planned_seed):
            excluded.append(planned_seed)
            continue
        image_path, control_path, preset, source_kind = validate_source_row(
            row, source_manifest.parent, teacher_config["adapter_kind"], row_number=index + 1
        )
        with Image.open(image_path) as image:
            source_size = image.size
            image.verify()
        with Image.open(control_path) as control:
            control_size = control.size
            control.verify()
        validate_source_geometry(source_size, control_size, preset, source_kind)
        img_hash = pixel_hash(_load_rgba(image_path))
        if blacklisted(row, blocked, digest=img_hash):
            excluded.append(planned_seed)
            continue
        eligible.append(row)
        seen_sources.add(img_hash)
        row_hashes.append(img_hash)
    rows = eligible
    if len(rows) < minimum or len(seen_sources) < minimum:
        raise ValueError(f"preflight needs at least {minimum} unique source images before teacher filtering; source_blacklist={excluded}")
    if c1:
        avatars = {
            h
            for h, row in zip(row_hashes, rows)
            if row["preset"] == "avatar"
            and row["source_kind"] == "photo"
            and row.get("theme_id", "none") == "none"
        }
        if len(avatars) < minimum:
            raise ValueError(f"too few unique C1 portraits; source_blacklist={excluded}")
    splits = validate_manifest_coverage(
        rows, seed=int(config.get("seed", 2026)), fallback_groups=row_hashes
    )

    dino_bundle = _path(root, config["dinov2_bundle"])
    dino_manifest = _path(root, config["dinov2_manifest"])
    _verify_dir_or_remote(
        dino_bundle,
        dino_manifest,
        "Apache-2.0",
        label="dinov2_small",
        remote_artifacts=remote_artifacts,
        expected_model="DINOv2-S/14",
        expected_training_data="LVD-142M",
    )
    if "lpips_bundle" in config or "lpips_manifest" in config:
        lpips_bundle = _path(root, config["lpips_bundle"])
        lpips_manifest = _path(root, config["lpips_manifest"])
        lpips = verify_lpips_bundle(lpips_bundle, lpips_manifest)
        factory_module = lpips["factory"].partition(":")[0]
        if importlib.util.find_spec(factory_module) is None:
            raise ValueError(f"LPIPS feature factory module is missing: {factory_module}")
    exemplar_count = 0
    exemplar_manifest = config.get("theme_exemplar_manifest")
    themes = {row.get("theme_id", "none") for row in rows} | {config.get("theme_id", "none")}
    themes.discard("none")
    if themes and not exemplar_manifest:
        raise ValueError("themed runs require exemplar provenance")
    if exemplar_manifest is not None:
        from ml.themes.bank import validate_bank_manifest

        sprites = validate_bank_manifest(_path(root, exemplar_manifest))
        screen(sprites)
        if themes - {sprite["theme_id"] for sprite in sprites}:
            raise ValueError("missing exemplar provenance for requested theme")
        exemplar_count = len(sprites)
    details = {}
    if c1:
        from ml.c1_scope import profile
        from ml.themes.exemplars import TEMPLATES, template
        from ml.themes.train_lora import recipe

        for theme in TEMPLATES:
            cfg = recipe(theme)
            if (
                not template(theme).is_file()
                or cfg["training_base"] != evidence["repo_id"]
                or (cfg["rank"], cfg["alpha"], cfg["steps"]) != (16, 8, 750)
            ):
                raise ValueError("missing C1 mannequin or incorrect LoRA plan")
        pin = isnet_pin(
            fetch=Path("/content/pixel16").resolve()
            == Path(__file__).resolve().parents[1]
        )
        if not pin["verified"]:
            remote_artifacts.append("isnet")
        details = {
            "isnet": pin,
            "phase": "C1",
            "scope": profile(),
            "seeds_per_attempt": config["seeds_per_attempt"],
            "target_mode": config["target_mode"],
            "eligible_portraits": len(avatars),
            "target_per_theme": config["max_pairs"],
        }
    return {
        **details,
        "status": "PREFLIGHT_PASS",
        "source_blacklist": excluded,
        "source_rows": len(rows),
        "unique_source_files": len(seen_sources),
        "min_pairs": minimum,
        "splits": splits,
        "recipe_pins": "staged" if staged else "metadata-only",
        "theme_exemplars": exemplar_count,
        "remote_fetch_artifacts": remote_artifacts,
        "teacher": "SDXL-Lightning-4-step + T2I-Adapter",
        "gpu_allocated": False,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", required=True)
    args = parser.parse_args()
    print(json.dumps(preflight(args.config), sort_keys=True))


if __name__ == "__main__":
    main()
