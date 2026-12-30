"""Remote Colab worker for C1 bulk pair generation (250 pairs/theme = 500 total).

Uses the B53-proven SDEdit teacher path with TASK-25 projected_theme targets,
A23 source blacklist, a Stage-1 20-pair auto-gate, and zero edits to ml/ or engine/.
"""

from __future__ import annotations

import gc
import io
import json
import os
import shutil
import sys
import tarfile
import tempfile
import threading
import time
import traceback
from contextlib import contextmanager
from pathlib import Path

import numpy as np
import torch
from PIL import Image

os.environ["C1_LORA_STEPS"] = "600"
os.environ.setdefault("USE_TF", "0")
os.environ.setdefault("USE_FLAX", "0")

if Path("/content/pixel16/work/c1/c1_config.json").is_file():
    sys.path.insert(0, "/content/pixel16")
    os.environ.setdefault("C1_INPUT_ROOT", "/content/m6")

from engine.color import brand, oklab
from ml.c1_artifacts import restore
from ml.c2_pairs import validate_row
from ml.forge import device_config
from ml.gen_pairs import (
    PALETTES,
    DINOv2IdentityFloor,
    IdentityRejected,
    _load_rgba,
    _resolve_asset,
    generate_pairs,
    pixel_hash,
)
from ml.pair_canary import InfraError
from ml.preflight import job_inputs
from ml.prepare_smoke_sources import canny_edges
from ml.remote_weights import ensure_job_weights, read_teacher
from ml.source_hygiene import blacklisted
from ml.teachers import load_teacher, sha256_file, verify_artifact_manifest
from ml.themes.exemplars import training_rows
from ml.themes.identity import border_delta
from ml.themes.train_lora import recipe
from ml.train_student import _palette_accuracy, _palette_tensor, _project_and_ssim

TEACHER_PATH = "sdedit"
SDEDIT_STRENGTH = float(os.environ.get("SDEDIT_STRENGTH", "0.40"))
ADAPTER_CONDITIONING_SCALE = float(os.environ.get("ADAPTER_CONDITIONING_SCALE", "0.80"))
LORA_ADAPTER_WEIGHTS = float(os.environ.get("LORA_ADAPTER_WEIGHTS", "0.45"))
IDENTITY_FLOOR = float(os.environ.get("SDEDIT_IDENTITY_FLOOR", "0.72"))
STAGE1_PAIRS_PER_THEME = int(os.environ.get("STAGE1_PAIRS_PER_THEME", "10"))
BULK_MAX_PAIRS = int(os.environ.get("BULK_MAX_PAIRS", "250"))
BULK_MAX_ATTEMPTS = int(os.environ.get("BULK_MAX_ATTEMPTS", "600"))
BULK_MAX_SECONDS_PER_THEME = float(os.environ.get("BULK_MAX_SECONDS_PER_THEME", "3600.0"))
SEEDS_PER_ATTEMPT = 1

THEME_SDEDIT_PROMPTS = {
    "medieval": (
        "hrthpx, warm earthy ochre, terracotta, olive green, brass trim, dark plum outlines, "
        "clean 16-bit cel-shaded 2D pixel art medieval fantasy portrait, simplified flat shading, "
        "readable pixel clusters, preserve face identity and pose"
    ),
    "darkfantasy": (
        "osspx, deep crimson, obsidian, bone, tarnished silver, old gold accents, gothic dark fantasy, "
        "clean 16-bit cel-shaded 2D pixel art portrait, simplified flat shading, "
        "readable pixel clusters, preserve face identity and pose"
    ),
}

KNOWN_ARTIFACTS = (
    "medieval_stage1.tar",
    "darkfantasy_stage1.tar",
    "medieval.tar",
    "darkfantasy.tar",
)


def _release() -> None:
    gc.collect()
    if torch.cuda.is_available():
        torch.cuda.empty_cache()


def _save(output: Path, report: dict) -> None:
    report["artifacts"] = [name for name in KNOWN_ARTIFACTS if (output / name).is_file()]
    tmp = output / "report.json.tmp"
    tmp.write_text(json.dumps(report, indent=2))
    tmp.replace(output / "report.json")


@contextmanager
def _stage(output: Path, report: dict, name: str):
    start = time.monotonic()
    entry: dict = {"name": name, "status": "running"}
    report["stages"].append(entry)
    report["status"] = "running"
    _save(output, report)
    print(f"[c1] starting {name}", flush=True)
    try:
        yield
    except BaseException as exc:
        report["status"] = entry["status"] = "failed"
        if isinstance(exc, InfraError):
            report["status"] = entry["status"] = "INFRA_ERROR"
            entry["traceback"] = traceback.format_exc()
        entry["error"] = f"{type(exc).__name__}: {exc}"
        raise
    else:
        entry["status"] = "complete"
    finally:
        entry["seconds"] = round(time.monotonic() - start, 2)
        _save(output, report)
        print(f"[c1] {json.dumps(entry)}", flush=True)


def _hsv_s_mean(image: Image.Image) -> float:
    arr = np.asarray(image.convert("RGBA"))
    alpha = arr[..., 3] > 0
    if not alpha.any():
        return 0.0
    rgb = arr[alpha, :3].astype(np.float64) / 255.0
    mx = np.max(rgb, axis=-1)
    mn = np.min(rgb, axis=-1)
    sat = np.where(mx > 1e-8, (mx - mn) / np.where(mx > 1e-8, mx, 1.0), 0.0)
    return float(sat.mean())


