"""Remote Colab worker for C1 Phase 3d SDEdit teacher probe (10 pairs/theme, seeds=1).

Routes ml.gen_pairs.generate_pairs through the B13-proven SDEdit teacher path
with optional hero LoRA adapters attached at adapter_weights=0.45, without
modifying ml/ or engine/.
"""

from __future__ import annotations

import gc
import json
import os
import sys
import threading
import time
import traceback
from contextlib import contextmanager
from pathlib import Path

import numpy as np
from PIL import Image

os.environ["C1_LORA_STEPS"] = "600"
os.environ.setdefault("USE_TF", "0")
os.environ.setdefault("USE_FLAX", "0")

if Path("/content/pixel16/work/c1/c1_config.json").is_file():
    sys.path.insert(0, "/content/pixel16")
    os.environ.setdefault("C1_INPUT_ROOT", "/content/m6")

from ml.c1_artifacts import restore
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
from ml.teachers import load_teacher, sha256_file, verify_artifact_manifest
from ml.themes.exemplars import training_rows
from ml.themes.identity import border_delta
from ml.themes.train_lora import recipe

TEACHER_PATH = "sdedit"
SDEDIT_STRENGTH = float(os.environ.get("SDEDIT_STRENGTH", "0.40"))
ADAPTER_CONDITIONING_SCALE = float(os.environ.get("ADAPTER_CONDITIONING_SCALE", "0.80"))
LORA_ADAPTER_WEIGHTS = float(os.environ.get("LORA_ADAPTER_WEIGHTS", "0.45"))
IDENTITY_FLOOR = float(os.environ.get("SDEDIT_IDENTITY_FLOOR", "0.72"))
MAX_PAIRS = int(os.environ.get("PROBE_MAX_PAIRS", "10"))
MAX_ATTEMPTS = int(os.environ.get("PROBE_MAX_ATTEMPTS", "30"))
MAX_SECONDS_PER_THEME = float(os.environ.get("PROBE_MAX_SECONDS_PER_THEME", "900.0"))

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


def _release() -> None:
    import torch

    gc.collect()
    if torch.cuda.is_available():
        torch.cuda.empty_cache()


def _save(output: Path, report: dict) -> None:
    candidates = ("medieval_probe.tar", "darkfantasy_probe.tar")
    report["artifacts"] = [name for name in candidates if (output / name).is_file()]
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
    from engine.color import oklab

    rgb = np.asarray(image.convert("RGB"), dtype=np.float64) / 255.0
    return float(border_delta(oklab(rgb)[..., 0]))


def _index_controls(manifest_path: Path, limit: int) -> dict[str, Path]:
    """Map source pixel_hash -> precomputed Canny control_image path."""
    root = manifest_path.resolve().parent
    index: dict[str, Path] = {}
    count = 0
    for line in manifest_path.read_text().splitlines():
        if not line.strip():
            continue
        row = json.loads(line)
        if row.get("preset") != "avatar" or row.get("source_kind") != "photo":
            continue
        img_path = _resolve_asset(root, str(row["image"]))
        ctrl_path = _resolve_asset(root, str(row["control_image"]))
        index[pixel_hash(_load_rgba(img_path))] = ctrl_path
        count += 1
        if count >= limit:
            break
    return index


def _verify_and_attach_lora(
    teacher,
    theme: str,
    lora: Path,
    lora_weight: float,
    *,
    device: str = "cuda",
) -> dict:
    import torch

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
        f"[sdedit-probe] attached theme={theme} lora={evidence['sha256'][:12]}... "
        f"weight={lora_weight} strength={teacher.strength} "
        f"adapter_scale={teacher.adapter_conditioning_scale} "
        f"unet={pipe.unet.dtype} vae={pipe.vae.dtype} active={active}",
        flush=True,
    )
    return evidence


class SDEditThemedTeacher:
    """Adapter exposing the SDEdit teacher path to ml.gen_pairs.generate_pairs."""

    adapter_kind = "canny"
    seeds_per_attempt = 1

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

    def generate_audited(self, source: Image.Image, stage: str, seed: int, deadline, **debug):
        del stage, debug
        if deadline is not None and time.monotonic() >= deadline:
            raise TimeoutError("pair time cap reached")
        attempt_idx = len(self.attempt_log) + 1
        self._counters[self.theme]["att"] = attempt_idx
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
            record = {
                "attempt": attempt_idx,
                "seed": seed,
                "status": "identity_rejected",
                "error": "teacher_geometry_mismatch",
                "seconds": elapsed,
                "control_source": ctrl_src,
            }
            self.attempt_log.append(record)
            print(
                f"[sdedit-probe] theme={self.theme} att={attempt_idx} seed={seed} "
                f"status=reject err=teacher_geometry_mismatch s={elapsed:.2f}",
                flush=True,
            )
            raise IdentityRejected(f"teacher_geometry_mismatch: {teacher_result.size} != {source.size}")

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
            print(
                f"[sdedit-probe] theme={self.theme} att={attempt_idx} seed={seed} "
                f"status=reject err=dinov2_identity s={elapsed:.2f} cos={cos:.4f} "
                f"S={s_mean:.3f} border={b_dl:.4f}",
                flush=True,
            )
            raise IdentityRejected(f"dinov2_identity cosine {cos:.4f} < {self._identity_floor:.2f}")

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
        print(
            f"[sdedit-probe] theme={self.theme} att={attempt_idx} seed={seed} "
            f"status=ok s={elapsed:.2f} cos={cos:.4f} S={s_mean:.3f} border={b_dl:.4f} ctrl={ctrl_src}",
            flush=True,
        )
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
        return teacher_result, audit_report


