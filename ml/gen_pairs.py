"""Create a deduplicated, provenance-carrying tar of v1-cleaned teacher pairs."""

from __future__ import annotations

import argparse
import base64
import hashlib
import io
import json
import tarfile
import tempfile
import time
from collections import defaultdict
from pathlib import Path

import numpy as np
import torch
from PIL import Image

from engine import framing
from engine.spatial import SSIM_FLOORS, collapse, ssim
from ml import candidate_debug
from ml.source_hygiene import blacklisted, blocked_seeds, check_source
from ml.teachers import load_teacher

ALLOWED_CODE_LICENSES = {"MIT", "Apache-2.0", "BSD-2-Clause", "BSD-3-Clause", "CC0-1.0"}
OPEN_IMAGES_LICENSE = "CC-BY-2.0"
PROHIBITED_SOURCES = {"FFHQ", "CelebA", "ImageNet", "RMBG-1.4", "RMBG-2.0", "RMBG-3.0",
                      "AnimeGANv2", "AnimeGANv3", "WuZongWei6/Pixelization", "nerijs/pixel-art-xl",
                      "Eastward", "Blasphemous", "Danbooru", "InsightFace", "InstantID",
                      "game asset", "game screenshot", "game capture"}
DEFAULT_PROMPT = "faithful clean pixel art of the same subject, readable clusters, limited colors"
PALETTES = {"medieval": "Pixel16-Medieval-32", "darkfantasy": "Pixel16-DarkFantasy-32"}
THEME_PROMPTS = {
    "none": "",
    "medieval": "warm medieval fantasy, original chibi subject",
    "darkfantasy": "dark fantasy, original tall subject, gothic blood accents",
}
PRESET_TARGET = {"avatar": ("32x32", 16), "icon": ("16x16", 12), "scene": ("256x144", 32)}
VALID_SOURCE_KINDS = {"photo", "pixel_art"}
PIXEL_ART_MAX_SCALE = 1.5


class IdentityRejected(ValueError):
    """A valid model run failed a per-image identity or segmentation check."""


def _nonempty_str(value: object) -> bool:
    return isinstance(value, str) and bool(value.strip())


def pixel_hash(image: Image.Image) -> str:
    image = image.convert("RGBA")
    digest = hashlib.sha256()
    digest.update(image.width.to_bytes(4, "big"))
    digest.update(image.height.to_bytes(4, "big"))
    digest.update(image.tobytes())
    return digest.hexdigest()


def _verify_source(record: dict) -> None:
    check_source(record)
    required = ("source_id", "source_url", "license_url", "attribution")
    missing = [field for field in required if not _nonempty_str(record.get(field))]
    if missing:
        raise ValueError(f"source provenance missing required field(s): {', '.join(missing)}")
    source_id = str(record["source_id"])
    haystack = " ".join(str(record[field]) for field in ("source_id", "source_url", "attribution")) + " " + str(record.get("prompt", ""))
    if any(banned.casefold() in haystack.casefold() for banned in PROHIBITED_SOURCES) or record.get("registration_photo") is True:
        raise ValueError(f"prohibited source in M6 manifest: {source_id}")
    license_id = record.get("license")
    if license_id in ALLOWED_CODE_LICENSES:
        return
    if license_id == OPEN_IMAGES_LICENSE and source_id == "open-images-v7":
        if not _nonempty_str(record.get("image_id")):
            raise ValueError("Open Images CC-BY-2.0 requires per-image image_id")
        if record.get("annotation_license") not in {None, ""}:
            raise ValueError("Open Images annotations are excluded from the image-pair input")
        return
    raise ValueError(f"source license is outside the M6 firewall: {license_id!r}")


def _load_rgba(path: Path) -> Image.Image:
    with Image.open(path) as image:
        return image.convert("RGBA")


def _resolve_asset(root: Path, relative: str) -> Path:
    path = (root / relative).resolve()
    if root not in path.parents or not path.is_file():
        raise ValueError("manifest image paths must be files within the manifest directory")
    return path