def _border_dl(image: Image.Image) -> float:
    rgb = np.asarray(image.convert("RGB"), dtype=np.float64) / 255.0
    return float(border_delta(oklab(rgb)[..., 0]))


def _dist(values: list[float]) -> dict[str, float | None]:
    if not values:
        return {"n": 0, "min": None, "p25": None, "median": None, "mean": None, "p75": None, "max": None}
    arr = np.asarray(values, dtype=np.float64)
    return {
        "n": len(values),
        "min": round(float(arr.min()), 6),
        "p25": round(float(np.percentile(arr, 25)), 6),
        "median": round(float(np.median(arr)), 6),
        "mean": round(float(arr.mean()), 6),
        "p75": round(float(np.percentile(arr, 75)), 6),
        "max": round(float(arr.max()), 6),
    }


def _index_controls(manifest_path: Path) -> dict[str, Path]:
    """Map source pixel_hash -> precomputed Canny control_image path for all avatar photos."""
    root = manifest_path.resolve().parent
    index: dict[str, Path] = {}
    for line in manifest_path.read_text().splitlines():
        if not line.strip():
            continue
        row = json.loads(line)
        if row.get("preset") != "avatar" or row.get("source_kind") != "photo":
            continue
        img_path = _resolve_asset(root, str(row["image"]))
        ctrl_path = _resolve_asset(root, str(row["control_image"]))
        index[pixel_hash(_load_rgba(img_path))] = ctrl_path
    return index


def _verify_and_attach_lora(
    teacher,
    theme: str,
    lora: Path,
    lora_weight: float,
    *,
    device: str = "cuda",
) -> dict:
    cfg = recipe(theme)
    evidence = verify_artifact_manifest(lora, cfg["model_license"])
    if (
        teacher.adapter_kind != "canny"
        or lora.name != f"{theme}.safetensors"
        or evidence["theme_id"] != theme
        or evidence["step"] != 600
    ):
        raise InfraError(f"INFRA_ERROR wrong theme LoRA adapter for {theme}: {lora}")
    bank = lora.parent / evidence["theme_exemplar_manifest"]
    if sha256_file(bank) != evidence["bank_sha256"] or any(
        r["theme_id"] != theme for r in training_rows(bank)
    ):
        raise InfraError(f"INFRA_ERROR wrong exemplar lineage for {theme}: {bank}")

    pipe = teacher.pipeline
    try:
        pipe.load_lora_weights(
            str(lora.parent),
            weight_name=lora.name,
            adapter_name="theme",
            local_files_only=True,
        )
        pipe.set_adapters("theme", adapter_weights=lora_weight)
        pipe.to(device)
        pipe.unet.to(dtype=torch.float16)
        pipe.vae.to(dtype=torch.float32)
    except Exception as exc:
        raise InfraError(
            f"INFRA_ERROR attach LoRA failed ({theme}): {type(exc).__name__}: {exc}"
        ) from exc

    active = pipe.get_active_adapters()
    if teacher.strength != SDEDIT_STRENGTH:
        raise InfraError(
            f"INFRA_ERROR teacher.strength mismatch: {teacher.strength} != {SDEDIT_STRENGTH}"
        )
    if teacher.adapter_conditioning_scale != ADAPTER_CONDITIONING_SCALE:
        raise InfraError(
            f"INFRA_ERROR adapter_conditioning_scale mismatch: "
            f"{teacher.adapter_conditioning_scale} != {ADAPTER_CONDITIONING_SCALE}"
        )
    if pipe.unet.dtype != torch.float16:
        raise InfraError(f"INFRA_ERROR unet dtype expected float16, got {pipe.unet.dtype}")
    if pipe.vae.dtype != torch.float32:
        raise InfraError(f"INFRA_ERROR vae dtype expected float32, got {pipe.vae.dtype}")
    if active != ["theme"]:
        raise InfraError(f"INFRA_ERROR active adapters expected ['theme'], got {active}")

    print(
        f"[c1-bulk] attached theme={theme} lora={evidence['sha256'][:12]}... "
        f"weight={lora_weight} strength={teacher.strength} "
        f"adapter_scale={teacher.adapter_conditioning_scale} "
        f"unet={pipe.unet.dtype} vae={pipe.vae.dtype} active={active}",
        flush=True,
    )
    return evidence


