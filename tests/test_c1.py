"""Exercise C1 wiring without network, a GPU or production images."""

import hashlib
import io
import json
import subprocess
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest
import torch
from PIL import Image, ImageDraw

from engine.color import brand
from ml import c1_job, forge, remote_weights
from ml.gen_pairs import PALETTES, _render_v1
from ml.prepare_smoke_sources import LIGHTNING_REV
from ml.themes.clearance import PINS, screen, verify_pins
from ml.themes.exemplars import batch, silhouette, template, training_rows
from ml.themes.identity import KEYS, remove_key


def test_c1_pins_stream_sizes_and_digests(tmp_path, monkeypatch):
    def fetch(request, timeout):
        return io.BytesIO(request.full_url.encode())

    monkeypatch.setattr(remote_weights.urllib.request, "urlopen", fetch)
    for pin in PINS["approved"].values():
        payload = pin["url"].encode()
        monkeypatch.setitem(pin, "sha256", hashlib.sha256(payload).hexdigest())
        monkeypatch.setitem(pin, "bytes", len(payload))
    remote_weights.ensure_recipe_weights(tmp_path)
    assert set(verify_pins(tmp_path)) == {
        "mediapipe_face",
        "mediapipe_selfie",
        "mediapipe_hair",
        "ip_adapter",
        "openclip",
    }
    dest = tmp_path / "invalid"
    url = PINS["approved"]["mediapipe_face"]["url"]
    for size in (len(url) + 1, len(url) - 1):
        with pytest.raises(ValueError, match="byte count"):
            remote_weights._stream_verified(url, dest, "0" * 64, size)
    with pytest.raises(ValueError, match="SHA-256"):
        remote_weights._stream_verified(url, dest, "0" * 64, len(url))
    assert not dest.exists() and not dest.with_suffix(".tmp").exists()
    with pytest.raises(ValueError, match="unapproved"):
        remote_weights._stream_verified(
            "https://storage.googleapis.com.example.com/x", dest, "0" * 64
        )
    screen("preserve face identity and pose")
    with pytest.raises(ValueError, match="prohibited"):
        screen("IP-Adapter-FaceID")


@pytest.fixture(autouse=True)
def synthetic_mask(monkeypatch):
    # Flat test frames deliberately exercise the degenerate-mask fallback.
    monkeypatch.setattr(
        "ml.themes.identity.isnet", lambda: lambda rgb: np.zeros(rgb.shape[:2])
    )


@pytest.mark.parametrize("error", ["503 unavailable", "403 denied"])
def test_hardware_retry_only_on_503(monkeypatch, error):
    calls = []

    def allocate(cmd, **kwargs):
        assert ("--high-mem" in cmd) == (cmd[3] == "T4")
        calls.append(cmd[3])
        return subprocess.CompletedProcess(cmd, int(len(calls) == 1), "", error)

    monkeypatch.setattr(forge.subprocess, "run", allocate)
    if error.startswith("503"):
        assert forge.allocate_session("test") == "T4" and calls == ["L4", "T4"]
    else:
        with pytest.raises(subprocess.CalledProcessError):
            forge.allocate_session("test")
        assert calls == ["L4"]


@pytest.mark.parametrize("theme", tuple(PALETTES))
def test_batch_filters_and_contact(tmp_path, theme):
    width = 30 if theme == "medieval" else 18

    def generate(source, edges, prompt, seed):
        image = Image.new("RGB", (100, 100), KEYS[theme])
        ImageDraw.Draw(image).rectangle((40, 8, 39 + width, 91), fill=(seed, 95, 30))
        return image

    def embedding(crop):
        n = crop.getpixel((0, 0))[0]
        result = torch.zeros((1, 130))
        result[0, max(0, n - 1)] = 1
        return result

    teacher = SimpleNamespace(
        generate=generate,
        provenance={
            "lightning_unet": {
                "revision": LIGHTNING_REV,
                "license": "CreativeML Open RAIL++-M",
            }
        },
    )
    plan = {
        "theme_id": theme,
        "template": template(theme),
        "lora_config": {"prompt_style": "test"},
    }
    bank = batch(
        plan,
        Image.new("RGBA", (100, 100)),
        teacher,
        SimpleNamespace(embedding=embedding),
        tmp_path / theme,
        0,
        lambda sprite: 2 if sprite.getpixel((43, 20))[0] == 2 else 1,
    )
    assert len(training_rows(bank)) == 80
    assert all(row["native_grid"] == [128, 256] for row in training_rows(bank))
    assert json.loads(bank.read_text())["rejected"] == {
        "1": "duplicate",
        "2": "multi_figure_only_if_uncleanable",
    }
    assert len(list((bank.parent / "raw").glob("*.png"))) == 130
    with Image.open(bank.parent / f"exemplar_contact_{theme}.png") as image:
        assert image.size == (1600, 1280)
    with pytest.raises(ValueError, match="proportion"):
        silhouette(
            remove_key(generate(None, None, None, 5), theme),
            "darkfantasy" if theme == "medieval" else "medieval",
        )
    native, _ = _render_v1(generate(None, None, None, 6), "avatar", theme)
    colors = {tuple(c) for c in brand(PALETTES[theme])}
    assert all(tuple(c) in colors for c in np.asarray(native)[..., :3].reshape(-1, 3))


