import shutil
import subprocess
import sys
from pathlib import Path


def main() -> None:
    subprocess.run(["free", "-m"], check=True)
    ram = int(Path("/proc/meminfo").read_text().split()[1]) * 1024
    limit = Path("/sys/fs/cgroup/memory.max")
    if limit.exists() and limit.read_text().strip().isdigit():
        ram = min(ram, int(limit.read_text()))
    if ram < 16 * 1024**3:
        raise SystemExit("C1 requires high-memory host (at least 16 GiB)")
    subprocess.run(
        [sys.executable, "-c", "from mediapipe.tasks.python import vision"], check=True
    )
    subprocess.run(["nvidia-smi"], check=True)
    subprocess.run(["df", "-h", "/content"], check=False)

    svg = b'<svg xmlns="http://www.w3.org/2000/svg" width="10" height="10"></svg>'
    try:
        import cairosvg

        cairosvg.svg2png(bytestring=svg)
        print("[check_env] cairosvg OK", flush=True)
    except OSError as exc:
        print(f"[check_env] cairosvg failed ({exc}); installing libcairo2", flush=True)
        subprocess.run(["apt-get", "update", "-qq"], check=True)
        subprocess.run(["apt-get", "install", "-y", "-qq", "libcairo2"], check=True)
        import cairosvg

        cairosvg.svg2png(bytestring=svg)
        print("[check_env] cairosvg OK after installing libcairo2", flush=True)

    for required in (
        Path("/content/pixel16/work/c1/c1_config.json"),
        Path("/content/m6/sources.jsonl"),
    ):
        if not required.is_file():
            raise SystemExit(f"missing required staged file: {required}")
    print(f"[check_env] shutil.which(split)={shutil.which('split')}", flush=True)
    print("[check_env] staging checks passed", flush=True)


if __name__ == "__main__":
    main()
