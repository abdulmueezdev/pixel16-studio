"""CPU-only C2 rehearsal and simulated watchdog checks."""

import json
import subprocess

import pytest

from ml.c2_job import run
from ml.c2_pairs import prepare
from ml.recalibrate_palette import recalibrate
from work.c2.rehearsal import synthetic_pairs


@pytest.mark.weights_required
@pytest.mark.parametrize("variant", ["regression", "classification"])
def test_c2_dry_run_is_isolated(tmp_path, monkeypatch, variant):
    monkeypatch.setenv("C2_VARIANT", variant)
    monkeypatch.setenv("TMPDIR", str(tmp_path))
    result = subprocess.run(
        ["bash", "work/c2/run_c2.sh", "--dry-run"],
        capture_output=True,
        text=True,
        check=True,
    )
    assert "[identity] PASS" in result.stdout
    assert "synthetic checkpoint inventory verified" in result.stdout
    summary, parity, palette = [
        json.loads(line) for line in result.stdout.splitlines() if line.startswith("{")
    ]
    assert summary["status"] == "SYNTHETIC_REHEARSAL_ONLY"
    assert summary["replicate_pads"] > 0 and summary["checks"]["theme_film_updated"]
    assert parity["allclose"] and parity["samples"] == 12
    assert parity["theme_ids_checked"] == [1, 2]
    assert palette["minimum_palette_accuracy"] == palette["v1_baseline"] - 0.02
    assert not list(tmp_path.rglob("*.onnx")) and not list(tmp_path.rglob("*.pt"))


def test_c2_real_path_rejects_synthetic(tmp_path):
    archive = tmp_path / "dry.tar"
    synthetic_pairs(archive)
    with pytest.raises(ValueError, match="synthetic"):
        prepare([archive], tmp_path / "pairs.tar")
    with pytest.raises(ValueError, match="synthetic"):
        run(archive, tmp_path, None, synthetic=False, checkpoints=tmp_path)


def test_c2_recalibration_requires_same_split_scores():
    def score(value):
        return {
            "palette_accuracy": value,
            "by_preset": {"avatar": {"palette_accuracy": value}},
        }

    report = {
        "phase": "C2",
        "training": {"validation": score(0.88), "v1_reference": score(0.9)},
    }
    assert recalibrate(report)["pass"]
    report["training"]["validation"] = score(0.879)
    assert not recalibrate(report)["pass"]
    report["training"]["v1_reference"]["palette_accuracy"] = 0.8
    with pytest.raises(ValueError, match="invalid v1_reference"):
        recalibrate(report)


@pytest.mark.parametrize(
    ("startup", "balance", "reason"),
    [
        ("", 100, "missing startup heartbeat"),
        ("RuntimeError: Connection was lost.", 100, "connection_lost_hang"),
        ("[c2-remote]", 100, "stall_360s"),
        ("[c2-remote]", 95.14, "cu_cap_reached"),
    ],
)
def test_c2_watchdog(tmp_path, startup, balance, reason):
    log = tmp_path / "exec.log"
    log.write_text(startup + "\n")
    result = subprocess.run(
        [
            "bash",
            "-euc",
            """
        JOB=$$ log=$1 START_CU=100 allowance=5 current_balance=$2
        sleep() { SECONDS=$((SECONDS+$1)); echo '[c2-heartbeat]' >> "$log"; }
        bounded() { echo "$current_balance"; }
        balance() { cat; }
        source work/c2/watchdog.sh
        """,
            "watchdog",
            str(log),
            str(balance),
        ],
        capture_output=True,
        text=True,
        timeout=5,
        check=False,
    )
    assert result.returncode == 1 and reason in result.stdout


