"""Remote Colab worker for C1 bulk Stage 2 pair generation (train+val pairs).

Uses the B53-proven SDEdit teacher path with TASK-25 projected_theme targets,
A23 source blacklist, A24 per-pair border_dL <= 0.03 rejection at generation time,
budget-aware early stop, and zero edits to ml/ or engine/.
"""

from __future__ import annotations

import gc
import io
import json
import os
import sys
import tarfile
import threading
import time
import traceback
from collections import Counter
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
BORDER_DL_MAX = float(os.environ.get("BORDER_DL_MAX", "0.03"))
BULK_MAX_PAIRS = int(os.environ.get("BULK_MAX_PAIRS", "250"))
BULK_MAX_ATTEMPTS = int(os.environ.get("BULK_MAX_ATTEMPTS", "750"))
BULK_MAX_SECONDS_PER_THEME = float(os.environ.get("BULK_MAX_SECONDS_PER_THEME", "5400.0"))
MIN_PAIRS_PER_THEME_FLOOR = int(os.environ.get("MIN_PAIRS_PER_THEME_FLOOR", "150"))
MIN_COMBINED_VAL_FLOOR = int(os.environ.get("MIN_COMBINED_VAL_FLOOR", "12"))
FINAL_VERIFY_RESERVE_S = 90.0
NEXT_TEACHER_LOAD_S = 45.0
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


