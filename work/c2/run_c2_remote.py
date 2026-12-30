"""C2 remote entry point. Only --dry-run may run outside the staged session."""

import json
import os
import shutil
import sys
import threading
import time
from pathlib import Path


def rehearse(directory: Path):
    from ml.c2_job import run
    from ml.pair_canary import canary
    from work.c2.rehearsal import PatchFixture, synthetic_pairs

    print(
        "[c2] SYNTHETIC ONLY — CPU rehearsal, never for training or promotion",
        flush=True,
    )
    canary()
    pairs = directory / "synthetic.tar"
    synthetic_pairs(pairs)
    run(
        pairs,
        directory,
        PatchFixture(),
        synthetic=True,
        checkpoints=directory / "checkpoints",
    )


def heartbeat(stop):
    started = time.monotonic()
    while not stop.is_set():
        print(f"[c2-heartbeat] elapsed={int(time.monotonic() - started)}s", flush=True)
        stop.wait(180)


def remote():
    project = Path("/content/pixel16")
    sys.path.insert(0, str(project))
    import torch

    from ml.c2_job import run
    from ml.gen_pairs import DINOv2IdentityFloor
    from ml.pair_canary import canary
    from ml.remote_weights import ensure_remote_directory
    from ml.teachers import sha256_file

    session = os.environ["C2_SESSION"]
    hardware = os.environ["C2_HARDWARE"]
    if hardware not in ("T4", "L4") or hardware not in torch.cuda.get_device_name(0):
        raise RuntimeError("C2 hardware mismatch")
    drive = Path("/content/drive/MyDrive")
    if not drive.is_dir():
        raise RuntimeError("C2 checkpoint drive unavailable")
    pairs = Path("/content/m6/pairs.tar")
    if sha256_file(pairs) != os.environ["C2_PAIRS_SHA"]:
        raise ValueError("staged pair archive digest mismatch")
    canary(cache=Path("/content/mediapipe"))
    output = Path("/content/c2")
    output.mkdir()
    manifest = project / "ml/manifests/dinov2_small.manifest.json"
    bundle = Path("/content/dinov2-small")
    ensure_remote_directory(
        bundle,
        manifest,
        "Apache-2.0",
        expected_model="DINOv2-S/14",
        expected_training_data="LVD-142M",
    )
    encoder = DINOv2IdentityFloor(bundle, manifest, "cuda").model
    print("[c2] verified DINOv2 and C2 inputs", flush=True)
    run(pairs, output, encoder, synthetic=False, checkpoints=drive / session)
    report = json.loads((output / "report.json").read_text())
    evidence = {
        "status": "HELD_FOR_LICENSE_REVIEW",
        "sha256": report["onnx_sha256"],
        "pairs_sha256": report["pairs_sha256"],
        "encoder": json.loads(manifest.read_text()),
        "source_commit": os.environ["C2_COMMIT"],
    }
    (output / "student_fp16.onnx.license.json").write_text(
        json.dumps(evidence, indent=2)
    )
    shutil.make_archive("/content/c2-result", "tar", output)
    print("[c2] finished", flush=True)


if __name__ == "__main__":
    if sys.argv[1:2] == ["--dry-run"]:
        rehearse(Path(sys.argv[2]))
    elif os.environ.get("C2_SESSION"):
        print("[c2-remote] startup", flush=True)
        done = threading.Event()
        threading.Thread(target=heartbeat, args=(done,), daemon=True).start()
        try:
            remote()
        finally:
            done.set()
    else:
        raise SystemExit("Use run_c2.sh --dry-run or a staged C2 launch")
