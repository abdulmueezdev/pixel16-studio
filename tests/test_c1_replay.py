"""Local CPU replay of the saved C1 runs. Private raw frames stay outside Git."""

from pathlib import Path

import numpy as np
import pytest
from PIL import Image

from engine.weights import ISNET, MODELS, RELEASES
from ml import remote_weights
from ml.themes.exemplars import curate
from ml.themes.identity import remove_key
from ml.themes.style import snap, training_canvas

ARTIFACTS = Path(__file__).resolve().parents[2] / "pixel16-gpu/work/c1/artifacts"
RUNS = {4: "134109", 5: "143242"}


@pytest.mark.skipif(
    not ARTIFACTS.exists() or not (MODELS / ISNET).is_file(),
    reason="local C1 replay needs saved frames and IS-Net",
)
def test_c1_cpu_replay():
    print("Run | Seed | Coverage | Dropped | Purge | Verdict")
    results = {}
    for run, clock in RUNS.items():
        root = ARTIFACTS / f"pixel16-c1-20261229-{clock}/medieval/raw"
        for seed in range(2026, 2029):
            path = root / f"{seed}.png"
            if not path.is_file():
                pytest.skip(f"missing local C1 frame {path.name} in run {run}")
            kind = "bust" if run == 5 and seed == 2027 else "body"
            stats = {}
            with Image.open(path) as frame:
                try:
                    sprite = curate(frame, "medieval", kind, stats)
                    x, y, right, bottom = sprite.getbbox()
                    assert min(x, y, frame.width - right, frame.height - bottom) >= 77
                    training_canvas(snap(sprite, kind), "medieval")
                    verdict = "ACCEPTED"
                except ValueError as exc:
                    verdict = str(exc)
            print(
                f"{run} | {seed} | {stats['coverage']:.2%} | {stats['removed']} | {stats['purge_fraction']:.2%} | {verdict}"
            )
            results[run, seed] = (verdict, stats)
    for run in RUNS:
        verdict, stats = results[run, 2026]
        assert stats["purge_fraction"] > 0
        assert verdict == (
            "ACCEPTED" if stats["purge_fraction"] <= 0.06 else "chroma_contamination"
        )
        assert results[run, 2027][0] == "ACCEPTED"
        assert results[run, 2028][0] in {"ACCEPTED", "multi_figure_only_if_uncleanable"}
    assert results[5, 2028][1]["removed"] >= 2
    assert all(not stats["fallback"] for _, stats in results.values())


def test_c1_fixed_keys_and_center_cleanup():
    frame = Image.new("RGB", (100, 100), "#907060")
    mask = np.zeros((100, 100))
    mask[20:80, 20:80] = 1
    mask[1:10, 1:10] = 1
    frame.putpixel((50, 50), (255, 0, 255))
    frame.putpixel((51, 50), (0, 255, 136))
    stats = {}
    result = remove_key(frame, "medieval", segment=lambda rgb: mask, stats=stats)
    assert stats["removed"] == 1 and not stats["fallback"]
    assert result.getbbox() == (20, 20, 80, 80)
    assert result.getpixel((50, 50)) == result.getpixel((51, 50)) == (144, 112, 96, 255)


@pytest.mark.parametrize("coverage", [0, 1])
def test_c1_degenerate_fallback(coverage):
    image = Image.new("RGB", (100, 100), "#999999")
    image.paste("#111111", (20, 20, 80, 80))
    stats = {}
    sprite = remove_key(
        image,
        "darkfantasy",
        segment=lambda rgb: np.full((100, 100), coverage),
        stats=stats,
    )
    assert stats["fallback"] and sprite.getbbox() == (20, 20, 80, 80)


def test_c1_disconnected_central_parts_retained():
    mask = np.zeros((100, 100))
    mask[15:85, 20:40] = mask[15:85, 60:80] = 1
    sprite = remove_key(
        Image.new("RGB", (100, 100)), "medieval", segment=lambda rgb: mask
    )
    np.testing.assert_array_equal(np.asarray(sprite)[..., 3], mask * 255)


def test_c1_isnet_pin(tmp_path, monkeypatch):
    monkeypatch.setattr(remote_weights, "MODELS", tmp_path)
    url, digest, size = RELEASES[ISNET]
    assert remote_weights.isnet_pin() == {
        "file": ISNET,
        "sha256": digest,
        "bytes": size,
        "verified": False,
    }
    (tmp_path / ISNET).write_bytes(b"wrong")
    with pytest.raises(ValueError, match="unverified"):
        remote_weights.isnet_pin()
    with pytest.raises(ValueError, match="unapproved"):
        remote_weights._stream_verified(url, tmp_path / ISNET, "0" * 64, size)