def _dist(values: list[float]) -> dict[str, float | int | None]:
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
    """Adapter exposing the SDEdit teacher path with A24 per-pair border_dL rejection."""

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
        border_dl_max: float = BORDER_DL_MAX,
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
        self._border_dl_max = float(border_dl_max)
        self.provenance = {
            **getattr(teacher, "provenance", {}),
            "teacher_path": TEACHER_PATH,
            "lora": lora_evidence,
            "lora_adapter_weights": self._lora_adapter_weights,
            "border_dl_max": self._border_dl_max,
            "prompt": self._prompt,
        }
        self.attempt_log: list[dict] = []

    def _control_for(self, source: Image.Image) -> tuple[Image.Image, str]:
        ctrl_path = self._controls.get(pixel_hash(source))
        if ctrl_path is not None and ctrl_path.is_file():
            with Image.open(ctrl_path) as im:
                return im.convert("RGB"), "precomputed"
        return canny_edges(source).convert("RGB"), "recomputed"

    def _estimate_attempt_seconds(self) -> float:
        recent = [float(a["seconds"]) for a in self.attempt_log[-10:] if a.get("seconds") is not None]
        base = (sum(recent) / len(recent)) if len(recent) >= 5 else 4.0
        clamped = min(15.0, max(3.0, base))
        return clamped + 2.0

    def _log_progress(self, msg: str, attempt_idx: int) -> None:
        if attempt_idx <= 20 or attempt_idx % 5 == 0 or "err=border_dL" in msg:
            print(msg, flush=True)

    def generate_audited(self, source: Image.Image, stage: str, seed: int, deadline, **debug):
        del stage, debug
        if deadline is not None:
            rem = deadline - time.monotonic()
            est_s = self._estimate_attempt_seconds()
            if rem <= est_s:
                next_att = len(self.attempt_log) + 1
                print(
                    f"[c1-bulk] theme={self.theme} budget-aware early stop before att={next_att} "
                    f"(rem={rem:.1f}s < est={est_s:.1f}s)",
                    flush=True,
                )
                raise TimeoutError("budget-aware early stop before cap")

        attempt_idx = len(self.attempt_log) + 1
        theme_counters = self._counters.setdefault(self.theme, {"att": 0, "acc": 0, "rej_bdl": 0})
        theme_counters["att"] = attempt_idx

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
            self.attempt_log.append({
                "attempt": attempt_idx,
                "seed": seed,
                "status": "identity_rejected",
                "error": "teacher_geometry_mismatch",
                "seconds": elapsed,
                "control_source": ctrl_src,
            })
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
            self.attempt_log.append({
                "attempt": attempt_idx,
                "seed": seed,
                "status": "identity_rejected",
                "error": "dinov2_identity",
                "seconds": elapsed,
                "cosine": round(cos, 6),
                "teacher_hsv_s_mean": round(s_mean, 6),
                "border_dL": round(b_dl, 6),
                "control_source": ctrl_src,
            })
            self._log_progress(
                f"[c1-bulk] theme={self.theme} att={attempt_idx} seed={seed} "
                f"status=reject err=dinov2_identity s={elapsed:.2f} cos={cos:.4f} "
                f"S={s_mean:.3f} border={b_dl:.4f}",
                attempt_idx,
            )
            raise IdentityRejected(err_msg)

        if b_dl > self._border_dl_max:
            err_msg = f"border_dL {b_dl:.6f} > {self._border_dl_max:.2f}"
            self.attempt_log.append({
                "attempt": attempt_idx,
                "seed": seed,
                "status": "identity_rejected",
                "error": "border_dL",
                "seconds": elapsed,
                "cosine": round(cos, 6),
                "teacher_hsv_s_mean": round(s_mean, 6),
                "border_dL": round(b_dl, 6),
                "control_source": ctrl_src,
            })
            theme_counters["rej_bdl"] = theme_counters.get("rej_bdl", 0) + 1
            self._log_progress(
                f"[c1-bulk] theme={self.theme} att={attempt_idx} seed={seed} "
                f"status=reject err=border_dL s={elapsed:.2f} cos={cos:.4f} "
                f"S={s_mean:.3f} border={b_dl:.4f}",
                attempt_idx,
            )
            raise IdentityRejected(err_msg)

        theme_counters["acc"] += 1
        self.attempt_log.append({
            "attempt": attempt_idx,
            "seed": seed,
            "status": "accepted_by_teacher",
            "seconds": elapsed,
            "cosine": round(cos, 6),
            "teacher_hsv_s_mean": round(s_mean, 6),
            "border_dL": round(b_dl, 6),
            "control_source": ctrl_src,
        })
        audit_report = {
            "teacher_path": TEACHER_PATH,
            "chosen": seed,
            "sdedit_strength": self._strength,
            "adapter_conditioning_scale": self._adapter_conditioning_scale,
            "lora_adapter_weights": self._lora_adapter_weights,
            "border_dl_max": self._border_dl_max,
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
        self._log_progress(
            f"[c1-bulk] theme={self.theme} att={attempt_idx} seed={seed} "
            f"status=ok s={elapsed:.2f} cos={cos:.4f} S={s_mean:.3f} border={b_dl:.4f} ctrl={ctrl_src}",
            attempt_idx,
        )
        return teacher_result, audit_report


def fast_tar_census(tar_path: Path, theme: str, *, border_dl_max: float = BORDER_DL_MAX) -> dict:
    """Fast metadata-only census from pairs.jsonl (zero PNG decoding on Colab CPU)."""
    split_counts: dict[str, int] = {"train": 0, "validation": 0, "test": 0}
    groups_by_split: dict[str, set[str]] = {"train": set(), "validation": set(), "test": set()}
    sources_by_split: dict[str, set[str]] = {"train": set(), "validation": set(), "test": set()}
    cosines: list[float] = []
    border_dls: list[float] = []
    v1_ssims: list[float] = []
    hsv_s_means: list[float] = []
    blacklist_violations = 0
    c2_errors: list[str] = []
    accepted = 0

    if not tar_path.is_file():
        return {
            "theme": theme,
            "tar_exists": False,
            "accepted": 0,
            "split_counts": split_counts,
            "identity_group_counts_by_split": {k: 0 for k in split_counts},
            "identity_group_overlap_train_val": 0,
            "source_overlap_train_val": 0,
            "border_dl_over_003": 0,
            "blacklist_violations": 0,
            "c2_validation_errors": 0,
            "c2_error_samples": [],
            "cos": _dist([]),
            "border_dL": _dist([]),
            "v1_ssim": _dist([]),
            "teacher_hsv_s_mean": _dist([]),
            "_groups_by_split": groups_by_split,
            "_sources_by_split": sources_by_split,
        }

    with tarfile.open(tar_path, "r:") as tf:
        stream = tf.extractfile("pairs.jsonl")
        rows = [json.loads(line) for line in stream if line.strip()] if stream is not None else []
        for rec in rows:
            accepted += 1
            sp = str(rec.get("split", "unknown"))
            split_counts[sp] = split_counts.get(sp, 0) + 1
            ig = rec.get("identity_group")
            if ig:
                groups_by_split.setdefault(sp, set()).add(str(ig))
            src_sha = (rec.get("pixel_sha256") or {}).get("source")
            if src_sha:
                sources_by_split.setdefault(sp, set()).add(str(src_sha))
            if blacklisted(rec):
                blacklist_violations += 1
            try:
                validate_row(rec)
            except (ValueError, KeyError, TypeError) as exc:
                c2_errors.append(f"id={rec.get('id')} seed={rec.get('seed')}: {exc}")

            audit = rec.get("identity_audit") or {}
            chosen_seed = rec.get("seed")
            chosen_att = next(
                (a for a in audit.get("attempts", []) if a.get("seed") == chosen_seed),
                {},
            )
            if chosen_att.get("cosine") is not None:
                cosines.append(float(chosen_att["cosine"]))
            if chosen_att.get("border_dL") is not None:
                border_dls.append(float(chosen_att["border_dL"]))
            if chosen_att.get("teacher_hsv_s_mean") is not None:
                hsv_s_means.append(float(chosen_att["teacher_hsv_s_mean"]))
            if rec.get("v1_ssim") is not None:
                v1_ssims.append(float(rec["v1_ssim"]))

    return {
        "theme": theme,
        "tar_exists": True,
        "accepted": accepted,
        "split_counts": split_counts,
        "identity_group_counts_by_split": {k: len(v) for k, v in groups_by_split.items()},
        "identity_group_overlap_train_val": len(groups_by_split["train"] & groups_by_split["validation"]),
        "source_overlap_train_val": len(sources_by_split["train"] & sources_by_split["validation"]),
        "border_dl_over_003": sum(1 for x in border_dls if x > border_dl_max),
        "blacklist_violations": blacklist_violations,
        "c2_validation_errors": len(c2_errors),
        "c2_error_samples": c2_errors[:5],
        "cos": _dist(cosines),
        "border_dL": _dist(border_dls),
        "v1_ssim": _dist(v1_ssims),
        "teacher_hsv_s_mean": _dist(hsv_s_means),
        "_groups_by_split": groups_by_split,
        "_sources_by_split": sources_by_split,
    }


def summarize_tar(tar_path: Path, theme: str, *, border_dl_max: float = BORDER_DL_MAX) -> dict:
    """Measure projected_theme palette, identity, border_dL, split overlap, and C2 validity."""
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
    groups_by_split: dict[str, set[str]] = {"train": set(), "validation": set(), "test": set()}
    sources_by_split: dict[str, set[str]] = {"train": set(), "validation": set(), "test": set()}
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
            "identity_group_counts_by_split": {k: 0 for k in split_counts},
            "identity_group_overlap_train_val": 0,
            "source_overlap_train_val": 0,
            "border_dl_over_003": 0,
            "palette_acc": _dist([]),
            "exact_palette_membership": _dist([]),
            "v1_spatial_vs_clean_acc": _dist([]),
            "cos": _dist([]),
            "border_dL": _dist([]),
            "clean_border_dL": _dist([]),
            "v1_ssim": _dist([]),
            "teacher_hsv_s_mean": _dist([]),
            "_raw": {
                "palette_acc": [],
                "exact_palette_membership": [],
                "v1_spatial_vs_clean_acc": [],
                "cos": [],
                "border_dL": [],
                "clean_border_dL": [],
                "v1_ssim": [],
                "teacher_hsv_s_mean": [],
                "groups_by_split": groups_by_split,
                "sources_by_split": sources_by_split,
            },
        }

    with tarfile.open(tar_path, "r:") as tf:
        stream = tf.extractfile("pairs.jsonl")
        rows = [json.loads(line) for line in stream if line.strip()] if stream is not None else []
        for rec in rows:
            sp = str(rec.get("split", "unknown"))
            split_counts[sp] = split_counts.get(sp, 0) + 1
            ig = rec.get("identity_group")
            if ig:
                groups_by_split.setdefault(sp, set()).add(str(ig))
            src_sha = (rec.get("pixel_sha256") or {}).get("source")
            if src_sha:
                sources_by_split.setdefault(sp, set()).add(str(src_sha))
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
        "identity_group_counts_by_split": {k: len(v) for k, v in groups_by_split.items()},
        "identity_group_overlap_train_val": len(groups_by_split["train"] & groups_by_split["validation"]),
        "source_overlap_train_val": len(sources_by_split["train"] & sources_by_split["validation"]),
        "border_dl_over_003": sum(1 for x in border_dls if x > border_dl_max),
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
            "groups_by_split": groups_by_split,
            "sources_by_split": sources_by_split,
        },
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
            require_splits=False,
        )
    except ValueError as exc:
        if "accepted 0 pairs" not in str(exc):
            raise
        return _zero_pairs_result(archive, adapter, time.monotonic() - t0)


