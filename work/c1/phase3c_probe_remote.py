"""Remote Colab worker for C1 Phase 3c-PROBE: 10 themed pairs/theme, seeds=1.

Invokes ml.gen_pairs.generate_pairs directly (bypassing c1_job scope clamps)
with min_pairs=1, max_pairs=10, max_attempts=30, max_seconds<=900 per theme.
"""

from __future__ import annotations

import ast
import gc
import json
import os
import shutil
import sys
import threading
import time
import traceback
from contextlib import contextmanager
from pathlib import Path

os.environ["C1_LORA_STEPS"] = "600"
os.environ.setdefault("USE_TF", "0")
os.environ.setdefault("USE_FLAX", "0")

if Path("/content/pixel16/work/c1/c1_config.json").is_file():
    sys.path.insert(0, "/content/pixel16")
    os.environ.setdefault("C1_INPUT_ROOT", "/content/m6")

from ml.c1_artifacts import restore
from ml.forge import device_config, mannequin
from ml.gen_pairs import PALETTES, DINOv2IdentityFloor, IdentityRejected, generate_pairs
from ml.pair_canary import InfraError, canary
from ml.preflight import job_inputs
from ml.remote_weights import ensure_job_weights, read_teacher
from ml.teachers import load_teacher
from ml.themes.clearance import verify_pins
from ml.themes.exemplars import template
from ml.themes.pair_teacher import PairTeacher

OUTPUT = Path("/content/m6/c1")
MAX_PAIRS = int(os.environ.get("PROBE_MAX_PAIRS", "10"))
MAX_ATTEMPTS = int(os.environ.get("PROBE_MAX_ATTEMPTS", "30"))
MAX_SECONDS_PER_THEME = float(os.environ.get("PROBE_MAX_SECONDS_PER_THEME", "900.0"))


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


def _parse_failed_attempts(exc_text: str) -> list[dict]:
    marker = "failed all seeds: "
    idx = exc_text.find(marker)
    if idx < 0:
        return [{"error": exc_text}]
    try:
        parsed = ast.literal_eval(exc_text[idx + len(marker) :])
        if isinstance(parsed, list):
            return [item for item in parsed if isinstance(item, dict)]
    except (ValueError, SyntaxError):
        pass
    return [{"error": exc_text}]


class ProbeAuditProxy:
    """Thin wrapper around PairTeacher that records per-attempt audit telemetry."""

    def __init__(self, wrapped: PairTeacher, theme: str, counters: dict) -> None:
        self._wrapped = wrapped
        self.adapter_kind = wrapped.adapter_kind
        self.theme = wrapped.theme
        self.seeds_per_attempt = wrapped.seeds_per_attempt
        self.provenance = wrapped.provenance
        self._theme = theme
        self._counters = counters
        self.attempt_log: list[dict] = []

    def generate_audited(self, source, stage: str, seed: int, deadline, **debug):
        attempt_idx = len(self.attempt_log) + 1
        self._counters[self._theme]["att"] = attempt_idx
        t0 = time.monotonic()
        try:
            sprite, report = self._wrapped.generate_audited(source, stage, seed, deadline, **debug)
        except TimeoutError:
            self.attempt_log.append(
                {
                    "attempt": attempt_idx,
                    "seed": seed,
                    "status": "timeout",
                    "seconds": round(time.monotonic() - t0, 2),
                }
            )
            print(
                f"[probe] theme={self._theme} att={attempt_idx} seed={seed} status=timeout "
                f"s={time.monotonic() - t0:.2f}",
                flush=True,
            )
            raise
        except IdentityRejected as exc:
            parsed = _parse_failed_attempts(str(exc))
            detail = parsed[0] if parsed else {"error": str(exc)}
            elapsed = round(time.monotonic() - t0, 2)
            record = {
                "attempt": attempt_idx,
                "seed": seed,
                "status": "identity_rejected",
                "seconds": elapsed,
                "error": detail.get("error"),
                "cosine": detail.get("cosine"),
                "border_dL": detail.get("border_dL"),
                "median_dL": detail.get("median_dL"),
                "purge_fraction": detail.get("purge_fraction"),
            }
            self.attempt_log.append(record)
            print(
                f"[probe] theme={self._theme} att={attempt_idx} seed={seed} status=reject "
                f"s={elapsed:.2f} err={record['error']} cos={record['cosine']} "
                f"pf={record['purge_fraction']} border={record['border_dL']}",
                flush=True,
            )
            raise
        else:
            elapsed = round(time.monotonic() - t0, 2)
            chosen_info = next(
                (a for a in report.get("attempts", []) if a.get("seed") == report.get("chosen")),
                {},
            )
            self._counters[self._theme]["acc"] += 1
            record = {
                "attempt": attempt_idx,
                "seed": report.get("chosen", seed),
                "status": "accepted_by_teacher",
                "seconds": elapsed,
                "cosine": chosen_info.get("cosine"),
                "border_dL": chosen_info.get("border_dL"),
                "median_dL": chosen_info.get("median_dL"),
                "purge_fraction": chosen_info.get("purge_fraction"),
            }
            self.attempt_log.append(record)
            print(
                f"[probe] theme={self._theme} att={attempt_idx} seed={record['seed']} status=ok "
                f"s={elapsed:.2f} cos={record['cosine']} pf={record['purge_fraction']} "
                f"border={record['border_dL']}",
                flush=True,
            )
            return sprite, report


