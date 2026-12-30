"""Phase 1 pilot: 20 curated exemplars/theme using TASK-17 prompts."""

import gc
import json
import os
import sys
import tarfile
import threading
import time
from collections import Counter
from pathlib import Path

os.environ.setdefault("USE_TF", "0")
os.environ.setdefault("USE_FLAX", "0")
if Path("/content/pixel16/work/c1/c1_config.json").is_file():
    sys.path.insert(0, "/content/pixel16")
    os.environ.setdefault("C1_INPUT_ROOT", "/content/m6")

import numpy as np
from PIL import Image, ImageOps

from ml.forge import ROOT, device_config, mannequin, validate_generation_plan
from ml.gen_pairs import PALETTES, DINOv2IdentityFloor
from ml.preflight import job_inputs
from ml.prepare_smoke_sources import canny_edges
from ml.remote_weights import ensure_job_weights, read_teacher
from ml.teachers import load_teacher, sha256_file
from ml.themes.clearance import verify_pins
from ml.themes.exemplars import curate, face_counter, template
from ml.themes.style import GRIDS, prompt_for, snap, training_canvas

TARGET = 20
MAX_RAW = 40
ROLES = (
    "scout",
    "smith",
    "ranger",
    "scholar",
    "mage",
    "healer",
    "merchant",
    "knight",
    "pilot",
    "archer",
)
PILOT_ROOT = Path("/content/m6/c1/pilot")
BUNDLE_PATH = Path("/content/m6/c1/pilot_bundle.tar")
THEMES = ("medieval", "darkfantasy")