@pytest.mark.parametrize("fail_stage", [None, "bank", "train", "pairs"])
def test_c1_sequence_and_caps(tmp_path, monkeypatch, fail_stage):
    from contextlib import nullcontext

    from ml.themes.train_lora import recipe

    cfg = json.loads(Path("work/c1/c1_config.json").read_text())
    monkeypatch.setattr(
        forge, "face_counter", lambda paths: nullcontext(lambda sprite: 1)
    )
    calls = []
    monkeypatch.setattr(torch.cuda, "is_available", lambda: True)
    monkeypatch.setattr(torch.cuda, "get_device_name", lambda n: "NVIDIA T4")
    monkeypatch.setattr(c1_job, "job_inputs", lambda p: (cfg, tmp_path))
    monkeypatch.setattr(
        c1_job,
        "read_teacher",
        lambda c, r: ({"base_dir": "base", "base_license_manifest": "manifest"}, r),
    )
    for name in [
        "release",
        "canary",
        "ensure_job_weights",
        "verify_pins",
        "DINOv2IdentityFloor",
    ]:
        monkeypatch.setattr(c1_job, name, lambda *args: None)

    def adapter(*args, seeds_per_attempt):
        assert seeds_per_attempt == 1
        return SimpleNamespace(seeds_per_attempt=seeds_per_attempt)

    monkeypatch.setattr(c1_job, "PairTeacher", adapter)

    def teacher(config, root, **kwargs):
        assert config["dtype"] == "float16"

    def exemplars(theme, teacher, identity, paths, output, seed):
        calls.append(("bank", theme))
        if fail_stage == "bank":
            raise ValueError("short bank")

        # Synthetic pixels and embeddings exercise the real curation and bank writer.
        def generate(source, edges, prompt, seed):
            image = Image.new("RGB", (100, 100), KEYS[theme])
            width = 30 if theme == "medieval" else 18
            if "front-facing head and shoulders" in prompt:
                image.paste((seed, 95, 30), (14, 10, 86, 90))
                return image
            ImageDraw.Draw(image).rectangle(
                (40, 8, 39 + width, 91), fill=(seed, 95, 30)
            )
            return image

        def embedding(crop):
            return torch.eye(130)[crop.getpixel((0, 0))[0]]

        fake = SimpleNamespace(
            generate=generate,
            provenance={
                "lightning_unet": {
                    "revision": LIGHTNING_REV,
                    "license": "CreativeML Open RAIL++-M",
                }
            },
        )
        return forge.exemplar_batch(
            theme, fake, SimpleNamespace(embedding=embedding), paths, output, 0
        )

    def train(theme, bank, base, manifest, output, execute):
        calls.append(("train", theme))
        assert execute and len(training_rows(bank)) == 80
        config = recipe(theme)
        assert (config["rank"], config["alpha"], config["steps"]) == (16, 8, 750)
        output.mkdir()
        for suffix in ("-450", "-600", "-750", ""):
            path = output / f"{theme}{suffix}.safetensors"
            path.write_bytes(b"CPU test only")
            if fail_stage != "train":
                Path(str(path) + ".license.json").write_text("{}")
        return {"checkpoints": config["checkpoints"]}

    def pairs(source, archive, **kwargs):
        assert [kwargs[k] for k in ("max_pairs", "max_attempts", "max_seconds")] == [
            450,
            800,
            5400,
        ]
        calls.append(("pairs", kwargs["theme"]))
        archive.touch()
        return {"accepted": 449 if fail_stage == "pairs" else 450}

    monkeypatch.setattr(c1_job, "load_teacher", teacher)
    monkeypatch.setattr(c1_job, "exemplar_batch", exemplars)
    monkeypatch.setattr(c1_job, "train", train)
    monkeypatch.setattr(c1_job, "generate_pairs", pairs)
    report = tmp_path / "c1/report.json"
    if fail_stage:
        with pytest.raises((ValueError, FileNotFoundError)):
            c1_job.run(None, "T4")
        data = json.loads(report.read_text())
        assert data["status"] == "failed" and "error" in data["stages"][-1]
        assert calls[-1] == (fail_stage, "medieval")
        return
    import os

    rehearsal = os.getenv("C1_REHEARSAL_STAGES", "exemplars,lora,pairs")
    split = rehearsal == "exemplars,lora"
    if split:
        monkeypatch.setenv("C1_STAGES", rehearsal)
    actual = c1_job.run(None, "T4")
    assert actual == json.loads(report.read_text()) and actual["status"] == "complete"
    expected = ("bank", "train") if split else ("bank", "train", "pairs")
    assert calls == [(step, theme) for step in expected for theme in PALETTES]
    if split:
        assert not any(
            name.endswith("pairs")
            for name in (stage["name"] for stage in actual["stages"])
        )
    # Reuse the complete bank and adapters as if transferred from a prior session.
    (tmp_path / "c1").rename(tmp_path / "resume")
    monkeypatch.setenv("C1_STAGES", "pairs")
    calls.clear()
    resumed = c1_job.run(None, "T4")
    assert calls == [("pairs", theme) for theme in PALETTES]
    assert set(resumed["artifacts"]) == {"medieval.tar", "darkfantasy.tar"}


