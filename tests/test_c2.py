"""CPU-only C2 rehearsal and simulated watchdog checks."""

import json
import subprocess

import pytest

from ml.c2_job import run
from ml.c2_pairs import prepare
from ml.recalibrate_palette import recalibrate
from work.c2.rehearsal import synthetic_pairs


@pytest.mark.weights_required
def test_c2_dry_run_is_isolated(tmp_path, monkeypatch):
    monkeypatch.setenv("TMPDIR", str(tmp_path))
    result = subprocess.run(
        ["bash", "work/c2/run_c2.sh", "--dry-run"],
        capture_output=True,
        text=True,
        check=True,
    )
    assert "[identity] PASS" in result.stdout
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