def _generate_theme(theme, cfg, teacher, identity, paths, output, seed, stop_at):
    plan = validate_generation_plan(
        theme, template(theme), ROOT / "lora" / f"{theme}.json"
    )
    source = mannequin(plan)
    bust = mannequin(plan, bust=True)
    controls = [(source, canny_edges(source), "body"), (bust, canny_edges(bust), "bust")]

    output.mkdir(parents=True, exist_ok=True)
    raw = output / "raw"
    raw.mkdir(exist_ok=True)

    rows: list[dict] = []
    rejected: dict[str, str] = {}
    features: list[np.ndarray] = []
    prompts_seen: list[str] = []
    sheet = Image.new("RGB", (800, 640), "#ded8cc")
    generated = 0
    saved_raw = 0
    budget_hit = False
    started = time.monotonic()

    with face_counter(paths) as face_count:
        try:
            for index in range(MAX_RAW):
                if len(rows) >= TARGET:
                    break
                if time.monotonic() >= stop_at:
                    budget_hit = True
                    break
                n = seed + index
                role = ROLES[index % len(ROLES)]
                pose, edges, kind = controls[index % len(controls)]
                prompt = prompt_for(theme, role, kind)
                if prompt not in prompts_seen:
                    prompts_seen.append(prompt)
                frame = teacher.generate(pose, edges, prompt=prompt, seed=n)
                generated += 1
                if saved_raw < 4:
                    frame.save(raw / f"{n}.png")
                    saved_raw += 1
                try:
                    stats: dict = {}
                    sprite = curate(frame, theme, kind, stats)
                    if face_count(sprite) > 1:
                        raise ValueError("multi_figure_only_if_uncleanable")
                    crop = sprite.crop(sprite.getbbox())
                    feature = identity.embedding(crop).detach().cpu().numpy().ravel()
                    if not np.isfinite(feature).all() or not np.isclose(
                        np.linalg.norm(feature), 1.0, atol=0.001
                    ):
                        raise ValueError("invalid embedding")
                    similarity = max((float(f @ feature) for f in features), default=0.0)
                    if similarity > 0.92:
                        raise ValueError("duplicate")
                    native = snap(sprite, kind)
                    canvas = training_canvas(native, theme)
                except ValueError as exc:
                    rejected[str(n)] = str(exc)
                    print(
                        f"[pilot] {theme} {index + 1}/{MAX_RAW} REJECT seed={n} reason={exc}",
                        flush=True,
                    )
                    continue

                features.append(feature)
                name = f"{theme}-{index:03d}"
                path = output / f"{name}.png"
                canvas.save(path)
                tile = ImageOps.pad(canvas, (160, 160), method=Image.Resampling.NEAREST)
                sheet.paste(tile, (len(rows) % 5 * 160, len(rows) // 5 * 160))
                rows.append(
                    {
                        "id": name,
                        "file": path.name,
                        "sha256": sha256_file(path),
                        "theme_id": theme,
                        "seed": n,
                        "role": role,
                        "caption": prompt,
                        "kind": kind,
                        "native_grid": list(GRIDS[kind]),
                        **stats,
                        "max_cosine": similarity,
                    }
                )
                print(
                    f"[pilot] {theme} {index + 1}/{MAX_RAW} ACCEPT {name} ({len(rows)}/{TARGET})",
                    flush=True,
                )
        finally:
            stop_reason = (
                "target"
                if len(rows) >= TARGET
                else ("budget" if budget_hit else "max_raw")
            )
            census = {
                "generated": generated,
                "curated": len(rows),
                "target": TARGET,
                "stop_reason": stop_reason,
                "rejected": dict(Counter(rejected.values())),
                "seconds": round(time.monotonic() - started, 2),
                "sample_prompts": prompts_seen[:4],
            }
            (output / "rejects.json").write_text(json.dumps(census, indent=2))
            sheet.save(output / f"exemplar_contact_{theme}.png")
            (output / "manifest.json").write_text(
                json.dumps(
                    {
                        "pilot": True,
                        "theme": theme,
                        "template_sha256": sha256_file(template(theme)),
                        "teacher": teacher.provenance,
                        "raw": generated,
                        "sprites": rows,
                        "rejected": rejected,
                    },
                    indent=2,
                )
            )
    return census


def _write_bundle():
    BUNDLE_PATH.parent.mkdir(parents=True, exist_ok=True)
    with tarfile.open(BUNDLE_PATH, "w:") as archive:
        for item in sorted(PILOT_ROOT.rglob("*")):
            if item.is_file():
                archive.add(item, arcname=str(item.relative_to(PILOT_ROOT)))


def main():
    import torch

    hardware = os.environ["C1_HARDWARE"]
    if (
        hardware not in ("L4", "T4")
        or not torch.cuda.is_available()
        or hardware not in torch.cuda.get_device_name(0)
    ):
        raise RuntimeError(f"expected allocated {hardware} CUDA runtime")

    started = time.monotonic()
    budget = float(os.environ["PILOT_BUDGET_S"])
    deadline = started + budget
    stop_event = threading.Event()

    def heartbeat():
        while not stop_event.wait(60.0):
            elapsed = int(time.monotonic() - started)
            parts = []
            for theme in THEMES:
                tdir = PILOT_ROOT / theme
                cur_n = len(list(tdir.glob(f"{theme}-*.png"))) if tdir.is_dir() else 0
                raw_n = (
                    len(list((tdir / "raw").glob("*.png")))
                    if (tdir / "raw").is_dir()
                    else 0
                )
                parts.append(f"{theme}:cur={cur_n}/{TARGET},raw_saved={raw_n}")
            print(f"[pilot-heartbeat] elapsed={elapsed}s {' '.join(parts)}", flush=True)

    thread = threading.Thread(target=heartbeat, daemon=True)
    thread.start()

    report: dict = {
        "phase": "C1-retrain-pilot",
        "hardware": hardware,
        "budget_s": budget,
        "target_per_theme": TARGET,
        "max_raw_per_theme": MAX_RAW,
        "stages": {},
        "themes": {},
        "status": "running",
    }
    try:
        PILOT_ROOT.mkdir(parents=True, exist_ok=True)
        cfg, root = job_inputs(Path("/content/pixel16/work/c1/c1_config.json"))
        t0 = time.monotonic()
        ensure_job_weights(cfg, root)
        paths = verify_pins(root / cfg["recipe_root"])
        config, troot = read_teacher(cfg, root)
        config.update(
            **device_config(hardware), strength=1.0, adapter_conditioning_scale=0.8
        )
        report["stages"]["weights_s"] = round(time.monotonic() - t0, 2)

        t1 = time.monotonic()
        identity = DINOv2IdentityFloor(
            root / cfg["dinov2_bundle"], root / cfg["dinov2_manifest"], "cuda"
        )
        teacher = load_teacher(config, troot)
        report["stages"]["load_models_s"] = round(time.monotonic() - t1, 2)

        themes = list(PALETTES)
        for i, theme in enumerate(themes):
            stop_at = time.monotonic() + (deadline - time.monotonic()) / (
                len(themes) - i
            )
            print(
                f"[pilot] starting theme={theme} remaining_s={round(deadline - time.monotonic(), 1)}",
                flush=True,
            )
            census = _generate_theme(
                theme,
                cfg,
                teacher,
                identity,
                paths,
                PILOT_ROOT / theme,
                cfg["seed"],
                stop_at,
            )
            report["themes"][theme] = census
            (PILOT_ROOT / "pilot_report.json").write_text(json.dumps(report, indent=2))
            print(f"[pilot] finished theme={theme}: {json.dumps(census)}", flush=True)

        del teacher, identity
        gc.collect()
        torch.cuda.empty_cache()

        report["total_seconds"] = round(time.monotonic() - started, 2)
        report["status"] = "complete"
    except BaseException as exc:
        report["status"] = "failed"
        report["error"] = f"{type(exc).__name__}: {exc}"
        report["total_seconds"] = round(time.monotonic() - started, 2)
        raise
    finally:
        stop_event.set()
        thread.join(timeout=5.0)
        PILOT_ROOT.mkdir(parents=True, exist_ok=True)
        (PILOT_ROOT / "pilot_report.json").write_text(json.dumps(report, indent=2))
        _write_bundle()
        print(
            f"[pilot] bundle={BUNDLE_PATH} bytes={BUNDLE_PATH.stat().st_size} status={report['status']}",
            flush=True,
        )


if __name__ == "__main__":
    main()