def main() -> None:
    hardware = os.environ["C1_HARDWARE"]
    budget_s = float(os.environ.get("BULK_BUDGET_S", "4500.0"))
    started = time.monotonic()
    print(
        f"[c1-remote] hardware={hardware} teacher_path={TEACHER_PATH} Stage-2 bulk starting "
        f"(target={BULK_MAX_PAIRS}/theme max_attempts={BULK_MAX_ATTEMPTS}/theme "
        f"max_s={BULK_MAX_SECONDS_PER_THEME:.0f} strength={SDEDIT_STRENGTH} "
        f"adapter_scale={ADAPTER_CONDITIONING_SCALE} lora_weight={LORA_ADAPTER_WEIGHTS} "
        f"floor={IDENTITY_FLOOR} border_dl_max={BORDER_DL_MAX} budget_s={budget_s:.0f}s)...",
        flush=True,
    )

    counters = {t: {"att": 0, "acc": 0, "rej_bdl": 0} for t in PALETTES}
    stop_event = threading.Event()

    def heartbeat() -> None:
        while not stop_event.wait(60.0):
            elapsed = int(time.monotonic() - started)
            parts = [
                f"{t}:att={counters[t]['att']},acc={counters[t]['acc']},bdl={counters[t]['rej_bdl']}"
                for t in PALETTES
            ]
            print(f"[c1-heartbeat] elapsed={elapsed}s {' '.join(parts)}", flush=True)

    hb = threading.Thread(target=heartbeat, daemon=True)
    hb.start()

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
        sdedit_cfg["phase"] = "C1-sdedit-bulk-stage2"

        report: dict = {
            "phase": "C1-bulk-stage2-sdedit-projected-theme",
            "teacher_path": TEACHER_PATH,
            "sdedit_strength": SDEDIT_STRENGTH,
            "adapter_conditioning_scale": ADAPTER_CONDITIONING_SCALE,
            "lora_adapter_weights": LORA_ADAPTER_WEIGHTS,
            "identity_floor": IDENTITY_FLOOR,
            "border_dl_max": BORDER_DL_MAX,
            "target_mode": cfg["target_mode"],
            "source_blacklist": cfg["source_blacklist"],
            "hardware": hardware,
            "seeds_per_attempt": SEEDS_PER_ATTEMPT,
            "max_pairs_per_theme": BULK_MAX_PAIRS,
            "max_attempts_per_theme": BULK_MAX_ATTEMPTS,
            "max_seconds_per_theme": BULK_MAX_SECONDS_PER_THEME,
            "floors_config": {
                "min_pairs_per_theme": MIN_PAIRS_PER_THEME_FLOOR,
                "min_combined_validation": MIN_COMBINED_VAL_FLOOR,
            },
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

        bulk_order = ("medieval", "darkfantasy")
        for idx, theme in enumerate(bulk_order):
            counters[theme] = {"att": 0, "acc": 0, "rej_bdl": 0}
            with _stage(output, report, f"{theme}_bulk"):
                report.setdefault(theme, {})
                teacher = load_teacher(config, troot, defer_placement=True)
                lora = output / theme / "lora" / f"{theme}.safetensors"
                lora_ev = _verify_and_attach_lora(
                    teacher, theme, lora, LORA_ADAPTER_WEIGHTS, device="cuda"
                )
                budget_left = budget_s - (time.monotonic() - started)
                if idx == 0:
                    theme_max_s = min(
                        BULK_MAX_SECONDS_PER_THEME,
                        max(300.0, (budget_left - FINAL_VERIFY_RESERVE_S - NEXT_TEACHER_LOAD_S) * 0.50),
                    )
                else:
                    theme_max_s = min(
                        BULK_MAX_SECONDS_PER_THEME,
                        max(60.0, budget_left - FINAL_VERIFY_RESERVE_S),
                    )
                print(
                    f"[c1-bulk] starting {theme}_bulk budget_left={budget_left:.1f}s "
                    f"theme_max_s={theme_max_s:.1f}s max_pairs={BULK_MAX_PAIRS} "
                    f"max_attempts={BULK_MAX_ATTEMPTS} border_dl_max={BORDER_DL_MAX}",
                    flush=True,
                )
                adapter = SDEditThemedTeacher(
                    teacher,
                    theme,
                    lora_ev,
                    identity,
                    controls,
                    counters,
                    prompt=THEME_SDEDIT_PROMPTS[theme],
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
                total_gen_s = round(float(pairs["elapsed_seconds"]), 3)
                att_secs = [float(a["seconds"]) for a in adapter.attempt_log if a.get("seconds") is not None]
                sum_att_s = round(sum(att_secs), 2)
                mean_att_s = round(sum(att_secs) / len(att_secs), 3) if att_secs else None
                acc_n = int(pairs["accepted"])
                eff_s_per_pair = round(total_gen_s / acc_n, 2) if acc_n > 0 else None
                teacher_rej = dict(
                    Counter(
                        str(a.get("error", "unknown"))
                        for a in adapter.attempt_log
                        if a.get("status") == "identity_rejected"
                    )
                )
                report[theme]["theme_max_seconds"] = round(theme_max_s, 1)
                report[theme]["prompt"] = THEME_SDEDIT_PROMPTS[theme]
                report[theme]["pairs"] = pairs
                report[theme]["teacher_rejections"] = teacher_rej
                report[theme]["total_generation_seconds"] = total_gen_s
                report[theme]["sum_attempt_seconds"] = sum_att_s
                report[theme]["mean_attempt_seconds"] = mean_att_s
                report[theme]["effective_s_per_pair"] = eff_s_per_pair
                report[theme]["attempt_log"] = adapter.attempt_log
                print(
                    f"[c1-bulk] finished {theme}_bulk accepted={acc_n} "
                    f"attempts={pairs['attempts']} stop={pairs['stop_reason']} "
                    f"splits={pairs['accepted_by_split']} teacher_rej={teacher_rej} "
                    f"s/pair={eff_s_per_pair}",
                    flush=True,
                )
                del adapter, teacher
                _release()

        # --- Final fast metadata verification + digests ---
        with _stage(output, report, "final_verify"):
            tar_sha256: dict[str, str] = {}
            tar_bytes: dict[str, int] = {}
            final_summary: dict[str, dict] = {}
            combined_splits: dict[str, int] = {"train": 0, "validation": 0, "test": 0}
            combined_groups: dict[str, set[str]] = {"train": set(), "validation": set(), "test": set()}
            combined_sources: dict[str, set[str]] = {"train": set(), "validation": set(), "test": set()}
            total_bdl_over = 0
            total_bl_viol = 0
            total_c2_err = 0

            for theme in bulk_order:
                tar_p = output / f"{theme}.tar"
                if tar_p.is_file():
                    tar_sha256[tar_p.name] = sha256_file(tar_p)
                    tar_bytes[tar_p.name] = tar_p.stat().st_size
                s = fast_tar_census(tar_p, theme)
                g_by_s = s.pop("_groups_by_split")
                src_by_s = s.pop("_sources_by_split")
                for sp, cnt in s["split_counts"].items():
                    combined_splits[sp] = combined_splits.get(sp, 0) + cnt
                for sp, gset in g_by_s.items():
                    combined_groups.setdefault(sp, set()).update(gset)
                for sp, sset in src_by_s.items():
                    combined_sources.setdefault(sp, set()).update(sset)
                total_bdl_over += s["border_dl_over_003"]
                total_bl_viol += s["blacklist_violations"]
                total_c2_err += s["c2_validation_errors"]

                pairs_info = report.get(theme, {}).get("pairs", {})
                s["attempts"] = int(pairs_info.get("attempts", 0))
                s["acceptance_rate"] = round(s["accepted"] / s["attempts"], 4) if s["attempts"] else 0.0
                s["stop_reason"] = pairs_info.get("stop_reason")
                s["rejected"] = pairs_info.get("rejected", {})
                s["teacher_rejections"] = report.get(theme, {}).get("teacher_rejections", {})
                s["total_generation_seconds"] = report.get(theme, {}).get("total_generation_seconds")
                s["mean_attempt_seconds"] = report.get(theme, {}).get("mean_attempt_seconds")
                s["effective_s_per_pair"] = report.get(theme, {}).get("effective_s_per_pair")
                final_summary[theme] = s

            combined_overlap = len(combined_groups["train"] & combined_groups["validation"])
            combined_src_overlap = len(combined_sources["train"] & combined_sources["validation"])
            med_acc = final_summary["medieval"]["accepted"]
            df_acc = final_summary["darkfantasy"]["accepted"]
            combined_val = combined_splits.get("validation", 0)

            fail_reasons: list[str] = []
            if med_acc < MIN_PAIRS_PER_THEME_FLOOR:
                fail_reasons.append(f"medieval_accepted={med_acc} < {MIN_PAIRS_PER_THEME_FLOOR}")
            if df_acc < MIN_PAIRS_PER_THEME_FLOOR:
                fail_reasons.append(f"darkfantasy_accepted={df_acc} < {MIN_PAIRS_PER_THEME_FLOOR}")
            if combined_val < MIN_COMBINED_VAL_FLOOR:
                fail_reasons.append(f"combined_validation={combined_val} < {MIN_COMBINED_VAL_FLOOR}")
            for theme in bulk_order:
                sc = final_summary[theme]["split_counts"]
                if sc.get("train", 0) < 1:
                    fail_reasons.append(f"{theme}_train=0")
                if sc.get("validation", 0) < 1:
                    fail_reasons.append(f"{theme}_validation=0")
            if combined_overlap > 0:
                fail_reasons.append(f"combined_identity_group_train_val_overlap={combined_overlap}")
            if combined_src_overlap > 0:
                fail_reasons.append(f"combined_source_train_val_overlap={combined_src_overlap}")
            if total_bdl_over > 0:
                fail_reasons.append(f"border_dl_over_003={total_bdl_over}")
            if total_bl_viol > 0:
                fail_reasons.append(f"blacklist_violations={total_bl_viol}")
            if total_c2_err > 0:
                fail_reasons.append(f"c2_validation_errors={total_c2_err}")

            floors = {
                "verdict": "PASS" if not fail_reasons else "FAIL",
                "medieval_accepted": med_acc,
                "darkfantasy_accepted": df_acc,
                "combined_splits": combined_splits,
                "combined_validation": combined_val,
                "combined_identity_group_train_val_overlap": combined_overlap,
                "combined_source_train_val_overlap": combined_src_overlap,
                "total_border_dl_over_003": total_bdl_over,
                "total_blacklist_violations": total_bl_viol,
                "total_c2_validation_errors": total_c2_err,
                "fail_reasons": fail_reasons,
            }
            report["tar_sha256"] = tar_sha256
            report["tar_bytes"] = tar_bytes
            report["final_summary"] = final_summary
            report["floors"] = floors

        report["total_seconds"] = round(time.monotonic() - started, 2)
        report["status"] = "complete" if floors["verdict"] == "PASS" else "FLOORS_NOT_MET"
        _save(output, report)
        print(
            f"[c1-remote] Stage-2 bulk status={report['status']} total_seconds={report['total_seconds']} "
            f"medieval={med_acc} darkfantasy={df_acc} combined_val={combined_val} "
            f"overlap={combined_overlap} bdl_over={total_bdl_over} fails={fail_reasons}",
            flush=True,
        )
    finally:
        stop_event.set()
        hb.join(timeout=5.0)
        _release()


if __name__ == "__main__":
    main()