class SDEditThemedTeacher:
    """Adapter exposing the SDEdit teacher path to ml.gen_pairs.generate_pairs."""

    adapter_kind = "canny"
    seeds_per_attempt = SEEDS_PER_ATTEMPT

    def __init__(
        self,
        teacher,
        theme: str,
        lora_evidence: dict,
        identity,
        controls: dict[str, Path],
        counters: dict,
        *,
        prompt: str,
        strength: float = SDEDIT_STRENGTH,
        adapter_conditioning_scale: float = ADAPTER_CONDITIONING_SCALE,
        lora_adapter_weights: float = LORA_ADAPTER_WEIGHTS,
        identity_floor: float = IDENTITY_FLOOR,
        cache_dir: Path | None = None,
    ) -> None:
        self._teacher = teacher
        self.theme = theme
        self._identity = identity
        self._controls = controls
        self._counters = counters
        self._prompt = prompt
        self._strength = float(strength)
        self._adapter_conditioning_scale = float(adapter_conditioning_scale)
        self._lora_adapter_weights = float(lora_adapter_weights)
        self._identity_floor = float(identity_floor)
        self._cache_dir = (Path(cache_dir) / theme) if cache_dir is not None else None
        if self._cache_dir is not None:
            self._cache_dir.mkdir(parents=True, exist_ok=True)
        self.provenance = {
            **getattr(teacher, "provenance", {}),
            "teacher_path": TEACHER_PATH,
            "lora": lora_evidence,
            "lora_adapter_weights": self._lora_adapter_weights,
            "prompt": self._prompt,
        }
        self.attempt_log: list[dict] = []

    def _control_for(self, source: Image.Image) -> tuple[Image.Image, str]:
        ctrl_path = self._controls.get(pixel_hash(source))
        if ctrl_path is not None and ctrl_path.is_file():
            with Image.open(ctrl_path) as im:
                return im.convert("RGB"), "precomputed"
        return canny_edges(source).convert("RGB"), "recomputed"

    def _cache_paths(self, source: Image.Image, seed: int) -> tuple[Path, Path, Path] | None:
        if self._cache_dir is None:
            return None
        key = f"{pixel_hash(source)}_{seed}"
        return (
            self._cache_dir / f"{key}.png",
            self._cache_dir / f"{key}.json",
            self._cache_dir / f"{key}.reject.json",
        )

    def _log_progress(self, msg: str, attempt_idx: int) -> None:
        if attempt_idx <= 20 or attempt_idx % 5 == 0 or "status=ok" in msg:
            print(msg, flush=True)

    def generate_audited(self, source: Image.Image, stage: str, seed: int, deadline, **debug):
        del stage, debug
        if deadline is not None and time.monotonic() >= deadline:
            raise TimeoutError("pair time cap reached")
        attempt_idx = len(self.attempt_log) + 1
        self._counters[self.theme]["att"] = attempt_idx

        cache_paths = self._cache_paths(source, seed)
        if cache_paths is not None:
            png_p, meta_p, rej_p = cache_paths
            if png_p.is_file() and meta_p.is_file():
                cached = json.loads(meta_p.read_text())
                with Image.open(png_p) as im:
                    teacher_result = im.convert("RGBA")
                rec = {**cached["record"], "attempt": attempt_idx, "cached_stage1": True}
                self.attempt_log.append(rec)
                self._counters[self.theme]["acc"] += 1
                self._log_progress(
                    f"[c1-bulk] theme={self.theme} att={attempt_idx} seed={seed} "
                    f"status=ok cached=1 cos={rec.get('cosine', 0):.4f} S={rec.get('teacher_hsv_s_mean', 0):.3f}",
                    attempt_idx,
                )
                return teacher_result, cached["audit_report"]
            if rej_p.is_file():
                cached = json.loads(rej_p.read_text())
                rec = {**cached["record"], "attempt": attempt_idx, "cached_stage1": True}
                self.attempt_log.append(rec)
                self._log_progress(
                    f"[c1-bulk] theme={self.theme} att={attempt_idx} seed={seed} "
                    f"status=reject cached=1 err={rec.get('error')}",
                    attempt_idx,
                )
                raise IdentityRejected(cached["error_message"])

        t0 = time.monotonic()
        control, ctrl_src = self._control_for(source)
        try:
            teacher_result = self._teacher.generate(
                source,
                control,
                prompt=self._prompt,
                seed=seed,
            ).convert("RGBA")
        except Exception as exc:
            raise InfraError(
                f"INFRA_ERROR sdedit generate ({self.theme}, att={attempt_idx}, seed={seed}): "
                f"{type(exc).__name__}: {exc}"
            ) from exc

        if teacher_result.size != source.size:
            elapsed = round(time.monotonic() - t0, 2)
            err_msg = f"teacher_geometry_mismatch: {teacher_result.size} != {source.size}"
            record = {
                "attempt": attempt_idx,
                "seed": seed,
                "status": "identity_rejected",
                "error": "teacher_geometry_mismatch",
                "seconds": elapsed,
                "control_source": ctrl_src,
            }
            self.attempt_log.append(record)
            if cache_paths is not None:
                cache_paths[2].write_text(json.dumps({"error_message": err_msg, "record": record}))
            self._log_progress(
                f"[c1-bulk] theme={self.theme} att={attempt_idx} seed={seed} "
                f"status=reject err=teacher_geometry_mismatch s={elapsed:.2f}",
                attempt_idx,
            )
            raise IdentityRejected(err_msg)

        try:
            cos = float(self._identity.similarity(source, teacher_result))
        except Exception as exc:
            raise InfraError(
                f"INFRA_ERROR identity similarity ({self.theme}, att={attempt_idx}, seed={seed}): "
                f"{type(exc).__name__}: {exc}"
            ) from exc

        s_mean = _hsv_s_mean(teacher_result)
        b_dl = _border_dl(teacher_result)
        elapsed = round(time.monotonic() - t0, 2)

        if cos < self._identity_floor:
            err_msg = f"dinov2_identity cosine {cos:.4f} < {self._identity_floor:.2f}"
            record = {
                "attempt": attempt_idx,
                "seed": seed,
                "status": "identity_rejected",
                "error": "dinov2_identity",
                "seconds": elapsed,
                "cosine": round(cos, 6),
                "teacher_hsv_s_mean": round(s_mean, 6),
                "border_dL": round(b_dl, 6),
                "control_source": ctrl_src,
            }
            self.attempt_log.append(record)
            if cache_paths is not None:
                cache_paths[2].write_text(json.dumps({"error_message": err_msg, "record": record}))
            self._log_progress(
                f"[c1-bulk] theme={self.theme} att={attempt_idx} seed={seed} "
                f"status=reject err=dinov2_identity s={elapsed:.2f} cos={cos:.4f} "
                f"S={s_mean:.3f} border={b_dl:.4f}",
                attempt_idx,
            )
            raise IdentityRejected(err_msg)

        self._counters[self.theme]["acc"] += 1
        record = {
            "attempt": attempt_idx,
            "seed": seed,
            "status": "accepted_by_teacher",
            "seconds": elapsed,
            "cosine": round(cos, 6),
            "teacher_hsv_s_mean": round(s_mean, 6),
            "border_dL": round(b_dl, 6),
            "control_source": ctrl_src,
        }
        self.attempt_log.append(record)
        audit_report = {
            "teacher_path": TEACHER_PATH,
            "chosen": seed,
            "sdedit_strength": self._strength,
            "adapter_conditioning_scale": self._adapter_conditioning_scale,
            "lora_adapter_weights": self._lora_adapter_weights,
            "prompt": self._prompt,
            "control_source": ctrl_src,
            "attempts": [
                {
                    "seed": seed,
                    "cosine": round(cos, 6),
                    "teacher_hsv_s_mean": round(s_mean, 6),
                    "border_dL": round(b_dl, 6),
                    "pass": True,
                }
            ],
        }
        if cache_paths is not None:
            teacher_result.save(cache_paths[0], format="PNG")
            cache_paths[1].write_text(json.dumps({"record": record, "audit_report": audit_report}))
        self._log_progress(
            f"[c1-bulk] theme={self.theme} att={attempt_idx} seed={seed} "
            f"status=ok s={elapsed:.2f} cos={cos:.4f} S={s_mean:.3f} border={b_dl:.4f} ctrl={ctrl_src}",
            attempt_idx,
        )
        return teacher_result, audit_report


