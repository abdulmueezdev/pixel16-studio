"""C1 batch for an already allocated Colab runtime. Default to CPU preflight."""

import argparse
import gc
import json
import os
import sys
from pathlib import Path

if Path("/content/pixel16/ml/c1_config.json").is_file():
    sys.path.insert(0, "/content/pixel16")
    os.environ.setdefault("C1_INPUT_ROOT", "/content/m6")

from ml.forge import device_config, exemplar_batch, mannequin
from ml.gen_pairs import PALETTES, DINOv2IdentityFloor, generate_pairs
from ml.preflight import job_inputs, preflight
from ml.remote_weights import ensure_job_weights, read_teacher
from ml.teachers import load_teacher
from ml.themes.clearance import verify_pins
from ml.themes.exemplars import template
from ml.themes.pair_teacher import PairTeacher
from ml.themes.train_lora import train


def release():
    import torch

    gc.collect()
    torch.cuda.empty_cache()


def run(config_path, hardware):
    import torch

    cfg, root = job_inputs(config_path)
    if cfg.get("phase") != "C1":
        raise ValueError("C1 config required")
    if not torch.cuda.is_available() or hardware not in torch.cuda.get_device_name(0):
        raise RuntimeError(f"expected allocated {hardware} hardware")
    output = root / cfg["output"]
    if output.exists():
        raise FileExistsError(f"choose a new output directory: {output}")
    ensure_job_weights(cfg, root)
    paths = verify_pins(root / cfg["recipe_root"])
    config, troot = read_teacher(cfg, root)
    config.update(
        **device_config(hardware), strength=1.0, adapter_conditioning_scale=0.8
    )
    identity = DINOv2IdentityFloor(
        root / cfg["dinov2_bundle"], root / cfg["dinov2_manifest"], "cuda"
    )
    output.mkdir(parents=True)
    teacher = load_teacher(config, troot)
    banks = {}
    for theme in PALETTES:
        banks[theme] = exemplar_batch(
            theme, teacher, identity, paths, output / theme, cfg["seed"]
        )
    del teacher
    release()
    report = {}
    for theme, bank in banks.items():
        checkpoints = output / theme / "lora"
        report[theme] = train(
            theme,
            bank,
            troot / config["base_dir"],
            troot / config["base_license_manifest"],
            checkpoints,
            execute=True,
        )
        release()
    for theme in PALETTES:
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
        )
        report[theme]["pairs"] = generate_pairs(
            root / cfg["source_manifest"],
            output / f"{theme}.tar",
            theme=theme,
            teacher=adapter,
            identity_scorer=identity,
            seed=cfg["seed"],
            ssim_floors=cfg.get("pair_ssim_floors"),
            min_pairs=cfg["min_pairs"],
            max_pairs=cfg["max_pairs"],
            max_attempts=cfg["max_attempts"],
            max_seconds=cfg["max_seconds"],
        )
        (output / "report.json").write_text(json.dumps(report, indent=2))
        del adapter, teacher
        release()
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