@pytest.mark.parametrize(
    ("failure", "retry"),
    [
        ("os.makedirs('/content'\nRuntimeError: Connection was lost.", True),
        ("RuntimeError: Connection was lost.", False),
        (
            "os.makedirs('/content'\n[c2-remote] startup\nRuntimeError: Connection was lost.",
            False,
        ),
        (
            "os.makedirs('/content'\n[stage] started\nRuntimeError: Connection was lost.",
            False,
        ),
        ("os.makedirs('/content'\nValueError: invalid archive", False),
    ],
)
def test_stage_preamble_retry(tmp_path, failure, retry):
    result = subprocess.run(
        [
            "bash",
            "-euo",
            "pipefail",
            "-c",
            """
            OUT=$1 SESSION=test deadline=1000 failure=$2
            source work/c2/exec_stage.sh
            sleep() { command sleep 0.02; }
            setsid() {
                if [[ ! -f "$OUT/first" ]]; then
                    touch "$OUT/first"
                    echo "$failure"
                    return 1
                fi
                echo 'reassembled parts'
            }
            exec_stage_safe reassemble 180 fake.py 'reassembled '
            """,
            "stage",
            str(tmp_path),
            failure,
        ],
        check=False,
        text=True,
        capture_output=True,
        timeout=5,
    )
    assert (result.returncode == 0) == retry, result.stdout
    assert (tmp_path / "reassemble-2.log").exists() == retry


def test_inventory_rejects_unlisted_and_tampered_files(tmp_path):
    from ml.teachers import sha256_file
    from work.c2.inventory import artifacts, inventory, publish

    report = {"phase": "C2", "synthetic": False, "samples": [], "pairs_sha256": "pairs"}
    for name in artifacts(report):
        path = tmp_path / name
        path.parent.mkdir(exist_ok=True)
        path.write_bytes(b"fixture")
    report["onnx_sha256"] = sha256_file(tmp_path / "student_fp16.onnx")
    path = tmp_path / "report.json"
    path.write_text(json.dumps(report))
    publish(tmp_path, "commit")
    names = inventory(tmp_path, "commit", "pairs", verify=True)
    assert "checkpoints/student-best.pt" in names
    assert "checkpoints/student-epoch-050.pt" in names
    (tmp_path / "checkpoints/student-best.pt").write_bytes(b"tampered")
    with pytest.raises(ValueError, match="digest mismatch"):
        inventory(tmp_path, "commit", "pairs", verify=True)
    report = json.loads(path.read_text())
    report["artifacts"]["../unexpected"] = "bad"
    path.write_text(json.dumps(report))
    with pytest.raises(ValueError, match="invalid C2 report"):
        inventory(tmp_path, "commit", "pairs")


def test_c2_rank_requires_both_gates_then_prefers_structure():
    from ml.train_student import _checkpoint_rank

    baseline = {"ssim": 0.82, "palette_accuracy": 0.64}

    def rank(ssim, palette):
        return _checkpoint_rank(
            {"ssim": ssim, "palette_accuracy": palette}, baseline, themed_avatars=True
        )

    assert rank(0.79, 0.19) > rank(0.65, 0.45)
    assert rank(0.82, 0.62) > rank(0.90, 0.61)
    assert rank(0.81, 0.99)[0] is False
    assert rank(0.83, 0.64) > rank(0.83, 0.63)


def test_c2_palette_balance_scales_only_kl():
    import math

    import torch

    from ml.losses import palette_ste_loss

    black = torch.zeros(2, 3, 4, 4)
    white = torch.ones_like(black)
    palette = torch.tensor([[0.0] * 3, [1.0] * 3])
    hist = torch.tensor([0.0, 1.0])
    loss = palette_ste_loss(black, white, palette, hist)
    assert loss.item() == pytest.approx(1.0 + 0.10 * math.log(1e8))
    assert palette_ste_loss(black, black, palette, hist).item() == pytest.approx(
        loss.item() - 1.0
    )


def test_c2_seams_are_relative_per_pair():
    from ml.c2_job import seam_gate

    v1 = {"a": 0.22, "b": 0.01}
    clean = {"b": 0.04, "a": 0.03}
    assert seam_gate({"a": 0.225, "b": 0.045}, v1, clean)
    assert not seam_gate({"a": 0.10, "b": 0.04501}, v1, clean)
    with pytest.raises(ValueError, match="identical"):
        seam_gate({"a": 0.1}, v1, clean)