def summarize_tar(tar_path: Path, theme: str, *, blocked_seeds_cfg: list[int] | tuple[int, ...] = (2037, 2038)) -> dict:
    """Measure projected_theme palette, identity, border_dL, and C2 validity directly from a pair tar."""
    del blocked_seeds_cfg
    table = brand(PALETTES[theme])
    pal_t = _palette_tensor(torch.device("cpu"), theme)

    pal_accs: list[float] = []
    exact_mems: list[float] = []
    v1_spatial_accs: list[float] = []
    cosines: list[float] = []
    border_dls: list[float] = []
    clean_border_dls: list[float] = []
    v1_ssims: list[float] = []
    hsv_s_means: list[float] = []
    split_counts: dict[str, int] = {"train": 0, "validation": 0, "test": 0}
    blacklist_violations = 0
    c2_errors: list[str] = []
    binary_alpha_all_pass = True

    if not tar_path.is_file():
        return {
            "theme": theme,
            "accepted": 0,
            "tar_exists": False,
            "blacklist_violations": 0,
            "c2_validation_errors": 0,
            "c2_error_samples": [],
            "binary_alpha_all_pass": False,
            "split_counts": split_counts,
            "palette_acc": _dist([]),
            "exact_palette_membership": _dist([]),
            "v1_spatial_vs_clean_acc": _dist([]),
            "cos": _dist([]),
            "border_dL": _dist([]),
            "clean_border_dL": _dist([]),
            "v1_ssim": _dist([]),
            "teacher_hsv_s_mean": _dist([]),
        }

    with tarfile.open(tar_path, "r:") as tf:
        stream = tf.extractfile("pairs.jsonl")
        rows = [json.loads(line) for line in stream if line.strip()] if stream is not None else []
        for rec in rows:
            sp = rec.get("split", "unknown")
            split_counts[sp] = split_counts.get(sp, 0) + 1
            if blacklisted(rec):
                blacklist_violations += 1
            try:
                validate_row(rec)
            except (ValueError, KeyError, TypeError) as exc:
                c2_errors.append(f"id={rec.get('id')} seed={rec.get('seed')}: {exc}")

            clean_bytes = tf.extractfile(rec["files"]["clean"]).read()
            teacher_bytes = tf.extractfile(rec["files"]["teacher"]).read()
            inp_bytes = tf.extractfile(rec["files"]["input"]).read()
            ref_bytes = tf.extractfile(rec["files"]["reference"]).read()

            with Image.open(io.BytesIO(clean_bytes)) as im:
                clean_arr = np.asarray(im.convert("RGBA"), dtype=np.uint8).copy()
            with Image.open(io.BytesIO(teacher_bytes)) as im:
                teacher_im = im.convert("RGBA")
                teacher_im.load()
            with Image.open(io.BytesIO(inp_bytes)) as im:
                inp_arr = np.asarray(im.convert("RGBA"), dtype=np.uint8).copy()
            with Image.open(io.BytesIO(ref_bytes)) as im:
                ref_arr = np.asarray(im.convert("RGBA"), dtype=np.uint8).copy()

            alpha_vals = set(np.unique(clean_arr[..., 3]).tolist())
            vis = clean_arr[..., 3] == 255
            if not alpha_vals.issubset({0, 255}) or not bool(vis.any()):
                binary_alpha_all_pass = False
                exact_mems.append(0.0)
                pal_accs.append(0.0)
            else:
                matches = (clean_arr[:, :, None, :3] == table).all(-1)
                exact_mem = float(matches[vis].any(-1).mean())
                exact_mems.append(exact_mem)
                expected_rgb = table[matches.argmax(-1)].copy()
                expected_t = torch.from_numpy(expected_rgb).permute(2, 0, 1)[None].float() / 255.0
                rgba_t = torch.from_numpy(clean_arr).permute(2, 0, 1)[None].float() / 255.0
                pal_acc = float(_palette_accuracy(rgba_t, expected_t, rgba_t[:, 3:], pal_t))
                pal_accs.append(min(exact_mem, pal_acc))

                inp_t = torch.from_numpy(inp_arr).permute(2, 0, 1).float() / 255.0
                ref_t = torch.from_numpy(ref_arr).permute(2, 0, 1).float() / 255.0
                proj, _ = _project_and_ssim(inp_t[:3], ref_t, "avatar", theme)
                proj_t = torch.from_numpy(proj.astype(np.float32).copy()).permute(2, 0, 1)[None]
                v1_spatial_accs.append(
                    float(_palette_accuracy(proj_t, rgba_t[:, :3], rgba_t[:, 3:], pal_t))
                )

            audit = rec.get("identity_audit") or {}
            chosen_seed = rec.get("seed")
            chosen_att = next(
                (a for a in audit.get("attempts", []) if a.get("seed") == chosen_seed),
                {},
            )
            if chosen_att.get("cosine") is not None:
                cosines.append(float(chosen_att["cosine"]))
            border_dls.append(_border_dl(teacher_im))
            clean_rgb = clean_arr[..., :3].astype(np.float64) / 255.0
            clean_border_dls.append(float(border_delta(oklab(clean_rgb)[..., 0])))
            if rec.get("v1_ssim") is not None:
                v1_ssims.append(float(rec["v1_ssim"]))
            hsv_s_means.append(_hsv_s_mean(teacher_im))

    return {
        "theme": theme,
        "accepted": len(pal_accs),
        "tar_exists": True,
        "blacklist_violations": blacklist_violations,
        "c2_validation_errors": len(c2_errors),
        "c2_error_samples": c2_errors[:5],
        "binary_alpha_all_pass": binary_alpha_all_pass,
        "split_counts": split_counts,
        "palette_acc": _dist(pal_accs),
        "exact_palette_membership": _dist(exact_mems),
        "v1_spatial_vs_clean_acc": _dist(v1_spatial_accs),
        "cos": _dist(cosines),
        "border_dL": _dist(border_dls),
        "clean_border_dL": _dist(clean_border_dls),
        "v1_ssim": _dist(v1_ssims),
        "teacher_hsv_s_mean": _dist(hsv_s_means),
        "_raw": {
            "palette_acc": pal_accs,
            "exact_palette_membership": exact_mems,
            "v1_spatial_vs_clean_acc": v1_spatial_accs,
            "cos": cosines,
            "border_dL": border_dls,
            "clean_border_dL": clean_border_dls,
            "v1_ssim": v1_ssims,
            "teacher_hsv_s_mean": hsv_s_means,
        },
    }