def validate_source_row(
    row: dict,
    root: Path,
    expected_adapter_kind: str,
    *,
    row_number: int = 1,
) -> tuple[Path, Path, str, str]:
    """Validate provenance, preset, source kind, and control metadata for one manifest row."""
    _verify_source(row)
    preset = row.get("preset")
    if preset not in PRESET_TARGET:
        raise ValueError(f"invalid preset on row {row_number}")
    source_kind = row.get("source_kind")
    if source_kind not in VALID_SOURCE_KINDS:
        raise ValueError(f"row {row_number} requires source_kind in {sorted(VALID_SOURCE_KINDS)}")
    if row.get("theme_id", "none") not in THEME_PROMPTS:
        raise ValueError(f"row {row_number} has an invalid theme_id")
    image_rel = row.get("image")
    control_rel = row.get("control_image")
    if not _nonempty_str(image_rel) or not _nonempty_str(control_rel):
        raise ValueError("each source requires image and control_image paths")
    image_path = _resolve_asset(root, str(image_rel))
    control_path = _resolve_asset(root, str(control_rel))
    control_kind = row.get("control_kind")
    if control_kind not in {"canny", "depth"} or control_kind != expected_adapter_kind:
        raise ValueError("source control_kind must match the licensed T2I-Adapter")
    if control_kind == "depth" and not _nonempty_str(row.get("control_method")):
        raise ValueError("depth controls require recorded derivation provenance")
    return image_path, control_path, str(preset), str(source_kind)


def validate_source_geometry(
    source_size: tuple[int, int],
    control_size: tuple[int, int],
    preset: str,
    source_kind: str,
) -> None:
    """Enforce matching control geometry and the 1.5x downscale ceiling on pixel-art inputs."""
    if control_size != source_size:
        raise ValueError(f"control_image size {control_size} does not match source size {source_size}")
    if source_kind == "pixel_art":
        target_w, target_h = map(int, PRESET_TARGET[preset][0].split("x"))
        if source_size[0] > target_w * PIXEL_ART_MAX_SCALE or source_size[1] > target_h * PIXEL_ART_MAX_SCALE:
            raise ValueError(
                f"pixel_art source {source_size} exceeds {PIXEL_ART_MAX_SCALE}x downscale "
                f"ceiling for {preset} ({target_w}x{target_h})"
            )


def validate_manifest_coverage(
    rows: list[dict],
    seed: int,
    *,
    fallback_groups: list[str] | None = None,
) -> dict[str, int]:
    """Verify all presets and disjoint train/validation identity splits are represented."""
    present = {row.get("preset") for row in rows}
    missing = set(PRESET_TARGET) - present
    if missing:
        raise ValueError(f"manifest is missing preset(s): {', '.join(sorted(missing))}")
    split_counts: dict[str, int] = {"train": 0, "validation": 0, "test": 0}
    split_presets: dict[str, set[str]] = defaultdict(set)
    source_groups: dict[str, str] = {}
    for index, row in enumerate(rows):
        fallback = fallback_groups[index] if fallback_groups is not None else f"row-{index}"
        raw_group = str(row.get("identity_group") or fallback)
        if fallback_groups is not None:
            group = source_groups.setdefault(fallback, raw_group)
            if group != raw_group:
                raise ValueError(f"duplicate source mapped to multiple identity groups: {group!r} vs {raw_group!r}")
        else:
            group = raw_group
        split = _split_for(group, seed)
        split_counts[split] += 1
        split_presets[split].add(str(row["preset"]))
    for required_split in ("train", "validation"):
        if split_counts[required_split] == 0:
            raise ValueError(f"manifest has no {required_split!r} identity groups")
    val_missing = set(PRESET_TARGET) - split_presets["validation"]
    if val_missing:
        raise ValueError(f"validation split is missing preset(s): {', '.join(sorted(val_missing))}")
    return split_counts


def _render_v1(frame: Image.Image, preset: str, theme_id: str = "none", *, outline_avatar=False) -> tuple[Image.Image, float]:
    if theme_id not in THEME_PROMPTS:
        raise ValueError("invalid theme")
    grid, colors = PRESET_TARGET[preset]
    rgba = np.asarray(frame.convert("RGBA"), dtype=np.uint8)
    result, score = framing.render(
        rgba,
        remove_bg=False,
        face_crop=False,
        preset=preset,
        grid_size=grid,
        palette_id="Pixel16-32" if theme_id == "none" else PALETTES[theme_id],
        theme_id=theme_id,
        max_colors=colors,
        dither_strength=0.0,
        outline_mode="sel-out" if preset == "icon" or (preset == "avatar" and outline_avatar) else "none",
        scale_factor=2,
    )
    raw = base64.b64decode(result["native_1x_png"])
    return Image.open(io.BytesIO(raw)).convert("RGBA"), score


