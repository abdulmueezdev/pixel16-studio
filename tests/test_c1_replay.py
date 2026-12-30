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
    mask[10:90, 20:40] = mask[10:90, 60:80] = 1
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


@pytest.mark.skipif(not (MODELS / ISNET).is_file(), reason="needs pinned CPU IS-Net")
@pytest.mark.parametrize("theme", ["medieval", "darkfantasy"])
@pytest.mark.parametrize("kind", ["bust", "body"])
@pytest.mark.parametrize("index", [0, 1])
def test_c1_palette_cutout(theme, kind, index):
    """Exercise the real matte and canvas with synthetic prompt-color fixtures."""
    from PIL import ImageDraw

    from ml.themes.style import prompt_for

    colors = {
        "ochre": "#ca8b28",
        "olive": "#72702b",
        "terracotta": "#b8482d",
        "brass": "#bd963a",
        "plum": "#37182c",
        "crimson": "#98122c",
        "gold": "#c59335",
        "bone": "#e9d7ab",
        "obsidian": "#221a32",
    }
    prompt = prompt_for(theme, "knight", kind, index=index)
    if theme == "medieval":
        names = ("ochre", "olive" if index == 0 else "terracotta", "brass", "plum")
    else:
        names = ("crimson", "gold", "bone", "obsidian")
    assert all(name in prompt for name in names)
    helm, cloak, trim, ink = [colors[name] for name in names]
    frame = Image.new("RGB", (256, 256), "white")
    draw = ImageDraw.Draw(frame)
    body = kind == "body"
    neck = 96 if body else 145
    waist = 172 if body else 221
    if body:
        for x in (88, 137):
            draw.rectangle((x, 160, x + 31, 225), ink)
    draw.rounded_rectangle((54, neck - 28, 202, waist), 24, cloak, outline=ink, width=6)
    draw.rectangle((112, neck, 144, waist - 7), trim, outline=ink, width=3)
    radius = 36 if body else 62
    draw.ellipse((128 - radius, 25, 128 + radius, neck + 5), helm, outline=ink, width=6)
    draw.rectangle((132 - radius, neck // 2, 124 + radius, neck // 2 + 12), ink)
    stats = {}
    sprite = curate(frame, theme, kind, stats)
    assert not stats["fallback"]
    assert np.asarray(sprite)[45 : waist - 5, 120:136, 3].all()
    foreground = (np.asarray(frame) != 255).any(axis=-1)
    retained = (np.asarray(sprite)[foreground, 3] == 255).mean()
    print(theme, kind, f"IS-Net retained {retained:.2%}")
    assert retained >= 0.95
    canvas = np.asarray(training_canvas(snap(sprite, kind), theme))
    subject = canvas[(canvas != 224).any(axis=-1)]
    colorful = (np.ptp(subject, axis=1) > 40).mean()
    print(theme, kind, f"colorful foreground {colorful:.1%}")
    assert colorful > 0.5


def test_r1_integrity_replay():
    """Reconstruct native masks from the private, neutral R1 training canvases."""
    import json

    from ml.teachers import sha256_file
    from ml.themes.style import check_integrity

    root = Path(__file__).resolve().parents[1] / "work/c1/retrain_pilot"
    if not root.exists():
        pytest.skip("requires local R1 pilot")
    rejected = set()
    for theme in ("medieval", "darkfantasy"):
        rows = json.loads((root / theme / "manifest.json").read_text())["sprites"]
        assert len(rows) == 20
        for row in rows:
            path = root / theme / row["file"]
            assert sha256_file(path) == row["sha256"]
            scale = 12 if row["kind"] == "bust" else 4
            w, h = row["native_grid"]
            x, y = (1024 - w * scale) // 2, (1024 - h * scale) // 2
            with Image.open(path) as image:
                rgb = np.asarray(image)[y:y+h*scale:scale, x:x+w*scale:scale]
                alpha = (rgb != 224).any(axis=2)
            try:
                check_integrity(alpha)
            except ValueError as exc:
                assert str(exc) == "fragmented"
                rejected.add(row["id"])
    assert rejected == {"darkfantasy-012", "darkfantasy-016"}