def evaluate_stage1_gate(
    tar_by_theme: dict[str, Path],
    *,
    expected_per_theme: int = STAGE1_PAIRS_PER_THEME,
) -> dict:
    """Evaluate Stage-1 auto-gate across first 20 accepted pairs (10/theme)."""
    per_theme: dict[str, dict] = {}
    combined_raw: dict[str, list[float]] = {
        "palette_acc": [],
        "exact_palette_membership": [],
        "v1_spatial_vs_clean_acc": [],
        "cos": [],
        "border_dL": [],
        "clean_border_dL": [],
        "v1_ssim": [],
        "teacher_hsv_s_mean": [],
    }
    total_accepted = 0
    total_blacklist = 0
    total_c2_err = 0
    binary_ok = True
    fail_reasons: list[str] = []

    for theme, tar_path in tar_by_theme.items():
        summary = summarize_tar(tar_path, theme)
        raw = summary.pop("_raw")
        per_theme[theme] = summary
        total_accepted += summary["accepted"]
        total_blacklist += summary["blacklist_violations"]
        total_c2_err += summary["c2_validation_errors"]
        binary_ok = binary_ok and summary["binary_alpha_all_pass"]
        for key, vals in raw.items():
            combined_raw[key].extend(vals)
        if summary["accepted"] != expected_per_theme:
            fail_reasons.append(f"{theme}: accepted={summary['accepted']} != {expected_per_theme}")

    expected_total = expected_per_theme * len(tar_by_theme)
    combined = {k: _dist(v) for k, v in combined_raw.items()}

    if total_accepted != expected_total:
        fail_reasons.append(f"total_accepted={total_accepted} != {expected_total}")
    if total_blacklist > 0:
        fail_reasons.append(f"blacklist_violations={total_blacklist}")
    if total_c2_err > 0:
        fail_reasons.append(f"c2_validation_errors={total_c2_err}")
    if not binary_ok:
        fail_reasons.append("binary_alpha_failed")

    pal_min = combined["palette_acc"]["min"]
    pal_mean = combined["palette_acc"]["mean"]
    exact_min = combined["exact_palette_membership"]["min"]
    cos_med = combined["cos"]["median"]
    bdl_max = combined["border_dL"]["max"]
    bdl_med = combined["border_dL"]["median"]

    if pal_min is None or pal_min < 0.99:
        fail_reasons.append(f"palette_acc_min={pal_min} < 0.99")
    if pal_mean is None or pal_mean < 0.99:
        fail_reasons.append(f"palette_acc_mean={pal_mean} < 0.99")
    if exact_min is None or exact_min < 0.99:
        fail_reasons.append(f"exact_palette_membership_min={exact_min} < 0.99")
    if cos_med is None or cos_med < 0.72:
        fail_reasons.append(f"cos_median={cos_med} < 0.72")
    if bdl_max is None or bdl_max > 0.03:
        fail_reasons.append(f"border_dL_max={bdl_max} > 0.03")
    if bdl_med is None or bdl_med > 0.03:
        fail_reasons.append(f"border_dL_median={bdl_med} > 0.03")

    return {
        "verdict": "PASS" if not fail_reasons else "FAIL",
        "expected_total": expected_total,
        "total_accepted": total_accepted,
        "blacklist_violations": total_blacklist,
        "c2_validation_errors": total_c2_err,
        "binary_alpha_all_pass": binary_ok,
        "thresholds": {
            "palette_acc_min": 0.99,
            "palette_acc_mean": 0.99,
            "cos_median": 0.72,
            "border_dL_max": 0.03,
        },
        "combined": combined,
        "per_theme": per_theme,
        "fail_reasons": fail_reasons,
    }