def main() -> None:
    import torch

    hardware = os.environ["C1_HARDWARE"]
    budget_s = float(os.environ.get("PROBE_BUDGET_S", "560.0"))
    started = time.monotonic()
    print(
        f"[c1-remote] hardware={hardware} teacher_path={TEACHER_PATH} probe starting "
        f"(strength={SDEDIT_STRENGTH} adapter_scale={ADAPTER_CONDITIONING_SCALE} "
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

    try:
        cfg, root = job_inputs(Path("/content/pixel16/work/c1/c1_config.json"))
        if hardware != "T4" or not torch.cuda.is_available() or "T4" not in torch.cuda.get_device_name(0):
            raise RuntimeError(f"expected allocated T4 GPU, got {hardware}")

        output = root / cfg["output"]
        if output.exists():
            raise FileExistsError(f"output directory already exists: {output}")
        output.mkdir(parents=True)

        # Build an SDEdit-only config copy so ensure_job_weights fetches the minimal
        # SDXL base manifest (no 5.13 GB base UNet, no OpenCLIP/IP-Adapter/IS-Net).
        sdedit_cfg = {k: v for k, v in cfg.items() if k != "recipe_root"}
        sdedit_cfg["phase"] = "C1-sdedit-probe"

        report: dict = {
            "phase": "C1-phase3d-sdedit-probe",
            "teacher_path": TEACHER_PATH,
            "sdedit_strength": SDEDIT_STRENGTH,
            "adapter_conditioning_scale": ADAPTER_CONDITIONING_SCALE,
            "lora_adapter_weights": LORA_ADAPTER_WEIGHTS,
            "identity_floor": IDENTITY_FLOOR,
            "hardware": hardware,
            "seeds_per_attempt": 1,
            "max_pairs_per_theme": MAX_PAIRS,
            "max_attempts_per_theme": MAX_ATTEMPTS,
            "max_seconds_per_theme": MAX_SECONDS_PER_THEME,
            "probe_budget_s": budget_s,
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

        with _stage(output, report, "index_controls"):
            controls = _index_controls(root / cfg["source_manifest"], max(60, MAX_ATTEMPTS * 2))
            report["indexed_controls"] = len(controls)
            print(f"[sdedit-probe] indexed {len(controls)} precomputed Canny controls", flush=True)

        with _stage(output, report, "load_identity"):
            identity = DINOv2IdentityFloor(
                root / cfg["dinov2_bundle"], root / cfg["dinov2_manifest"], "cuda"
            )

        for idx, theme in enumerate(PALETTES):
            remaining_themes = len(PALETTES) - idx
            elapsed_total = time.monotonic() - started
            budget_left = budget_s - elapsed_total
            reserve_other = 150.0 * (remaining_themes - 1) if remaining_themes > 1 else 0.0
            theme_max_s = min(
                MAX_SECONDS_PER_THEME,
                max(60.0, budget_left - 20.0 - reserve_other),
            )
            with _stage(output, report, f"{theme}_probe"):
                report.setdefault(theme, {})
                teacher = load_teacher(config, troot, defer_placement=True)
                lora = output / theme / "lora" / f"{theme}.safetensors"
                lora_evidence = _verify_and_attach_lora(
                    teacher, theme, lora, LORA_ADAPTER_WEIGHTS, device="cuda"
                )
                adapter = SDEditThemedTeacher(
                    teacher,
                    theme,
                    lora_evidence,
                    identity,
                    controls,
                    counters,
                    prompt=THEME_SDEDIT_PROMPTS[theme],
                    strength=SDEDIT_STRENGTH,
                    adapter_conditioning_scale=ADAPTER_CONDITIONING_SCALE,
                    lora_adapter_weights=LORA_ADAPTER_WEIGHTS,
                    identity_floor=IDENTITY_FLOOR,
                )
                archive = output / f"{theme}_probe.tar"
                t_theme = time.monotonic()
                try:
                    pairs = generate_pairs(
                        root / cfg["source_manifest"],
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
                        max_pairs=MAX_PAIRS,
                        max_attempts=MAX_ATTEMPTS,
                        max_seconds=theme_max_s,
                    )
                except ValueError as exc:
                    if "accepted 0 pairs" not in str(exc):
                        raise
                    pairs = {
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
                        "elapsed_seconds": round(time.monotonic() - t_theme, 3),
                        "output": str(archive),
                    }
                report[theme]["theme_max_seconds"] = round(theme_max_s, 1)
                report[theme]["prompt"] = THEME_SDEDIT_PROMPTS[theme]
                report[theme]["pairs"] = pairs
                report[theme]["attempt_log"] = adapter.attempt_log
                del adapter, teacher
                _release()

        report["total_seconds"] = round(time.monotonic() - started, 2)
        report["status"] = "complete"
        _save(output, report)
        print(f"[c1-remote] probe complete total_seconds={report['total_seconds']}", flush=True)
    finally:
        stop_event.set()
        hb.join(timeout=5.0)
        _release()


if __name__ == "__main__":
    main()