def _native_input(frame: Image.Image, preset: str, alpha: np.ndarray) -> tuple[Image.Image, Image.Image]:
    grid, _ = PRESET_TARGET[preset]
    rgba = np.asarray(frame.convert("RGBA"), dtype=np.uint8)
    prepared, mask = framing.prepare(rgba, preset, grid, False, False)
    height, width = map(int, grid.split("x")[::-1])
    reference, reduced, visible = collapse(prepared, height, width, mask)
    if alpha.shape != visible.shape:
        raise ValueError("v1 source alpha does not match native grid")
    input_rgb = np.rint(np.clip(reduced, 0, 1) * 255).astype(np.uint8)
    ref_rgb = np.rint(np.clip(reference, 0, 1) * 255).astype(np.uint8)
    input_rgb[~visible] = 0
    ref_rgb[~visible] = 0
    return (
        Image.fromarray(np.dstack((input_rgb, alpha))),
        Image.fromarray(np.dstack((ref_rgb, alpha))),
    )


def _native_identity_ssim(left: Image.Image, right: Image.Image) -> float:
    a, b = np.asarray(left.convert("RGBA")), np.asarray(right.convert("RGBA"))
    visible = (a[..., 3] == 255) & (b[..., 3] == 255)
    if a.shape != b.shape or visible.sum() < 49:
        return -1.0
    return ssim(a[..., :3] / 255, b[..., :3] / 255, visible)


class DINOv2IdentityFloor:
    """Identity cosine gate over a local Transformers DINOv2-S/14 bundle."""

    def __init__(self, bundle: str | Path, manifest: str | Path, device: str = "cpu") -> None:
        bundle = Path(bundle)
        verify_dinov2_bundle(bundle, manifest)
        try:
            from transformers import Dinov2Model
        except ImportError as exc:
            raise RuntimeError("DINOv2 filtering requires the optional transformers package") from exc
        self.model = Dinov2Model.from_pretrained(
            str(bundle), local_files_only=True, use_safetensors=True
        ).to(device).eval()
        self.device = device
        self.model.to(device)

    @torch.inference_mode()
    def embedding(self, image: Image.Image) -> torch.Tensor:
        rgb = image.convert("RGB").resize((224, 224), Image.Resampling.BICUBIC)
        value = torch.from_numpy(np.asarray(rgb, dtype=np.float32).copy() / 255).permute(2, 0, 1)
        value = value.unsqueeze(0).to(self.device)
        value = (value - value.new_tensor([0.485, 0.456, 0.406])[None, :, None, None]) / value.new_tensor(
            [0.229, 0.224, 0.225]
        )[None, :, None, None]
        feature = self.model(pixel_values=value).last_hidden_state[:, 0]
        return torch.nn.functional.normalize(feature.float(), dim=-1)

    def similarity(self, left: Image.Image, right: Image.Image) -> float:
        return float((self.embedding(left) * self.embedding(right)).sum(dim=-1).item())


def verify_dinov2_bundle(bundle: str | Path, manifest_path: str | Path) -> dict:
    manifest = json.loads(Path(manifest_path).read_text())
    bundle = Path(bundle).resolve()
    files = manifest.get("files")
    if (manifest.get("model") != "DINOv2-S/14" or manifest.get("license") != "Apache-2.0"
            or manifest.get("training_data") != "LVD-142M"):
        raise ValueError("DINOv2 bundle must be Apache-2.0 and LVD-142M based")
    if not bundle.is_dir() or not isinstance(files, list) or not files:
        raise ValueError("DINOv2 manifest must enumerate the local model files")
    for item in files:
        file_path = (bundle / item["path"]).resolve()
        if bundle not in file_path.parents or not file_path.is_file():
            raise ValueError("DINOv2 file manifest path is invalid")
        if hashlib.sha256(file_path.read_bytes()).hexdigest() != item.get("sha256"):
            raise ValueError(f"DINOv2 digest mismatch: {item['path']}")
    listed = {str(item["path"]) for item in files}
    actual = {path.relative_to(bundle).as_posix() for path in bundle.rglob("*") if path.is_file()}
    if actual != listed:
        raise ValueError("DINOv2 manifest must cover every local model file")
    return manifest


def _split_for(identity_group: str, seed: int) -> str:
    digest = hashlib.sha256(f"{seed}:{identity_group}".encode()).digest()
    value = int.from_bytes(digest[:8], "big") / 2**64
    return "train" if value < 0.8 else "validation" if value < 0.9 else "test"