def _zero_pairs_result(archive: Path, adapter: SDEditThemedTeacher, elapsed: float) -> dict:
    return {
        "accepted": 0,
        "accepted_by_preset": {"avatar": 0, "icon": 0, "scene": 0},
        "accepted_by_split": {"train": 0, "validation": 0, "test": 0},
        "attempts": len(adapter.attempt_log),
        "rejected": {
            "identity_audit": sum(
                1 for a in adapter.attempt_log if a["status"] == "identity_rejected"
            )
        },
        "stop_reason": "zero_accepted",
        "elapsed_seconds": round(elapsed, 3),
        "output": str(archive),
    }


def _run_generate(
    manifest_path: Path,
    archive: Path,
    theme: str,
    adapter: SDEditThemedTeacher,
    identity: DINOv2IdentityFloor,
    cfg: dict,
    *,
    max_pairs: int,
    max_attempts: int,
    max_seconds: float,
) -> dict:
    t0 = time.monotonic()
    try:
        return generate_pairs(
            manifest_path,
            archive,
            theme=theme,
            teacher=adapter,
            identity_scorer=identity,
            identity_floor=IDENTITY_FLOOR,
            seed=cfg["seed"],
            target_mode=cfg["target_mode"],
            source_blacklist=cfg["source_blacklist"],
            ssim_floors=cfg.get("pair_ssim_floors"),
            min_pairs=1,
            max_pairs=max_pairs,
            max_attempts=max_attempts,
            max_seconds=max_seconds,
        )
    except ValueError as exc:
        if "accepted 0 pairs" not in str(exc):
            raise
        return _zero_pairs_result(archive, adapter, time.monotonic() - t0)