def main() -> None:
    import torch

    hardware = os.environ["C1_HARDWARE"]
    budget_s = float(os.environ.get("PROBE_BUDGET_S", "960.0"))
    started = time.monotonic()
    print(
        f"[c1-remote] hardware={hardware} probe starting (budget_s={budget_s:.0f}s)...",
        flush=True,
    )

    counters = {t: {"att": 0, "acc": 0} for t in PALETTES}
    stop_event = threading.Event()

    def heartbeat() -> None:
        while not stop_event.wait(60.0):
            elapsed = int(time.monotonic() - started)
            parts = [
                f"{t}:att={counters[t]['att']},acc={counters[t]['acc']}"
                for t in PALETTES
            ]
            print(f"[c1-heartbeat] elapsed={elapsed}s {' '.join(parts)}", flush=True)

    hb = threading.Thread(target=heartbeat, daemon=True)
    hb.start()
    debug_dir = None

    try:
        cfg, root = job_inputs(Path("/content/pixel16/work/c1/c1_config.json"))
        if hardware != "T4" or not torch.cuda.is_available() or "T4" not in torch.cuda.get_device_name(0):
            raise RuntimeError(f"expected allocated T4 GPU, got {hardware}")

        output = root / cfg["output"]
        if output.exists():
            raise FileExistsError(f"output directory already exists: {output}")
        output.mkdir(parents=True)
        if os.environ.get("PROBE_DEBUG") == "1":
            debug_dir = output / "NOT_FOR_TRAINING"

        report: dict = {
            "phase": "C1-phase3c-probe",
            "hardware": hardware,
            "seeds_per_attempt": 1,
            "max_pairs_per_theme": MAX_PAIRS,
            "max_attempts_per_theme": MAX_ATTEMPTS,
            "max_seconds_per_theme": MAX_SECONDS_PER_THEME,
            "probe_budget_s": budget_s,
            "probe_debug": os.environ.get("PROBE_DEBUG") == "1",
            "stages": [],
        }

        with _stage(output, report, "resume"):
            restore(root / "resume", output, ("pairs",))

        with _stage(output, report, "weights"):
            ensure_job_weights(cfg, root)
            paths = verify_pins(root / cfg["recipe_root"])
            config, troot = read_teacher(cfg, root)
            config.update(
                **device_config(hardware),
                strength=1.0,
                adapter_conditioning_scale=0.8,
            )

        with _stage(output, report, "identity_canary"):
            canary(root / cfg["source_manifest"], paths)
        with _stage(output, report, "load_identity"):
            identity = DINOv2IdentityFloor(
                root / cfg["dinov2_bundle"], root / cfg["dinov2_manifest"], "cuda"
            )

        for idx, theme in enumerate(PALETTES):
            remaining_themes = len(PALETTES) - idx
            elapsed_total = time.monotonic() - started
            budget_left = budget_s - elapsed_total
            # Reserve modest load+teardown share for any remaining theme.
            reserve_other = 180.0 * (remaining_themes - 1) if remaining_themes > 1 else 0.0
            theme_max_s = min(
                MAX_SECONDS_PER_THEME,
                max(60.0, budget_left - 25.0 - reserve_other),
            )
            with _stage(output, report, f"{theme}_probe"):
                report.setdefault(theme, {})
                teacher = load_teacher(config, troot, defer_placement=True)
                lora = output / theme / "lora" / f"{theme}.safetensors"
                adapter = PairTeacher(
                    teacher,
                    theme,
                    lora,
                    paths,
                    identity,
                    mannequin({"template": str(template(theme))}),
                    hardware,
                    seeds_per_attempt=1,
                )
                proxy = ProbeAuditProxy(adapter, theme, counters)
                archive = output / f"{theme}_probe.tar"
                t_theme = time.monotonic()
                try:
                    pairs = generate_pairs(
                        root / cfg["source_manifest"],
                        archive,
                        theme=theme,
                        teacher=proxy,
                        debug_dir=debug_dir,
                        identity_scorer=identity,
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
                        "attempts": len(proxy.attempt_log),
                        "rejected": {"identity_audit": sum(1 for a in proxy.attempt_log if a["status"] == "identity_rejected")},
                        "stop_reason": "zero_accepted",
                        "elapsed_seconds": round(time.monotonic() - t_theme, 3),
                        "output": str(archive),
                    }
                report[theme]["theme_max_seconds"] = round(theme_max_s, 1)
                report[theme]["pairs"] = pairs
                report[theme]["attempt_log"] = proxy.attempt_log
                del proxy, adapter, teacher
                _release()

        report["total_seconds"] = round(time.monotonic() - started, 2)
        report["status"] = "complete"
        _save(output, report)
        print(f"[c1-remote] probe complete total_seconds={report['total_seconds']}", flush=True)
    finally:
        stop_event.set()
        hb.join(timeout=5.0)
        _release()
        if debug_dir is not None and debug_dir.is_dir():
            archive_path = Path(shutil.make_archive(str(debug_dir), "zip", debug_dir))
            print(
                f"[c1-remote] archived {archive_path} ({archive_path.stat().st_size} B)",
                flush=True,
            )


if __name__ == "__main__":
    main()
