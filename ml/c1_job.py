"""C1 batch for an already allocated Colab runtime. Default to CPU preflight."""

import argparse
import gc
import json
import os
import sys
import time
import traceback
from contextlib import contextmanager
from pathlib import Path

if Path("/content/pixel16/ml/c1_config.json").is_file():
    sys.path.insert(0, "/content/pixel16")
    os.environ.setdefault("C1_INPUT_ROOT", "/content/m6")

from ml.c1_artifacts import artifact_names, pack_bank, restore
from ml.c1_scope import checkpoints as steps
from ml.c1_scope import profile, selected_stages
from ml.forge import device_config, exemplar_batch, mannequin
from ml.gen_pairs import PALETTES, DINOv2IdentityFloor, generate_pairs
from ml.pair_canary import InfraError, canary
from ml.preflight import job_inputs, preflight
from ml.remote_weights import ensure_job_weights, read_teacher
from ml.teachers import load_teacher
from ml.themes.clearance import verify_pins
from ml.themes.exemplars import template, training_rows
from ml.themes.pair_teacher import PairTeacher
from ml.themes.train_lora import train


def release():
    import torch

    gc.collect()
    torch.cuda.empty_cache()


def _save(output, report):
    report["artifacts"] = [
        name for name in artifact_names(report) if (output / name).is_file()
    ]
    temporary = output / "report.json.tmp"
    temporary.write_text(json.dumps(report, indent=2))
    temporary.replace(output / "report.json")


@contextmanager
def stage(output, report, name):
    """Persist the active step before expensive work, including hard kernel exits."""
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


def run(config_path, hardware):
    """Execute C1 on a preflighted, allocated runtime and return its report."""
    import torch

    cfg, root = job_inputs(config_path)
    if cfg.get("phase") != "C1":
        raise ValueError("C1 config required")
    if (
        hardware not in ("L4", "T4")
        or not torch.cuda.is_available()
        or hardware not in torch.cuda.get_device_name(0)
    ):
        raise RuntimeError(f"expected allocated {hardware} hardware")
    stages = selected_stages()
    output = root / cfg["output"]
    if output.exists():
        raise FileExistsError(f"choose a new output directory: {output}")
    output.mkdir(parents=True)
    report: dict = {"hardware": hardware, "scope": profile(), "stages": []}
    report["scope"]["seeds_per_attempt"] = cfg["seeds_per_attempt"]
    if "exemplars" not in stages:
        with stage(output, report, "resume"):
            restore(root / "resume", output, stages)
    with stage(output, report, "weights"):
        ensure_job_weights(cfg, root)
        paths = verify_pins(root / cfg["recipe_root"])
        config, troot = read_teacher(cfg, root)
        config.update(
            **device_config(hardware), strength=1.0, adapter_conditioning_scale=0.8
        )
    if "pairs" in stages:
        with stage(output, report, "identity_canary"):
            canary(root / cfg["source_manifest"], paths)
    banks = {}
    try:
        if "exemplars" in stages:
            with stage(output, report, "1/3 load exemplar models"):
                identity = DINOv2IdentityFloor(
                    root / cfg["dinov2_bundle"], root / cfg["dinov2_manifest"], "cuda"
                )
                teacher = load_teacher(config, troot)
            for theme in PALETTES:
                with stage(output, report, f"1/3 {theme} exemplars"):
                    directory = output / theme
                    report[theme] = {}
                    try:
                        bank = exemplar_batch(
                            theme, teacher, identity, paths, directory, cfg["seed"]
                        )
                    finally:
                        census = directory / "rejects.json"
                        if census.exists():
                            report[theme]["census"] = json.loads(census.read_text())
                        report[theme]["raw_samples"] = [
                            p.name
                            for p in sorted((directory / "raw").glob("*.png"))[:3]
                        ]
                    rows = training_rows(bank)
                    if (
                        any(row["theme_id"] != theme for row in rows)
                        or not (bank.parent / f"exemplar_contact_{theme}.png").is_file()
                    ):
                        raise ValueError(f"{theme} exemplar output incomplete")
                    pack_bank(bank, rows)
                    banks[theme] = bank
                    report[theme]["curated"] = len(rows)
            del teacher, identity
            release()
        else:
            banks = {theme: output / theme / "training.json" for theme in PALETTES}
        if "lora" in stages:
            for theme, bank in banks.items():
                with stage(output, report, f"2/3 {theme} LoRA"):
                    report.setdefault(theme, {})
                    checkpoints = output / theme / "lora"
                    trained = train(
                        theme,
                        bank,
                        troot / config["base_dir"],
                        troot / config["base_license_manifest"],
                        checkpoints,
                        execute=True,
                    )
                    if trained["checkpoints"] != steps():
                        raise ValueError(f"{theme} missing training checkpoints")
                    for suffix in [f"-{n}" for n in steps()] + [""]:
                        path = checkpoints / f"{theme}{suffix}.safetensors"
                        if (
                            not path.is_file()
                            or not Path(str(path) + ".license.json").is_file()
                        ):
                            raise FileNotFoundError(
                                f"incomplete checkpoint {path.name}"
                            )
                    report[theme].update(trained)
                release()
        if "pairs" in stages:
            with stage(output, report, "3/3 load identity encoder"):
                identity = DINOv2IdentityFloor(
                    root / cfg["dinov2_bundle"], root / cfg["dinov2_manifest"], "cuda"
                )
            for theme in PALETTES:
                with stage(output, report, f"3/3 {theme} pairs"):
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
                        seeds_per_attempt=cfg["seeds_per_attempt"],
                    )
                    archive = output / f"{theme}.tar"
                    pairs = generate_pairs(
                        root / cfg["source_manifest"],
                        archive,
                        theme=theme,
                        teacher=adapter,
                        identity_scorer=identity,
                        seed=cfg["seed"],
                        target_mode=cfg["target_mode"],
                        source_blacklist=cfg["source_blacklist"],
                        ssim_floors=cfg.get("pair_ssim_floors"),
                        min_pairs=cfg["min_pairs"],
                        max_pairs=cfg["max_pairs"],
                        max_attempts=cfg["max_attempts"],
                        max_seconds=cfg["max_seconds"],
                    )
                    report[theme]["pairs"] = pairs
                    if pairs["accepted"] != cfg["max_pairs"] or not archive.is_file():
                        raise ValueError(f"{theme} pair target missed")
                del adapter, teacher
                release()
    finally:
        release()
    report["status"] = "complete"
    _save(output, report)
    return report


def main():
    default = Path("/content/pixel16/ml/c1_config.json")
    if not default.is_file():
        default = Path(__file__).with_name("c1_config.json")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=default)
    parser.add_argument("--hardware", choices=("L4", "T4"), default="L4")
    parser.add_argument("--execute", action="store_true")
    args = parser.parse_args()
    print(json.dumps(preflight(args.config), sort_keys=True), flush=True)
    if args.execute:
        print(json.dumps(run(args.config, args.hardware), sort_keys=True))


if __name__ == "__main__":
    main()
