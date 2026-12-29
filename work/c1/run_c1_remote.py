import json
import os
import shutil
import subprocess
import sys
import threading
import time
from pathlib import Path

OUTPUT = Path("/content/m6/c1")
DRIVE_ROOT = Path("/content/drive/MyDrive")
DRIVE_LORAS = DRIVE_ROOT / "pixel16-c1-loras"
DRIVE_PAIRS = DRIVE_ROOT / "pixel16-c1-pairs"
THEMES = ("medieval", "darkfantasy")


def inventory() -> set[str]:
    report = OUTPUT / "report.json"
    if not report.is_file():
        return set()
    return {"report.json", *json.loads(report.read_text()).get("artifacts", [])}


def mirror_loras(copied: set[tuple[str, int]]) -> None:
    if not DRIVE_ROOT.is_dir():
        return
    files = inventory()
    for theme in THEMES:
        lora_dir = OUTPUT / theme / "lora"
        if not lora_dir.is_dir():
            continue
        dst_dir = DRIVE_LORAS / theme
        dst_dir.mkdir(parents=True, exist_ok=True)
        for src in sorted(lora_dir.iterdir()):
            if str(src.relative_to(OUTPUT)) not in files:
                continue
            if not src.is_file() or not (
                src.name.endswith(".safetensors") or src.name.endswith(".license.json")
            ):
                continue
            key = (str(src), src.stat().st_size)
            if key in copied:
                continue
            dst = dst_dir / src.name
            tmp = dst.with_suffix(dst.suffix + ".tmp")
            shutil.copy2(src, tmp)
            tmp.replace(dst)
            copied.add(key)
            print(f"[c1-drive] mirrored {src.name} -> {dst}", flush=True)


def mirror_pairs() -> None:
    if not DRIVE_ROOT.is_dir():
        return
    DRIVE_PAIRS.mkdir(parents=True, exist_ok=True)
    files = inventory()
    for name in ("medieval.tar", "darkfantasy.tar", "report.json"):
        src = OUTPUT / name
        if name in files and src.is_file():
            dst = DRIVE_PAIRS / name
            tmp = dst.with_suffix(dst.suffix + ".tmp")
            shutil.copy2(src, tmp)
            tmp.replace(dst)
            print(f"[c1-drive] mirrored {name} -> {dst}", flush=True)


def worker(project: Path, inputs: Path, hardware: str, *, execute: bool) -> None:
    command = [
        sys.executable,
        "-u",
        "-m",
        "ml.c1_job",
        "--config",
        str(project / "work/c1/c1_config.json"),
        "--hardware",
        hardware,
    ]
    if execute:
        command.append("--execute")
    profile = json.loads((project / "scope.json").read_text())
    subprocess.run(
        command,
        cwd=project,
        check=True,
        env={
            **os.environ,
            **{
                key: str(value)
                for key, value in profile.items()
                if key.startswith("C1_")
            },
            "C1_INPUT_ROOT": str(inputs),
            "USE_TF": "0",
            "USE_FLAX": "0",
        },
    )


def main() -> None:
    hardware = os.environ["C1_HARDWARE"]
    started = time.monotonic()
    stop_event = threading.Event()
    copied: set[tuple[str, int]] = set()

    def heartbeat() -> None:
        while not stop_event.wait(60.0):
            elapsed = int(time.monotonic() - started)
            parts = []
            for theme in THEMES:
                tdir = OUTPUT / theme
                raw_n = (
                    len(list((tdir / "raw").glob("*.png")))
                    if (tdir / "raw").is_dir()
                    else 0
                )
                cur_n = len(list(tdir.glob(f"{theme}-*.png"))) if tdir.is_dir() else 0
                lora_dir = tdir / "lora"
                lora_n = (
                    len(list(lora_dir.glob("*.safetensors")))
                    if lora_dir.is_dir()
                    else 0
                )
                tar_mb = (
                    round((OUTPUT / f"{theme}.tar").stat().st_size / (1024 * 1024), 1)
                    if (OUTPUT / f"{theme}.tar").is_file()
                    else 0.0
                )
                parts.append(
                    f"{theme}:raw={raw_n},cur={cur_n},loras={lora_n},tar={tar_mb}MiB"
                )
            try:
                mirror_loras(copied)
            except OSError as exc:
                print(f"[c1-drive] mirror warn: {exc}", flush=True)
            print(f"[c1-heartbeat] elapsed={elapsed}s {' '.join(parts)}", flush=True)

    thread = threading.Thread(target=heartbeat, daemon=True)
    thread.start()
    try:
        print(f"[c1-remote] hardware={hardware} preflight...", flush=True)
        worker(Path("/content/pixel16"), OUTPUT.parent, hardware, execute=True)
    finally:
        stop_event.set()
        thread.join(timeout=5.0)
        try:
            mirror_loras(copied)
            mirror_pairs()
        except OSError as exc:
            print(f"[c1-drive] final mirror warn: {exc}", flush=True)


if __name__ == "__main__":
    main()
