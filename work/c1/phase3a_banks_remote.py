"""Phase 3a: full C1 exemplar banks (medieval raw=160, darkfantasy raw=130).

Outputs the exact ml/c1_job.py directory layout and report.json schema so
ml/c1_artifacts.py, work/c1/bank_audit_swap.py, and future Phase 3b
C1_RESUME_DIR work unmodified. No LoRA training or pair generation.
"""

import gc
import json
import os
import sys
import threading
import time
from contextlib import contextmanager
from pathlib import Path

os.environ.setdefault("USE_TF", "0")
os.environ.setdefault("USE_FLAX", "0")
os.environ["C1_STAGES"] = "exemplars"
if Path("/content/pixel16/work/c1/c1_config.json").is_file():
    sys.path.insert(0, "/content/pixel16")
    os.environ.setdefault("C1_INPUT_ROOT", "/content/m6")

from ml.c1_artifacts import artifact_names, pack_bank
from ml.c1_scope import profile
from ml.forge import device_config, exemplar_batch
from ml.gen_pairs import DINOv2IdentityFloor
from ml.preflight import job_inputs
from ml.remote_weights import ensure_job_weights, read_teacher
from ml.teachers import load_teacher
from ml.themes.clearance import verify_pins
from ml.themes.exemplars import training_rows

DEFAULT_RAW = {"medieval": 160, "darkfantasy": 130}
THEMES = ("medieval", "darkfantasy")
EST_S_PER_FRAME = 10.7


def _save(output: Path, report: dict) -> None:
    report["artifacts"] = [
        name for name in artifact_names(report) if (output / name).is_file()
    ]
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
    print(f"[phase3a] starting {name}", flush=True)
    try:
        yield
    except BaseException as exc:
        report["status"] = entry["status"] = "failed"
        entry["error"] = f"{type(exc).__name__}: {exc}"
        raise
    else:
        entry["status"] = "complete"
    finally:
        entry["seconds"] = round(time.monotonic() - start, 2)
        _save(output, report)
        print(f"[phase3a] {json.dumps(entry)}", flush=True)


class BudgetedTeacher:
    """Wrap teacher.generate() with deadline guard and CU projection logs."""

    def __init__(
        self,
        inner,
        *,
        deadline: float,
        script_started: float,
        gpu_elapsed_base: float,
        rate: float,
        cu_cap: float,
        reserve_s: float,
        total_raw: int,
    ) -> None:
        self._inner = inner
        self.provenance = inner.provenance
        self.deadline = deadline
        self.script_started = script_started
        self.gpu_elapsed_base = gpu_elapsed_base
        self.rate = rate
        self.cu_cap = cu_cap
        self.reserve_s = reserve_s
        self.total_raw = total_raw
        self.frames_done = 0
        self.gen_seconds = 0.0

    @property
    def avg_s_per_frame(self) -> float:
        if self.frames_done <= 0:
            return EST_S_PER_FRAME
        return self.gen_seconds / self.frames_done

    def projected_total_cu(self, remaining_frames: int, s_per_frame: float | None = None) -> float:
        elapsed = self.gpu_elapsed_base + (time.monotonic() - self.script_started)
        est_s = self.avg_s_per_frame if s_per_frame is None else s_per_frame
        total_s = elapsed + remaining_frames * est_s + self.reserve_s
        return (total_s / 3600.0) * self.rate

    def generate(self, source, control, *, prompt: str, seed: int):
        now = time.monotonic()
        if now >= self.deadline:
            raise TimeoutError("PHASE3A_BUDGET_S reached before next generation")
        t0 = time.monotonic()
        frame = self._inner.generate(source, control, prompt=prompt, seed=seed)
        self.gen_seconds += time.monotonic() - t0
        self.frames_done += 1
        if self.frames_done % 10 == 0 or self.frames_done == self.total_raw:
            remaining = max(0, self.total_raw - self.frames_done)
            proj_cu = self.projected_total_cu(remaining)
            print(
                f"[phase3a-proj] done={self.frames_done}/{self.total_raw} "
                f"avg_s={self.avg_s_per_frame:.2f} rem={remaining} "
                f"proj_cu={proj_cu:.2f}/{self.cu_cap:.2f}",
                flush=True,
            )
        return frame