def main() -> None:
    hardware = os.environ["C1_HARDWARE"]
    budget_s = float(os.environ.get("BULK_BUDGET_S", "7200.0"))
    started = time.monotonic()
    print(
        f"[c1-remote] hardware={hardware} teacher_path={TEACHER_PATH} bulk starting "
        f"(target={BULK_MAX_PAIRS}/theme stage1={STAGE1_PAIRS_PER_THEME}/theme "
        f"max_attempts={BULK_MAX_ATTEMPTS}/theme max_s={BULK_MAX_SECONDS_PER_THEME:.0f} "
        f"strength={SDEDIT_STRENGTH} adapter_scale={ADAPTER_CONDITIONING_SCALE} "
        f"lora_weight={LORA_ADAPTER_WEIGHTS} floor={IDENTITY_FLOOR} budget_s={budget_s:.0f}s)...",
        flush=True,
    )

    counters = {t: {"att": 0, "acc": 0} for t in PALETTES}
    stop_event = threading.Event()

    def heartbeat() -> None:
        while not stop_event.wait(60.0):
            elapsed = int(time.monotonic() - started)
            parts = [f"{t}:att={counters[t]['att']},acc={counters[t]['acc']}" for t in PALETTES]
            print(f"[c1-heartbeat] elapsed={elapsed}s {' '.join(parts)}", flush=True)

    hb = threading.Thread(target=heartbeat, daemon=True)
    hb.start()
    cache_root = Path(tempfile.mkdtemp(prefix="c1-stage1-cache-"))

    try:
        cfg, root = job_inputs(Path("/content/pixel16/work/c1/c1_config.json"))
        if cfg.get("target_mode") != "projected_theme":
            raise ValueError(f"expected target_mode='projected_theme', got {cfg.get('target_mode')!r}")
        if not {2037, 2038}.issubset(set(cfg.get("source_blacklist", []))):
            raise ValueError(f"source_blacklist missing 2037/2038: {cfg.get('source_blacklist')!r}")
        if cfg.get("seeds_per_attempt") != SEEDS_PER_ATTEMPT:
            raise ValueError(f"expected seeds_per_attempt={SEEDS_PER_ATTEMPT}, got {cfg.get('seeds_per_attempt')!r}")
        if hardware != "T4" or not torch.cuda.is_available() or "T4" not in torch.cuda.get_device_name(0):
            raise RuntimeError(f"expected allocated T4 GPU, got {hardware}")

        output = root / cfg["output"]
        if output.exists():
            raise FileExistsError(f"output directory already exists: {output}")
        output.mkdir(parents=True)

        # Omit recipe_root so ensure_job_weights fetches only the minimal SDXL base manifest.
        sdedit_cfg = {k: v for k, v in cfg.items() if k != "recipe_root"}
        sdedit_cfg["phase"] = "C1-sdedit-bulk"

        report: dict = {
            "phase": "C1-bulk-sdedit-projected-theme",
            "teacher_path": TEACHER_PATH,
            "sdedit_strength": SDEDIT_STRENGTH,
            "adapter_conditioning_scale": ADAPTER_CONDITIONING_SCALE,
            "lora_adapter_weights": LORA_ADAPTER_WEIGHTS,
            "identity_floor": IDENTITY_FLOOR,
            "target_mode": cfg["target_mode"],
            "source_blacklist": cfg["source_blacklist"],
            "hardware": hardware,
            "seeds_per_attempt": SEEDS_PER_ATTEMPT,
            "stage1_pairs_per_theme": STAGE1_PAIRS_PER_THEME,
            "max_pairs_per_theme": BULK_MAX_PAIRS,
            "max_attempts_per_theme": BULK_MAX_ATTEMPTS,
            "max_seconds_per_theme": BULK_MAX_SECONDS_PER_THEME,
            "bulk_budget_s": budget_s,
            "stages": [],
        }

        with _stage(output, report, "resume"):
            restore(root / "resume", output, ("pairs",))

        with _stage(output, report, "weights"):
            ensure_job_weights(sdedit_cfg, root)
            config, troot = read_teacher(sdedit_cfg, root)
            config.update(
                **device_config(hardware),
                strength=SDEDIT_STRENGTH,
                adapter_conditioning_scale=ADAPTER_CONDITIONING_SCALE,
            )

        manifest_path = root / cfg["source_manifest"]
        with _stage(output, report, "index_controls"):
            controls = _index_controls(manifest_path)
            report["indexed_controls"] = len(controls)
            print(f"[c1-bulk] indexed {len(controls)} precomputed Canny controls", flush=True)

        with _stage(output, report, "load_identity"):
            identity = DINOv2IdentityFloor(
                root / cfg["dinov2_bundle"], root / cfg["dinov2_manifest"], "cuda"
            )

        stage1_tars: dict[str, Path] = {}
        stage1_elapsed: dict[str, float] = {}
        lora_evidence_by_theme: dict[str, dict] = {}
        df_teacher = None
        df_lora_evidence: dict | None = None

        # --- Stage 1: first 10 accepted pairs/theme (20 total) ---
        for theme in ("medieval", "darkfantasy"):
            elapsed_total = time.monotonic() - started
            s1_max_s = min(900.0, max(120.0, budget_s - elapsed_total - 240.0))
            with _stage(output, report, f"stage1_{theme}"):
                teacher = load_teacher(config, troot, defer_placement=True)
                lora = output / theme / "lora" / f"{theme}.safetensors"
                lora_ev = _verify_and_attach_lora(
                    teacher, theme, lora, LORA_ADAPTER_WEIGHTS, device="cuda"
                )
                lora_evidence_by_theme[theme] = lora_ev
                adapter = SDEditThemedTeacher(
                    teacher,
                    theme,
                    lora_ev,
                    identity,
                    controls,
                    counters,
                    prompt=THEME_SDEDIT_PROMPTS[theme],
                    cache_dir=cache_root,
                )
                s1_tar = output / f"{theme}_stage1.tar"
                s1_pairs = _run_generate(
                    manifest_path,
                    s1_tar,
                    theme,
                    adapter,
                    identity,
                    cfg,
                    max_pairs=STAGE1_PAIRS_PER_THEME,
                    max_attempts=BULK_MAX_ATTEMPTS,
                    max_seconds=s1_max_s,
                )
                stage1_tars[theme] = s1_tar
                stage1_elapsed[theme] = float(s1_pairs["elapsed_seconds"])
                report.setdefault("stage1", {})[theme] = {
                    "pairs": s1_pairs,
                    "attempt_log": adapter.attempt_log,
                }
                if theme == "darkfantasy":
                    # Keep darkfantasy teacher resident in VRAM for zero-reload Stage-2 start.
                    df_teacher = teacher
                    df_lora_evidence = lora_ev
                    del adapter
                else:
                    del adapter, teacher
                    _release()

        # --- Stage-1 auto-gate (20 pairs) ---
        with _stage(output, report, "stage1_auto_gate"):
            gate = evaluate_stage1_gate(stage1_tars, expected_per_theme=STAGE1_PAIRS_PER_THEME)
            report["stage1_gate"] = gate
            print(
                f"[c1-bulk] STAGE1_GATE verdict={gate['verdict']} "
                f"total={gate['total_accepted']}/{gate['expected_total']} "
                f"pal_min={gate['combined']['palette_acc']['min']} "
                f"pal_mean={gate['combined']['palette_acc']['mean']} "
                f"cos_med={gate['combined']['cos']['median']} "
                f"border_max={gate['combined']['border_dL']['max']} "
                f"fail_reasons={gate['fail_reasons']}",
                flush=True,
            )

        if gate["verdict"] != "PASS":
            if df_teacher is not None:
                del df_teacher
                df_teacher = None
            _release()
            report["total_seconds"] = round(time.monotonic() - started, 2)
            report["status"] = "STAGE1_GATE_FAILED"
            _save(output, report)
            print("[c1-remote] Stage-1 auto-gate FAILED; stopping cleanly (exit 3)", flush=True)
            sys.exit(3)

        # --- Stage 2: Bulk 250/theme (darkfantasy first to reuse loaded teacher) ---
        bulk_order = ("darkfantasy", "medieval")
        for idx, theme in enumerate(bulk_order):
            counters[theme] = {"att": 0, "acc": 0}
            elapsed_total = time.monotonic() - started
            budget_left = budget_s - elapsed_total
            if idx == 0:
                theme_max_s = min(
                    BULK_MAX_SECONDS_PER_THEME,
                    max(300.0, min(budget_left - 120.0, (budget_left - 180.0) * 0.55)),
                )
            else:
                theme_max_s = min(
                    BULK_MAX_SECONDS_PER_THEME,
                    max(300.0, budget_left - 120.0),
                )
            with _stage(output, report, f"{theme}_bulk"):
                report.setdefault(theme, {})
                if theme == "darkfantasy" and df_teacher is not None and df_lora_evidence is not None:
                    teacher = df_teacher
                    lora_ev = df_lora_evidence
                    df_teacher = None
                    print("[c1-bulk] reusing resident darkfantasy teacher (0s reload)", flush=True)
                else:
                    teacher = load_teacher(config, troot, defer_placement=True)
                    lora = output / theme / "lora" / f"{theme}.safetensors"
                    lora_ev = _verify_and_attach_lora(
                        teacher, theme, lora, LORA_ADAPTER_WEIGHTS, device="cuda"
                    )
                adapter = SDEditThemedTeacher(
                    teacher,
                    theme,
                    lora_ev,
                    identity,
                    controls,
                    counters,
                    prompt=THEME_SDEDIT_PROMPTS[theme],
                    cache_dir=cache_root,
                )
                archive = output / f"{theme}.tar"
                pairs = _run_generate(
                    manifest_path,
                    archive,
                    theme,
                    adapter,
                    identity,
                    cfg,
                    max_pairs=BULK_MAX_PAIRS,
                    max_attempts=BULK_MAX_ATTEMPTS,
                    max_seconds=theme_max_s,
                )
                total_gen_s = round(stage1_elapsed[theme] + float(pairs["elapsed_seconds"]), 3)
                sum_att_s = round(sum(float(a.get("seconds", 0.0)) for a in adapter.attempt_log), 2)
                acc_n = int(pairs["accepted"])
                eff_s_per_pair = round(total_gen_s / acc_n, 2) if acc_n > 0 else None
                report[theme]["theme_max_seconds"] = round(theme_max_s, 1)
                report[theme]["prompt"] = THEME_SDEDIT_PROMPTS[theme]
                report[theme]["pairs"] = pairs
                report[theme]["stage1_pairs_elapsed_seconds"] = round(stage1_elapsed[theme], 3)
                report[theme]["total_generation_seconds"] = total_gen_s
                report[theme]["sum_attempt_seconds"] = sum_att_s
                report[theme]["effective_s_per_pair"] = eff_s_per_pair
                report[theme]["attempt_log"] = adapter.attempt_log
                del adapter, teacher
                _release()
                if stage1_tars[theme].is_file():
                    stage1_tars[theme].unlink()

        # --- Stage 3: Final verification + digests ---
        with _stage(output, report, "final_verify"):
            tar_sha256: dict[str, str] = {}
            tar_bytes: dict[str, int] = {}
            final_summary: dict[str, dict] = {}
            for theme in ("medieval", "darkfantasy"):
                tar_p = output / f"{theme}.tar"
                if tar_p.is_file():
                    tar_sha256[tar_p.name] = sha256_file(tar_p)
                    tar_bytes[tar_p.name] = tar_p.stat().st_size
                s = summarize_tar(tar_p, theme)
                s.pop("_raw", None)
                pairs_info = report.get(theme, {}).get("pairs", {})
                s["attempts"] = int(pairs_info.get("attempts", 0))
                s["acceptance_rate"] = round(s["accepted"] / s["attempts"], 4) if s["attempts"] else 0.0
                s["stop_reason"] = pairs_info.get("stop_reason")
                s["rejected"] = pairs_info.get("rejected", {})
                s["total_generation_seconds"] = report.get(theme, {}).get("total_generation_seconds")
                s["effective_s_per_pair"] = report.get(theme, {}).get("effective_s_per_pair")
                final_summary[theme] = s
            report["tar_sha256"] = tar_sha256
            report["tar_bytes"] = tar_bytes
            report["final_summary"] = final_summary

        report["total_seconds"] = round(time.monotonic() - started, 2)
        report["status"] = "complete"
        _save(output, report)
        print(
            f"[c1-remote] bulk complete total_seconds={report['total_seconds']} "
            f"medieval={report['final_summary']['medieval']['accepted']} "
            f"darkfantasy={report['final_summary']['darkfantasy']['accepted']}",
            flush=True,
        )
    finally:
        stop_event.set()
        hb.join(timeout=5.0)
        shutil.rmtree(cache_root, ignore_errors=True)
        _release()


if __name__ == "__main__":
    main()