@pytest.mark.parametrize("theme", ["medieval", "darkfantasy"])
def test_hero_body_conditioning_and_deadline(monkeypatch, theme, tmp_path):
    from ml.themes import hero
    from ml.themes.identity import SCALES
    from ml.themes.train_lora import recipe

    frames = []
    scales = []
    raw = Image.new("RGB", (32, 32), KEYS["medieval"])
    raw.paste("#654321", (6, 6, 26, 26))
    palette = {"skin": [0.5, 0, 0], "hair": [0.2, 0, 0]}

    class Pipe:
        def set_ip_adapter_scale(self, scale):
            scales.append(scale)

        def __call__(self, **kwargs):
            frames.append(kwargs)
            return SimpleNamespace(images=raw)

    monkeypatch.setattr(hero, "decode_latents", lambda pipe, latent: latent)
    monkeypatch.setattr(hero, "analyze", lambda image, paths: (image, palette, raw))
    args = (
        Pipe(),
        {
            "theme_id": theme,
            "lora_config": recipe(theme),
        },
        raw,
        raw,
        SimpleNamespace(similarity=lambda a, b: 0.72),
        {},
        "cpu",
        3,
        "body",
    )
    result = hero.render_stages(*args, debug_dir=tmp_path)
    folder = tmp_path / theme / "0001"
    for stage in ("portrait", "body"):
        for seed in range(3, 6):
            assert (folder / f"{seed}-{stage}.png").is_file()
            data = json.loads((folder / f"{seed}-{stage}.json").read_text())
            assert data["seed"] == seed and data["stage"] == stage
    assert scales == [SCALES["portrait"], SCALES["body"]]
    assert [k["adapter_conditioning_scale"] for k in frames] == [0.75] * 3 + [0.85] * 3
    assert [k["adapter_conditioning_factor"] for k in frames] == [0.80] * 3 + [0.85] * 3
    assert all(
        k["guidance_scale"] == 0 and k["num_inference_steps"] == 4 for k in frames
    )
    assert (
        frames[3]["ip_adapter_image"].tobytes()
        == result["portrait"][0].convert("RGB").tobytes()
    )
    with pytest.raises(TimeoutError):
        hero.render_stages(*args, deadline=0)
    assert len(frames) == 6

    single = hero.render_stages(*args, seeds_per_attempt=1)
    assert len(frames) == 8
    for _, report in single.values():
        assert report["chosen"] == 3
        assert len(report["attempts"]) == 1
        assert report["attempts"][0]["purge_fraction"] == 0
    for frame in frames:
        prompt = frame["prompt"].lower()
        assert "plain solid contrasting backdrop" in prompt
        assert "magenta" not in prompt and "green" not in prompt
    args[4].similarity = lambda a, b: 0.71
    with pytest.raises(hero.IdentityRejected):
        hero.render_stages(*args, seeds_per_attempt=1)
    assert len(frames) == 9
    args[4].similarity = lambda a, b: 1.0
    raw.paste("#ff00ff", (10, 10, 20, 20))
    with pytest.raises(hero.IdentityRejected, match="chroma_contamination"):
        hero.render_stages(*args, seeds_per_attempt=1)
    assert len(frames) == 10