def generate_pairs(
    manifest_path: str | Path,
    output_tar: str | Path,
    *,
    teacher,
    identity_scorer,
    identity_floor: float | dict[str, float] = 0.72,
    ssim_floors: dict[str, float] | None = None,
    seed: int = 2026,
    min_pairs: int = 5000,
    max_pairs: int | None = None,
    max_attempts: int | None = None,
    max_seconds: float | None = None,
    require_splits: bool = False,
    theme: str | None = None,
    target_mode: str = "projected_theme",
    source_blacklist: list[int] | tuple[int, ...] = (),
    debug_dir: str | Path | None = None,
) -> dict:
    """Generate pairs from a JSONL manifest and atomically pack one uncompressed tar."""
    if target_mode not in ("projected_theme", "v1"):
        raise ValueError("invalid target_mode")
    blocked = blocked_seeds(source_blacklist)
    if min_pairs < 1:
        raise ValueError("min_pairs must be at least 1")
    if max_pairs is not None and (max_pairs < 1 or max_pairs < min_pairs):
        raise ValueError("max_pairs must be at least 1 and >= min_pairs")
    if max_attempts is not None and max_attempts < 1:
        raise ValueError("max_attempts must be at least 1")
    if max_seconds is not None and max_seconds <= 0:
        raise ValueError("max_seconds must be positive")
    floors = SSIM_FLOORS if ssim_floors is None else ssim_floors
    manifest_path = Path(manifest_path)
    root = manifest_path.resolve().parent
    output_tar = Path(output_tar)
    output_tar.parent.mkdir(parents=True, exist_ok=True)
    rows = [json.loads(line) for line in manifest_path.read_text().splitlines() if line.strip()]
    if theme is not None:
        if theme not in PALETTES or getattr(teacher, "theme", None) != theme:
            raise ValueError("theme requires matching LoRA teacher")
        rows = [
            dict(row, theme_id=theme) for row in rows
            if row["preset"] == "avatar" and row["source_kind"] == "photo"
            and row.get("theme_id", "none") in ("none", theme)
        ]
    if not rows:
        raise ValueError("input manifest has no sources")
    seen: set[tuple[str, str, str]] = set()
    split_groups: dict[str, str] = {}
    source_groups: dict[str, str] = {}
    accepted_records: list[dict] = []
    accepted = 0
    attempts = 0
    stop_reason: str | None = None
    started = time.monotonic()
    rejected: dict[str, int] = defaultdict(int)

    def reject(reason: str) -> None:
        rejected[reason] += 1
        candidate_debug.finish(debug_dir, theme_id, attempts, reason)

    with tempfile.TemporaryDirectory(prefix="pixel16-pairs-") as temporary:
        work = Path(temporary)
        records_path = work / "pairs.jsonl"
        with records_path.open("w", encoding="utf-8") as metadata:
            for row_number, row in enumerate(rows):
                if max_pairs is not None and accepted >= max_pairs:
                    stop_reason = "max_pairs"
                    break
                if max_attempts is not None and attempts >= max_attempts:
                    stop_reason = "max_attempts"
                    break
                if max_seconds is not None and (time.monotonic() - started) >= max_seconds:
                    stop_reason = "max_seconds"
                    break
                theme_id = row.get("theme_id", "none")
                stride = getattr(teacher, "seeds_per_attempt", 3) if theme_id != "none" else 1
                planned_seed = seed + stride * row_number
                if blacklisted(row, blocked, seed=planned_seed):
                    rejected["source_blacklist"] += 1
                    continue
                image_path, control_path, preset, source_kind = validate_source_row(
                    row, root, teacher.adapter_kind, row_number=row_number + 1
                )
                source = _load_rgba(image_path)
                source_hash = pixel_hash(source)
                if blacklisted(row, blocked, digest=source_hash):
                    rejected["source_blacklist"] += 1
                    continue
                attempts += 1
                if attempts == 1 or attempts % 5 == 0:
                    by_p = {p: sum(1 for r in accepted_records if r["preset"] == p) for p in PRESET_TARGET}
                    print(
                        f"[pairs] attempt={attempts} accepted={accepted} by_preset={by_p} rejected={dict(rejected)}",
                        flush=True,
                    )
                control = Image.open(control_path).convert("RGB")
                validate_source_geometry(source.size, control.size, preset, source_kind)
                audit_report = None
                debug = {}
                if debug_dir is not None:
                    candidate_debug.directory(debug_dir, theme_id, attempts, fresh=True)
                    debug = {"debug_dir": debug_dir, "attempt": attempts}

                if theme_id != "none":
                    if getattr(teacher, "theme", None) != theme_id:
                        raise ValueError("themed rows require matching LoRA and IP-Adapter")
                    stage = row.get("stage", "portrait")
                    if stage not in ("portrait", "body"):
                        raise ValueError("invalid identity stage")
                    try:
                        teacher_result, audit_report = teacher.generate_audited(
                            source, stage, planned_seed,
                            started + max_seconds if max_seconds else None, **debug,
                        )
                    except TimeoutError:
                        candidate_debug.finish(debug_dir, theme_id, attempts, "max_seconds")
                        stop_reason = "max_seconds"
                        break
                    except IdentityRejected:
                        reject("identity_audit")
                        continue
                    if max_seconds and time.monotonic() - started >= max_seconds:
                        candidate_debug.finish(debug_dir, theme_id, attempts, "max_seconds")
                        stop_reason = "max_seconds"
                        break
                else:
                    teacher_result = teacher.generate(
                        source,
                        control,
                        prompt=" ".join(filter(None, (row.get("prompt", DEFAULT_PROMPT), THEME_PROMPTS[theme_id]))),
                        seed=seed + row_number,
                    ).convert("RGBA")
                    if debug_dir is not None:
                        candidate_debug.save(debug_dir, theme_id, attempts, "teacher", source,
                                             teacher_result, {"seed": seed + row_number})
                    if teacher_result.size != source.size:
                        reject("teacher_geometry_mismatch")
                        continue
                    if preset == "icon":
                        teacher_result.putalpha(source.getchannel("A"))
                    preset_floor = (
                        float(identity_floor[preset])
                        if isinstance(identity_floor, dict)
                        else float(identity_floor)
                    )
                    if identity_scorer.similarity(source, teacher_result) < preset_floor:
                        reject("dinov2_identity")
                        continue
                source_native, _ = _render_v1(source, preset, theme_id)
                clean_native, structural = _render_v1(
                    teacher_result, preset, theme_id,
                    outline_avatar=target_mode == "projected_theme" and theme_id != "none",
                )
                input_native, reference_native = _native_input(
                    source, preset, np.asarray(source_native)[..., 3]
                )
                clean_arr = np.asarray(clean_native.convert("RGBA"))
                vis = clean_arr[..., 3] == 255
                if not vis.any():
                    reject("degenerate_output")
                    continue
                opaque_rgb = clean_arr[vis, :3]
                luma = (opaque_rgb @ np.array([0.2126, 0.7152, 0.0722])) / 255.0
                if len(np.unique(opaque_rgb, axis=0)) < 2 or not np.isfinite(luma).all() or float(luma.std()) < 0.02:
                    reject("degenerate_output")
                    continue
                if structural < floors[preset] or _native_identity_ssim(source_native, clean_native) < floors[preset]:
                    reject("ssim_floor")
                    continue
                hashes = (source_hash, pixel_hash(teacher_result), pixel_hash(clean_native))
                if hashes in seen:
                    reject("exact_pixel_duplicate")
                    continue
                seen.add(hashes)
                identity_group = str(row.get("identity_group") or hashes[0])
                identity_group = source_groups.setdefault(hashes[0], identity_group)
                split = split_groups.setdefault(identity_group, _split_for(identity_group, seed))
                pair_id = hashlib.sha256("|".join(hashes).encode()).hexdigest()[:24]
                files = {}
                for label, image in (
                    ("source", source),
                    ("teacher", teacher_result),
                    ("input", input_native),
                    ("reference", reference_native),
                    ("clean", clean_native),
                ):
                    relative = f"pairs/{pair_id}-{label}.png"
                    image_path = work / relative
                    image_path.parent.mkdir(parents=True, exist_ok=True)
                    image.save(image_path, format="PNG")
                    files[label] = relative
                record = {
                    "id": pair_id,
                    "preset": preset,
                    "theme_id": theme_id,
                    "split": split,
                    "identity_group": identity_group,
                    "source_id": row["source_id"],
                    "source_url": row["source_url"],
                    "license_url": row["license_url"],
                    "attribution": row["attribution"],
                    "image_id": row.get("image_id"),
                    "source_kind": source_kind,
                    "control_kind": row["control_kind"],
                    "control_method": row.get("control_method"),
                    "control_sha256": pixel_hash(control),
                    "license": row["license"],
                    "teacher": getattr(teacher, "provenance", {"model": "injected-test-teacher"}),
                    "seed": seed + row_number if audit_report is None else audit_report["chosen"],
                    "identity_audit": audit_report,
                    "pixel_sha256": dict(zip(("source", "teacher", "clean"), hashes)),
                    "v1_ssim": structural,
                    "files": files,
                }
                metadata.write(json.dumps(record, sort_keys=True) + "\n")
                accepted_records.append(record)
                candidate_debug.finish(debug_dir, theme_id, attempts, None, record["seed"])
                accepted += 1
                if max_pairs is not None and accepted >= max_pairs:
                    stop_reason = "max_pairs"
                    break
        by_p = {p: sum(1 for r in accepted_records if r["preset"] == p) for p in PRESET_TARGET}
        print(
            f"[pairs] finished attempts={attempts} accepted={accepted} by_preset={by_p} rejected={dict(rejected)}",
            flush=True,
        )
        if accepted < min_pairs:
            raise ValueError(f"accepted {accepted} pairs; minimum is {min_pairs}; rejected={dict(rejected)}")
        if require_splits:
            split_presets: dict[str, set[str]] = defaultdict(set)
            for item in accepted_records:
                split_presets[item["split"]].add(item["preset"])
            for required_split in ("train", "validation"):
                if not split_presets[required_split]:
                    raise ValueError(f"accepted pairs have no {required_split!r} identity groups")
            val_missing = set(PRESET_TARGET) - split_presets["validation"]
            if val_missing:
                raise ValueError(
                    f"accepted validation split is missing preset(s): {', '.join(sorted(val_missing))}"
                )
        grouped: dict[str, set[str]] = defaultdict(set)
        for group, split in split_groups.items():
            grouped[split].add(group)
        sets = list(grouped.values())
        for index, left in enumerate(sets):
            if any(left & right for right in sets[index + 1 :]):
                raise AssertionError("identity-group split leakage")
        temporary_tar = output_tar.with_suffix(output_tar.suffix + ".tmp")
        with tarfile.open(temporary_tar, "w") as archive:
            archive.add(records_path, arcname="pairs.jsonl")
            for path in sorted((work / "pairs").glob("*.png")):
                archive.add(path, arcname=path.relative_to(work).as_posix())
        temporary_tar.replace(output_tar)
    accepted_by_preset: dict[str, int] = {preset: 0 for preset in PRESET_TARGET}
    accepted_by_split: dict[str, int] = {"train": 0, "validation": 0, "test": 0}
    for item in accepted_records:
        accepted_by_preset[item["preset"]] = accepted_by_preset.get(item["preset"], 0) + 1
        accepted_by_split[item["split"]] = accepted_by_split.get(item["split"], 0) + 1
    return {
        "accepted": accepted,
        "accepted_by_preset": accepted_by_preset,
        "accepted_by_split": accepted_by_split,
        "attempts": attempts,
        "rejected": dict(rejected),
        "stop_reason": stop_reason,
        "elapsed_seconds": round(time.monotonic() - started, 3),
        "output": str(output_tar),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", required=True, help="licensed input JSONL")
    parser.add_argument("--teacher-config", required=True, help="local model config JSON")
    parser.add_argument("--dinov2-bundle", required=True, help="local TorchScript bundle")
    parser.add_argument("--dinov2-manifest", required=True, help="DINOv2 license/digest JSON")
    parser.add_argument("--output", required=True, help="one output .tar")
    parser.add_argument("--debug-dir", type=Path, help="NOT_FOR_TRAINING candidate evidence")
    parser.add_argument("--identity-floor", type=float, default=0.72)
    parser.add_argument("--min-pairs", type=int, default=5000)
    parser.add_argument("--max-pairs", type=int)
    parser.add_argument("--max-attempts", type=int)
    parser.add_argument("--max-seconds", type=float)
    parser.add_argument("--require-splits", action="store_true")
    args = parser.parse_args()
    config = json.loads(Path(args.teacher_config).read_text())
    teacher = load_teacher(config)
    scorer = DINOv2IdentityFloor(args.dinov2_bundle, args.dinov2_manifest, device=config.get("device", "cuda"))
    print(json.dumps(generate_pairs(
        args.manifest,
        args.output,
        teacher=teacher,
        identity_scorer=scorer,
        debug_dir=args.debug_dir,
        identity_floor=args.identity_floor,
        min_pairs=args.min_pairs,
        max_pairs=args.max_pairs,
        max_attempts=args.max_attempts,
        max_seconds=args.max_seconds,
        require_splits=args.require_splits,
    ), sort_keys=True))


if __name__ == "__main__":
    main()
