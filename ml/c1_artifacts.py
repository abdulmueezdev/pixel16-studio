"""C1 stage handoff. Transfer only known output paths recorded by the worker."""

import json
import shutil
import tarfile
from pathlib import Path

from ml.c1_scope import selected_stages
from ml.stage_colab import extract_data
from ml.themes.exemplars import TEMPLATES, training_rows


def pack_bank(bank, rows):
    candidates = rows + json.loads(bank.read_text()).get("reserves", [])
    with tarfile.open(bank.with_name("bank.tar"), "x:") as archive:
        for name in [bank.name, *(row["file"] for row in candidates)]:
            archive.add(bank.parent / name, arcname=name)


def prerequisites(stages):
    if "exemplars" not in stages:
        for theme in TEMPLATES:
            yield f"{theme}/bank.tar"
            if "lora" not in stages:
                for suffix in ("", ".license.json"):
                    yield f"{theme}/lora/{theme}.safetensors{suffix}"


def restore(root, output, stages):
    for name in prerequisites(stages):
        destination = output / name
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(root / name, destination)
        if name.endswith("bank.tar"):
            extract_data(destination, destination.parent)
            rows = training_rows(destination.with_name("training.json"))
            if any(row["theme_id"] != destination.parent.name for row in rows):
                raise ValueError("wrong resume theme")


def artifact_names(report):
    """Allowlist per-stage paths for both remote inventory and host download."""
    for theme in TEMPLATES:
        if theme not in report:
            continue
        entries = {s["name"] for s in report["stages"]}
        if f"1/3 {theme} exemplars" in entries:
            for name in (
                "training.json",
                "rejects.json",
                f"exemplar_contact_{theme}.png",
                "bank.tar",
            ):
                yield f"{theme}/{name}"
            for raw in report[theme].get("raw_samples", [])[:3]:
                if raw.endswith(".png") and raw[:-4].isdigit():
                    yield f"{theme}/raw/{raw}"
        if f"2/3 {theme} LoRA" in entries:
            steps = report["scope"]["C1_LORA_STEPS"]
            for tag in ["", *(f"-{round(steps * i / 5)}" for i in (3, 4, 5))]:
                for ext in ("", ".license.json"):
                    yield f"{theme}/lora/{theme}{tag}.safetensors{ext}"
        if f"3/3 {theme} pairs" in entries:
            yield f"{theme}.tar"


def downloads(report):
    return [name for name in artifact_names(report) if name in report["artifacts"]]


if __name__ == "__main__":
    import sys

    if len(sys.argv) == 2:
        for name in downloads(json.loads(Path(sys.argv[1]).read_text())):
            print(name)
    else:
        inputs, resume = map(Path, sys.argv[1:])
        with tarfile.open(inputs, "a:") as archive:
            for name in prerequisites(selected_stages()):
                source = resume / name
                if source.is_symlink() or not source.is_file():
                    raise ValueError(f"missing C1 prerequisite: {name}")
                archive.add(source, arcname=f"resume/{name}")