def test_adaptive_matte():
    y, x = np.indices((100, 100))
    noise = np.random.default_rng(9).integers(-10, 11, size=(100, 100, 3))
    rgb = [213, 64, 191] + noise - (((x - 50) ** 2 + (y - 50) ** 2) / 180)[..., None]
    for frame in [
        Image.fromarray(rgb.astype(np.uint8)),
        Image.new("RGB", (100, 100), "#FF00FF"),
    ]:
        frame.paste("#211111", (30, 10, 70, 90))
        mask = np.asarray(remove_key(frame, "medieval"))[..., 3]
        np.testing.assert_array_equal(
            mask, 255 * ((x >= 30) & (x < 70) & (y >= 10) & (y < 90))
        )
        frame.paste("#211111", (2, 10, 30, 90))
        x0, y0, x1, y1 = remove_key(frame, "medieval").getbbox()
        assert min(x0, y0, 100 - x1, 100 - y1) >= 8


@pytest.mark.parametrize("reason", ["foreground area", "blob_crop"])
def test_c1_fail_fast(tmp_path, monkeypatch, reason):
    monkeypatch.setenv("C1_RAW_PER_THEME", "82")

    def generate(*args, prompt, seed):
        assert "solid contrasting backdrop" in prompt and "#" not in prompt
        image = Image.new("RGB", (32, 32), "#E0E0E0")
        if reason == "blob_crop":
            image.paste("#141919", (11, 11, 21, 21))
        return image

    plan = {
        "theme_id": "medieval",
        "template": template("medieval"),
        "lora_config": {"prompt_style": "pixel art"},
    }
    out = tmp_path / "bank"
    with pytest.raises(ValueError, match="0/80"):
        batch(
            plan,
            Image.new("RGBA", (32, 32)),
            SimpleNamespace(generate=generate, provenance={}),
            None,
            out,
            10,
            None,
        )
    assert len(list((out / "raw").glob("*.png"))) == 3
    assert json.loads((out / "rejects.json").read_text())["rejected"] == {reason: 3}
    assert (out / "exemplar_contact_medieval.png").is_file()


def test_scope(monkeypatch):
    from ml.c1_scope import LIMITS, checkpoints, scope
    from ml.preflight import job_inputs

    for raw, pairs, steps, expected in [
        (60, 200, 450, [270, 360, 450]),
        (160, 500, 900, [540, 720, 900]),
    ]:
        for key in LIMITS:
            monkeypatch.setenv(key, "0" if raw == 60 else "9999")
        assert scope() == dict(zip(LIMITS, [raw, pairs, steps], strict=True))
        assert checkpoints() == expected
        cfg, _ = job_inputs("work/c1/c1_config.json")
        assert cfg["min_pairs"] == cfg["max_pairs"] == pairs


@pytest.mark.parametrize("invalid", [True, 0, -1, 1.5, "1", None])
def test_c1_seed_config(tmp_path, invalid):
    from ml.preflight import job_inputs

    for name in ("ml/c1_config.json", "work/c1/c1_config.json"):
        cfg, _ = job_inputs(name)
        assert cfg["seeds_per_attempt"] == 1
    config = tmp_path / "config.json"
    config.write_text(json.dumps({"phase": "C1", "seeds_per_attempt": invalid}))
    with pytest.raises(ValueError, match="seeds_per_attempt"):
        job_inputs(config)