def main() -> None:
    import torch

    hardware = os.environ["C1_HARDWARE"]
    if (
        hardware not in ("L4", "T4")
        or not torch.cuda.is_available()
        or hardware not in torch.cuda.get_device_name(0)
    ):
        raise RuntimeError(f"expected allocated {hardware} CUDA runtime")

    budget_s = float(os.environ["PHASE3A_BUDGET_S"])
    rate = float(os.environ["PHASE3A_RATE"])
    cu_cap = float(os.environ["PHASE3A_CU_CAP"])
    gpu_elapsed_base = float(os.environ["PHASE3A_GPU_ELAPSED_S"])
    reserve_s = float(os.environ["PHASE3A_RESERVE_S"])
    raw_limits = {
        "medieval": int(os.environ.get("C1_RAW_MEDIEVAL", str(DEFAULT_RAW["medieval"]))),
        "darkfantasy": int(os.environ.get("C1_RAW_DARKFANTASY", str(DEFAULT_RAW["darkfantasy"]))),
    }
    total_raw = sum(raw_limits.values())

    started = time.monotonic()
    deadline = started + budget_s
    cfg, root = job_inputs(Path("/content/pixel16/work/c1/c1_config.json"))
    if cfg.get("phase") != "C1":
        raise ValueError("C1 config required")
    output = root / cfg["output"]
    if output.exists():
        raise FileExistsError(f"choose a new output directory: {output}")
    output.mkdir(parents=True)

    stop_event = threading.Event()

    def heartbeat() -> None:
        while not stop_event.wait(60.0):
            elapsed = int(time.monotonic() - started)
            parts = []
            for theme in THEMES:
                tdir = output / theme
                raw_n = len(list((tdir / "raw").glob("*.png"))) if (tdir / "raw").is_dir() else 0
                png_n = len(list(tdir.glob(f"{theme}-*.png"))) if tdir.is_dir() else 0
                parts.append(f"{theme}:raw={raw_n}/{raw_limits[theme]},png={png_n}")
            print(f"[phase3a-heartbeat] elapsed={elapsed}s {' '.join(parts)}", flush=True)

    thread = threading.Thread(target=heartbeat, daemon=True)
    thread.start()

    report: dict = {
        "phase": "C1-phase3a-banks",
        "hardware": hardware,
        "scope": {
            **profile(),
            "C1_RAW_MEDIEVAL": raw_limits["medieval"],
            "C1_RAW_DARKFANTASY": raw_limits["darkfantasy"],
        },
        "budget_s": budget_s,
        "cu_cap": cu_cap,
        "rate_cu_hr": rate,
        "gpu_elapsed_base_s": gpu_elapsed_base,
        "reserve_s": reserve_s,
        "stages": [],
        "status": "running",
    }
    _save(output, report)

    teacher = None
    identity = None
    budgeted = None
    try:
        with _stage(output, report, "weights"):
            ensure_job_weights(cfg, root)
            paths = verify_pins(root / cfg["recipe_root"])
            config, troot = read_teacher(cfg, root)
            config.update(
                **device_config(hardware), strength=1.0, adapter_conditioning_scale=0.8
            )

        with _stage(output, report, "1/3 load exemplar models"):
            identity = DINOv2IdentityFloor(
                root / cfg["dinov2_bundle"], root / cfg["dinov2_manifest"], "cuda"
            )
            teacher = load_teacher(config, troot)
            budgeted = BudgetedTeacher(
                teacher,
                deadline=deadline,
                script_started=started,
                gpu_elapsed_base=gpu_elapsed_base,
                rate=rate,
                cu_cap=cu_cap,
                reserve_s=reserve_s,
                total_raw=total_raw,
            )

        pre_proj = budgeted.projected_total_cu(total_raw, s_per_frame=EST_S_PER_FRAME)
        print(
            f"[phase3a] pre-gen projection: total_raw={total_raw} est_s={EST_S_PER_FRAME} "
            f"proj_cu={pre_proj:.2f}/{cu_cap:.2f}",
            flush=True,
        )
        report["pre_gen_projected_cu"] = round(pre_proj, 4)
        _save(output, report)
        if pre_proj > cu_cap:
            raise RuntimeError(
                f"projected spend {pre_proj:.2f} CU exceeds hard cap {cu_cap:.2f} CU"
            )

        for idx, theme in enumerate(THEMES):
            raw_limit = raw_limits[theme]
            if idx > 0:
                between_proj = budgeted.projected_total_cu(raw_limit)
                print(
                    f"[phase3a] before {theme}: avg_s={budgeted.avg_s_per_frame:.2f} "
                    f"raw_limit={raw_limit} proj_cu={between_proj:.2f}/{cu_cap:.2f}",
                    flush=True,
                )
                report[f"pre_{theme}_projected_cu"] = round(between_proj, 4)
                _save(output, report)
                if between_proj > cu_cap + 0.08:
                    raise RuntimeError(
                        f"between-theme projection {between_proj:.2f} CU exceeds cap "
                        f"{cu_cap + 0.08:.2f} CU before {theme}; preserving prior bank"
                    )

            os.environ["C1_RAW_PER_THEME"] = str(raw_limit)
            with _stage(output, report, f"1/3 {theme} exemplars"):
                directory = output / theme
                report[theme] = {"raw_limit": raw_limit}
                try:
                    bank = exemplar_batch(
                        theme, budgeted, identity, paths, directory, cfg["seed"]
                    )
                finally:
                    census_path = directory / "rejects.json"
                    if census_path.is_file():
                        report[theme]["census"] = json.loads(census_path.read_text())
                    report[theme]["raw_samples"] = [
                        p.name for p in sorted((directory / "raw").glob("*.png"))[:3]
                    ]
                rows = training_rows(bank)
                if (
                    any(row["theme_id"] != theme for row in rows)
                    or not (bank.parent / f"exemplar_contact_{theme}.png").is_file()
                ):
                    raise ValueError(f"{theme} exemplar output incomplete")
                pack_bank(bank, rows)
                bank_meta = json.loads(bank.read_text())
                reserves_n = len(bank_meta.get("reserves", []))
                report[theme]["curated"] = len(rows)
                report[theme]["reserves"] = reserves_n
                print(
                    f"[phase3a] finished {theme}: curated={len(rows)} reserves={reserves_n} "
                    f"census={json.dumps(report[theme].get('census', {}))}",
                    flush=True,
                )

        report["status"] = "complete"
    except BaseException as exc:
        report["status"] = "failed"
        report["error"] = f"{type(exc).__name__}: {exc}"
        raise
    finally:
        stop_event.set()
        thread.join(timeout=5.0)
        if budgeted is not None:
            report["frames_done"] = budgeted.frames_done
            report["gen_seconds"] = round(budgeted.gen_seconds, 2)
            report["avg_s_per_frame"] = round(budgeted.avg_s_per_frame, 3)
        del budgeted, teacher, identity
        gc.collect()
        torch.cuda.empty_cache()
        report["total_seconds"] = round(time.monotonic() - started, 2)
        _save(output, report)
        print(
            f"[phase3a] done status={report['status']} total_s={report['total_seconds']} "
            f"artifacts={len(report.get('artifacts', []))}",
            flush=True,
        )


if __name__ == "__main__":
    main()
