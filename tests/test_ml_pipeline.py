from __future__ import annotations

import hashlib
import importlib
import io
import json
import tarfile
from pathlib import Path

import numpy as np
import pytest
import torch
from PIL import Image, ImageDraw
from torch import nn

from engine.color import brand
from ml.export_onnx import export_model
from ml.gen_pairs import _split_for, _verify_source, generate_pairs
from ml.losses import DinoPatchDistance, PatchDiscriminator, distillation_loss, weights
from ml.model import LayerNorm2d, NAFNetSmall, parameter_count
from ml.preflight import preflight
from ml.train_student import (
    PairTarDataset,
    _project_and_ssim,
    evaluate,
    load_lpips,
    train,
    verify_lpips_bundle,
)


class TinyEncoder(nn.Module):
    def __init__(self):
        super().__init__()
        self.projection = nn.Conv2d(3, 8, 14, stride=14)

    def forward(self, pixel_values, output_hidden_states):
        from types import SimpleNamespace

        assert pixel_values.shape[-2:] == (224, 224) and output_hidden_states
        patches = self.projection(pixel_values).flatten(2).transpose(1, 2)
        tokens = torch.cat([patches[:, :1] * 0, patches], 1)
        return SimpleNamespace(hidden_states=[tokens * i for i in range(13)])


def test_frozen_patch_schedule():
    metric = DinoPatchDistance(TinyEncoder())
    assert not metric.encoder.training and not any(p.requires_grad for p in metric.parameters())
    a, b, c = metric.features(torch.rand(1, 3, 32, 32))
    assert a.shape == (1, 256, 8)
    torch.testing.assert_close(a / 5, b / 9)
    torch.testing.assert_close(a / 5, c / 12)
    assert weights(9)["patchgan"] == 0 and weights(10)["patchgan"] == .03
    assert [weights(i, themed_avatars=False)["palette"] for i in (14, 15, 50, 51)] == [0, .15, .3, .3]
    assert all(weights(i)["palette"] == .05 and weights(i)["anchor"] == .10 for i in range(51))


def test_nafnet_small_parameters_and_preset_shapes():
    torch.set_num_threads(1)
    model = NAFNetSmall().eval()
    count = parameter_count(model)
    assert 4_000_000 <= count <= 5_000_000
    assert abs(count - 4_460_000) < 350_000
    assert not any(isinstance(module, nn.PixelShuffle) for module in model.modules())
    assert all(isinstance(module.norm, nn.LayerNorm) for module in model.modules()
               if module.__class__.__name__ == "LayerNorm2d")
    image = torch.rand(1, 3, 17, 19)
    with torch.inference_mode():
        outputs = [model(image, preset) for preset in ("avatar", "icon", "scene")]
    assert all(output.shape == image.shape for output in outputs)
    assert all(torch.allclose(output, image, atol=1e-6) for output in outputs)
    ids = torch.tensor([0, 1, 2])
    batch = torch.rand(3, 3, 16, 24)
    with torch.inference_mode():
        assert model(batch, ids).shape == batch.shape


def test_theme_none_is_exact_and_theme_conditioning_is_live():
    torch.set_num_threads(1)
    torch.manual_seed(17)
    model = NAFNetSmall().eval()
    image = torch.rand(1, 3, 16, 16)
    with torch.no_grad():
        model.theme_embedding.weight[0].fill_(0.4)
        model.theme_embedding.weight[1].fill_(0.2)
        model.film[0].theme_affine.weight[0, 0] = 1.0
        model.rgb_head.weight.normal_(0.0, 0.01)
    with torch.inference_mode():
        baseline = model(image, "avatar")
        explicit_none = model(image, "avatar", "none")
        medieval = model(image, "avatar", "medieval")
    assert torch.equal(baseline, explicit_none)
    assert not torch.equal(baseline, medieval)


def test_replicate_padding_prevents_pink_synthetic_portrait_border():
    torch.set_num_threads(1)
    model = NAFNetSmall().eval()
    portrait = torch.full((1, 3, 16, 16), 0.6)
    portrait[:, :, 3:7, 6:10] = 0.32
    portrait[:, :, 7:13, 4:12] = 0.42
    with torch.no_grad():
        for parameter in model.parameters():
            parameter.zero_()
        for module in model.modules():
            if isinstance(module, LayerNorm2d):
                module.norm.weight.fill_(1.0)
        model.intro.weight[0, 0, 2, 1] = 1.0
        model.rgb_head.weight[0, 0, 1, 1] = -0.01
    convolutions = [
        module for module in model.modules()
        if isinstance(module, nn.Conv2d) and module.kernel_size == (3, 3)
    ]
    assert convolutions and all(module.padding == (0, 0) for module in convolutions)
    with torch.inference_mode():
        result = model(portrait)
    last_row_redness = result[0, 0, -1] - result[0, 1, -1]
    prior_row_redness = result[0, 0, -2] - result[0, 1, -2]
    assert float((last_row_redness - prior_row_redness).abs().max()) < 0.02


def test_all_six_loss_terms_backpropagate_finite_gradients():
    torch.set_num_threads(1)
    prediction = torch.rand(2, 3, 24, 24, requires_grad=True)
    target = torch.rand(2, 3, 24, 24)
    palette = torch.from_numpy(brand().copy()).float() / 255
    dino = DinoPatchDistance(TinyEncoder())
    discriminator = PatchDiscriminator(channels=8)
    terms = distillation_loss(prediction, target, epoch=50, dino=dino, discriminator=discriminator,
                              palette=palette, source=target)
    assert set(terms) == {"oklab", "dino", "patchgan", "ssim", "palette", "anchor", "total"}
    for name in ("oklab", "dino", "patchgan", "ssim", "palette", "anchor"):
        prediction.grad = None
        terms[name].backward(retain_graph=True)
        assert prediction.grad is not None and torch.isfinite(prediction.grad).all(), name
        assert prediction.grad.abs().sum() > 0, name
    assert torch.isfinite(terms["total"])


def test_cpu_one_step_and_fp16_onnx_runtime_parity(tmp_path):
    torch.set_num_threads(1)
    torch.manual_seed(7)
    model = NAFNetSmall()
    discriminator = PatchDiscriminator(channels=8)
    dino = DinoPatchDistance(TinyEncoder())
    palette = torch.from_numpy(brand().copy()).float() / 255
    inputs = torch.rand(1, 3, 16, 24)
    target = torch.rand_like(inputs)
    optimizer = torch.optim.AdamW(model.parameters(), lr=2e-4)
    optimizer.zero_grad(set_to_none=True)
    loss = distillation_loss(model(inputs, "avatar"), target, epoch=50, dino=dino,
                             discriminator=discriminator, palette=palette)["total"]
    loss.backward()
    assert all(parameter.grad is None or torch.isfinite(parameter.grad).all()
               for parameter in model.parameters())
    optimizer.step()
    output = tmp_path / "student-fp16.onnx"
    report = export_model(model, output, height=16, width=24, themed=True)
    assert report["params"] == parameter_count(model)
    assert report["fp16_conv_tensors"] > 0
    assert report["bytes"] == output.stat().st_size <= 12_000_000
    assert report["parity"]["allclose"] is True


class SameTeacher:
    adapter_kind = "canny"

    def generate(self, source, control, *, prompt, seed):
        return source.copy()


class MismatchTeacher:
    adapter_kind = "canny"

    def generate(self, source, control, *, prompt, seed):
        return source.resize((source.width // 2, source.height // 2))


class SameIdentity:
    def similarity(self, source, teacher):
        return 1.0


def _source_entry(image="sprite.png", control="control.png", **overrides):
    entry = {
        "image": image,
        "control_image": control,
        "preset": "avatar",
        "source_kind": "photo",
        "control_kind": "canny",
        "license": "CC0-1.0",
        "source_id": "kenney-cc0",
        "source_url": "https://example.org/kenney-cc0/sprite.png",
        "license_url": "https://creativecommons.org/publicdomain/zero/1.0/",
        "attribution": "Kenney CC0",
        "identity_group": "sprite-one",
    }
    entry.update(overrides)
    return entry


def _make_source_pair(tmp_path, name="sprite", size=(64, 64), color=(245, 190, 65, 255)):
    source = Image.new("RGBA", size, color)
    draw = ImageDraw.Draw(source)
    w, h = size
    draw.ellipse((w // 5, h // 5, w * 4 // 5, h * 4 // 5), fill=(30, 65, 95, 255))
    img_name = f"{name}.png"
    ctrl_name = f"{name}-ctrl.png"
    source.save(tmp_path / img_name)
    Image.new("RGB", size, "white").save(tmp_path / ctrl_name)
    return img_name, ctrl_name


def _write_archive(tmp_path, name="training-pairs.tar", *, input_rgb=(20, 120, 140), clean_rgb=(245, 235, 210)):
    records = []
    archive = tmp_path / name
    with tarfile.open(archive, "w") as stream:
        for preset in ("avatar", "icon", "scene"):
            for split in ("train", "validation"):
                inp = np.zeros((16, 16, 4), dtype=np.uint8)
                cln = np.zeros((16, 16, 4), dtype=np.uint8)
                inp[2:14, 2:14] = (*input_rgb, 255)
                cln[2:14, 2:14] = (*clean_rgb, 255)
                files = {}
                for label, arr in (
                    ("input", inp),
                    ("clean", cln),
                    ("reference", cln),
                    ("source", cln),
                    ("teacher", cln),
                ):
                    file_name = f"{preset}-{split}-{label}.png"
                    Image.fromarray(arr).save(tmp_path / file_name)
                    stream.add(tmp_path / file_name, arcname=f"pairs/{file_name}")
                    files[label] = f"pairs/{file_name}"
                records.append({
                    "preset": preset,
                    "split": split,
                    "identity_group": f"{preset}-{split}",
                    "files": files,
                })
        payload = "\n".join(json.dumps(record) for record in records).encode()
        info = tarfile.TarInfo("pairs.jsonl")
        info.size = len(payload)
        stream.addfile(info, io.BytesIO(payload))
    return archive


def _group_for_split(target_split: str, prefix: str, seed: int = 2026) -> str:
    for i in range(500):
        candidate = f"{prefix}-{i}"
        if _split_for(candidate, seed) == target_split:
            return candidate
    raise AssertionError(f"Could not find identity group for split {target_split}")


def test_pair_tar_exact_dedupe_and_license_firewall(tmp_path):
    img, ctrl = _make_source_pair(tmp_path)
    manifest = tmp_path / "sources.jsonl"
    entry = _source_entry(img, ctrl)
    manifest.write_text("\n".join(json.dumps(entry) for _ in range(2)))
    archive = tmp_path / "pairs.tar"
    result = generate_pairs(manifest, archive, teacher=SameTeacher(), identity_scorer=SameIdentity(),
                            min_pairs=1)
    assert result["accepted"] == 1
    assert result["rejected"]["exact_pixel_duplicate"] == 1
    with tarfile.open(archive, "r:") as stream:
        member = stream.extractfile("pairs.jsonl")
        assert member is not None
        records = [json.loads(line) for line in member]
    assert records[0]["split"] in {"train", "validation", "test"}
    assert {"input", "reference", "source", "teacher", "clean"} == set(records[0]["files"])
    assert records[0]["source_kind"] == "photo"
    assert records[0]["control_kind"] == "canny"
    assert len(records[0]["control_sha256"]) == 64

    with pytest.raises(ValueError, match="missing required field"):
        _verify_source({"license": "CC0-1.0"})

    oi_entry = _source_entry(
        img,
        ctrl,
        license="CC-BY-2.0",
        source_id="open-images-v7",
        image_id="abc123def456",
        control_method=None,
    )
    manifest.write_text(json.dumps(oi_entry))
    oi_tar = tmp_path / "oi.tar"
    generate_pairs(manifest, oi_tar, teacher=SameTeacher(), identity_scorer=SameIdentity(), min_pairs=1)
    with tarfile.open(oi_tar, "r:") as stream:
        member = stream.extractfile("pairs.jsonl")
        assert member is not None
        oi_record = json.loads(member.read().decode().splitlines()[0])
    assert oi_record["image_id"] == "abc123def456"

    entry["license"] = "All Rights Reserved"
    manifest.write_text(json.dumps(entry))
    with pytest.raises(ValueError, match="outside the M6 firewall"):
        generate_pairs(manifest, tmp_path / "blocked.tar", teacher=SameTeacher(),
                       identity_scorer=SameIdentity(), min_pairs=1)


def test_pixel_art_ceiling_and_teacher_geometry_mismatch(tmp_path):
    img_big, ctrl_big = _make_source_pair(tmp_path, "big", size=(64, 64))
    manifest = tmp_path / "big.jsonl"
    manifest.write_text(json.dumps(_source_entry(img_big, ctrl_big, source_kind="pixel_art")))
    with pytest.raises(ValueError, match="1.5x downscale ceiling"):
        generate_pairs(manifest, tmp_path / "big.tar", teacher=SameTeacher(),
                       identity_scorer=SameIdentity(), min_pairs=1)

    img_ok, ctrl_ok = _make_source_pair(tmp_path, "ok", size=(48, 48))
    manifest.write_text(json.dumps(_source_entry(img_ok, ctrl_ok, source_kind="pixel_art")))
    ok_res = generate_pairs(manifest, tmp_path / "ok.tar", teacher=SameTeacher(),
                            identity_scorer=SameIdentity(), min_pairs=1)
    assert ok_res["accepted"] == 1

    manifest.write_text(json.dumps(_source_entry(img_big, ctrl_big, source_kind="photo")))
    with pytest.raises(ValueError, match="accepted 0 pairs"):
        generate_pairs(manifest, tmp_path / "mismatch.tar", teacher=MismatchTeacher(),
                       identity_scorer=SameIdentity(), min_pairs=1)

    good_img, good_ctrl = _make_source_pair(tmp_path, "good", size=(64, 64), color=(100, 150, 200, 255))

    class MixedTeacher:
        adapter_kind = "canny"
        calls = 0

        def generate(self, source, control, *, prompt, seed):
            self.calls += 1
            if self.calls == 1:
                return source.resize((32, 32))
            return source.copy()

    manifest.write_text("\n".join([
        json.dumps(_source_entry(img_big, ctrl_big, identity_group="g1")),
        json.dumps(_source_entry(good_img, good_ctrl, identity_group="g2")),
    ]))
    mixed = generate_pairs(manifest, tmp_path / "mixed.tar", teacher=MixedTeacher(),
                           identity_scorer=SameIdentity(), min_pairs=1)
    assert mixed["accepted"] == 1
    assert mixed["rejected"]["teacher_geometry_mismatch"] == 1


def test_max_pairs_and_max_attempts_budget_caps(tmp_path):
    rows = []
    for idx in range(5):
        img, ctrl = _make_source_pair(tmp_path, f"b{idx}", color=(40 + idx * 30, 120, 180, 255))
        rows.append(json.dumps(_source_entry(img, ctrl, identity_group=f"group-{idx}")))
    manifest = tmp_path / "budget.jsonl"
    manifest.write_text("\n".join(rows))

    res = generate_pairs(
        manifest, tmp_path / "cap.tar", teacher=SameTeacher(),
        identity_scorer=SameIdentity(), min_pairs=1, max_pairs=2,
    )
    assert res["accepted"] == 2
    assert res["attempts"] == 2
    assert res["stop_reason"] == "max_pairs"

    res_attempts = generate_pairs(
        manifest, tmp_path / "attempts.tar", teacher=SameTeacher(),
        identity_scorer=SameIdentity(), min_pairs=1, max_attempts=1,
    )
    assert res_attempts["accepted"] == 1
    assert res_attempts["attempts"] == 1

    with pytest.raises(ValueError, match="max_pairs must be at least 1 and >= min_pairs"):
        generate_pairs(
            manifest, tmp_path / "invalid.tar", teacher=SameTeacher(),
            identity_scorer=SameIdentity(), min_pairs=3, max_pairs=2,
        )


def test_training_loop_reports_real_v1_baseline_and_parity(tmp_path):
    torch.set_num_threads(1)

    class TinyStudent(nn.Module):
        def __init__(self):
            super().__init__()
            self.rgb = nn.Conv2d(3, 3, 1)

        def forward(self, image, preset="avatar"):
            return torch.sigmoid(self.rgb(image))

    archive = _write_archive(tmp_path)
    dino = DinoPatchDistance(TinyEncoder())
    report = train(
        archive,
        model=TinyStudent(),
        discriminator=PatchDiscriminator(channels=8),
        dino=dino,
        device=torch.device("cpu"),
        epochs=5,
        batch_size=1,
        checkpoint_dir=tmp_path / "checkpoints",
    )
    assert report["steps"] == 15
    assert 1 <= report["best_epoch"] <= 5
    assert (tmp_path / "checkpoints/student-best.pt").is_file()
    assert set(report["validation"]["by_preset"]) == {"avatar", "icon", "scene"}
    assert set(report["validation"]["by_preset"]["avatar"]) == {
        "dino", "ssim", "palette_accuracy", "ssim_floor", "structural_pass", "border_dL", "border_pass"
    }
    v1_ref = report["v1_reference"]
    gate = report["promotion_gate"]
    from ml.recalibrate_palette import recalibrate

    assert recalibrate({"training": report}) == gate
    assert gate["minimum_palette_accuracy"] == v1_ref["palette_accuracy"] - 0.02
    assert gate["pass"] == (report["validation"]["palette_accuracy"] >= gate["minimum_palette_accuracy"])
    assert v1_ref["dino"] > 0.0
    assert v1_ref["palette_accuracy"] < 1.0
    assert -1.0 <= v1_ref["ssim"] <= 1.0
    assert np.isfinite(v1_ref["ssim"])
    checkpoint = torch.load(tmp_path / "checkpoints/student-epoch-005.pt", weights_only=True)
    assert {"optimizer", "discriminator_optimizer", "scheduler", "scaler"} <= checkpoint.keys()

    model = NAFNetSmall().eval()
    onnx_report = export_model(model, tmp_path / "val.onnx", height=16, width=16, validation_archive=archive)
    assert onnx_report["parity"]["allclose"] is True
    assert onnx_report["parity"]["source"] == "validation"
    assert onnx_report["parity"]["presets_checked"] == ["avatar", "icon", "scene"]


def test_sparse_ssim_and_nonfinite_rejection(tmp_path):
    darkest = torch.from_numpy(brand()[0].copy()).float() / 255
    ref = torch.zeros(4, 16, 16)
    ref[:3, 6:10, 6:10] = darkest[:, None, None]
    ref[3, 6:10, 6:10] = 1.0
    _, score = _project_and_ssim(ref[:3], ref, "avatar")
    assert np.isfinite(score) and score == pytest.approx(1.0)

    class NaNStudent(nn.Module):
        def forward(self, image, preset="avatar"):
            return torch.full_like(image, float("nan"))

    archive = _write_archive(tmp_path, name="nan.tar")
    dino = DinoPatchDistance(TinyEncoder())
    palette = torch.from_numpy(brand().copy()).float() / 255
    with PairTarDataset(archive, "validation") as val, pytest.raises(ValueError, match="Non-finite"):
        evaluate(NaNStudent(), val, dino, torch.device("cpu"), palette)


def test_pair_tar_dataset_indexes_once_and_reuses_handle(tmp_path, monkeypatch):
    archive = _write_archive(tmp_path, name="reuse.tar")
    real_open = tarfile.open
    calls = 0

    def counting_open(*args, **kwargs):
        nonlocal calls
        calls += 1
        return real_open(*args, **kwargs)

    monkeypatch.setattr(tarfile, "open", counting_open)
    with PairTarDataset(archive, "train") as dataset:
        assert calls == 1
        for i in range(len(dataset)):
            _ = dataset[i]
        for i in range(len(dataset)):
            _ = dataset[i]
        assert calls == 2


def test_lpips_manifest_validation_and_factory_allowlist(tmp_path, monkeypatch):
    bundle = tmp_path / "lpips.pt"
    bundle.write_bytes(b"weights")
    digest = hashlib.sha256(b"weights").hexdigest()
    manifest_path = tmp_path / "lpips.json"

    def write_manifest(**overrides):
        data = {
            "license": "Apache-2.0",
            "training_data": "synthetic-cc0",
            "training_data_license": "CC0-1.0",
            "source_url": "https://example.org/lpips",
            "sha256": digest,
            "factory": "ml.lpips_factory:build_vgg16_features",
        }
        data.update(overrides)
        manifest_path.write_text(json.dumps(data))

    write_manifest(training_data="")
    with pytest.raises(ValueError, match="non-empty training_data"):
        verify_lpips_bundle(bundle, manifest_path)

    imported = False

    def fail_import(name):
        nonlocal imported
        imported = True
        raise AssertionError(f"should not import {name}")

    monkeypatch.setattr(importlib, "import_module", fail_import)
    for bad_factory in ("os:system", "subprocess:run", "evil.module:build"):
        write_manifest(factory=bad_factory)
        with pytest.raises(ValueError, match="allowlist"):
            load_lpips(bundle, manifest_path, torch.device("cpu"))
    assert not imported


def _dir_manifest(directory, manifest_path, license_id, **extra):
    directory.mkdir(parents=True, exist_ok=True)
    file_path = directory / "weights.bin"
    payload = b"dummy-model-bytes"
    file_path.write_bytes(payload)
    manifest = {
        "license": license_id,
        "files": [{"path": "weights.bin", "sha256": hashlib.sha256(payload).hexdigest()}],
        **extra,
    }
    manifest_path.write_text(json.dumps(manifest))


def test_preflight_shared_validation(tmp_path, monkeypatch):
    base = tmp_path / "base"
    base_manifest = tmp_path / "base.json"
    _dir_manifest(base, base_manifest, "CreativeML Open RAIL++-M", use_restrictions_included=True)
    adapter = tmp_path / "adapter"
    adapter_manifest = tmp_path / "adapter.json"
    _dir_manifest(adapter, adapter_manifest, "Apache-2.0")
    unet = tmp_path / "unet.safetensors"
    unet.write_bytes(b"unet")
    Path(str(unet) + ".license.json").write_text(json.dumps({
        "artifact": "unet",
        "source_url": "https://example.org/unet",
        "revision": "rev1",
        "sha256": hashlib.sha256(b"unet").hexdigest(),
        "license": "CreativeML Open RAIL++-M",
        "use_restrictions_included": True,
    }))
    dino = tmp_path / "dino"
    dino_manifest = tmp_path / "dino.json"
    _dir_manifest(dino, dino_manifest, "Apache-2.0", model="DINOv2-S/14", training_data="LVD-142M")
    lpips = tmp_path / "lpips.pt"
    lpips.write_bytes(b"lpips")
    lpips_manifest = tmp_path / "lpips.json"
    lpips_manifest.write_text(json.dumps({
        "license": "MIT",
        "training_data": "cc0-corpus",
        "training_data_license": "CC0-1.0",
        "source_url": "https://example.org/lpips",
        "sha256": hashlib.sha256(b"lpips").hexdigest(),
        "factory": "json:loads",
    }))
    monkeypatch.setattr("ml.train_student.ALLOWED_LPIPS_FACTORIES", frozenset({"json:loads"}))

    teacher_cfg = tmp_path / "teacher.json"
    teacher_cfg.write_text(json.dumps({
        "kind": "sdxl-lightning-4step-t2i-adapter",
        "base_dir": "base",
        "base_license_manifest": "base.json",
        "unet_checkpoint": "unet.safetensors",
        "adapter_dir": "adapter",
        "adapter_license_manifest": "adapter.json",
        "adapter_kind": "depth",
    }))
    sources = tmp_path / "sources.jsonl"
    cfg = tmp_path / "config.json"
    cfg.write_text(json.dumps({
        "source_manifest": "sources.jsonl",
        "teacher_config": "teacher.json",
        "dinov2_bundle": "dino",
        "dinov2_manifest": "dino.json",
        "lpips_bundle": "lpips.pt",
        "lpips_manifest": "lpips.json",
        "min_pairs": 1,
        "seed": 2026,
    }))

    img, ctrl = _make_source_pair(tmp_path, "depth0")
    sources.write_text(json.dumps(_source_entry(img, ctrl, control_kind="depth")))
    with pytest.raises(ValueError, match="derivation provenance"):
        preflight(cfg)

    sources.write_text(json.dumps(_source_entry(img, ctrl, control_kind="depth", control_method="midas-mit")))
    with pytest.raises(ValueError, match="missing preset"):
        preflight(cfg)

    rows = []
    for preset in ("avatar", "icon", "scene"):
        t_img, t_ctrl = _make_source_pair(tmp_path, f"{preset}-tr", color=(10 + len(preset) * 10, 50, 90, 255))
        rows.append(json.dumps(_source_entry(
            t_img, t_ctrl, preset=preset, control_kind="depth", control_method="midas-mit",
            identity_group=_group_for_split("train", preset),
        )))
    sources.write_text("\n".join(rows))
    with pytest.raises(ValueError, match="no 'validation' identity groups"):
        preflight(cfg)

    for idx, preset in enumerate(("avatar", "icon", "scene")):
        v_img, v_ctrl = _make_source_pair(tmp_path, f"{preset}-va", color=(150 + idx * 20, 80, 40, 255))
        rows.append(json.dumps(_source_entry(
            v_img, v_ctrl, preset=preset, control_kind="depth", control_method="midas-mit",
            identity_group=_group_for_split("validation", preset),
        )))
    sources.write_text("\n".join(rows))
    # Rejected sources must not contribute to coverage or change later seed positions.
    cfg.write_text(json.dumps({**json.loads(cfg.read_text()), "source_blacklist": [2032]}))
    sources.write_text("\n".join([*rows, rows[0], json.dumps(_source_entry(image_id="70cda03d3facb77f"))]))
    result = preflight(cfg)
    assert result["source_blacklist"] == [2032, 2033]
    assert result["source_rows"] == 6
    assert result["status"] == "PREFLIGHT_PASS"
    assert result["splits"]["train"] == 3
    assert result["splits"]["validation"] == 3
    assert result["gpu_allocated"] is False


@pytest.mark.parametrize("theme,stage", [("medieval", "portrait"), ("darkfantasy", "body")])
def test_c1_pair_archive_uses_audited_candidate(tmp_path, theme, stage):
    class Teacher:
        adapter_kind = "canny"

        def generate_audited(self, source, requested, seed, deadline):
            assert requested == stage and deadline is not None
            return source, {"chosen": seed + 2, "stage": stage}

    teacher = Teacher()
    teacher.theme = theme
    row = _source_entry(*_make_source_pair(tmp_path), stage=stage)
    manifest = tmp_path / "sources.jsonl"
    manifest.write_text(json.dumps(row))
    target = tmp_path / "pairs.tar"
    report = generate_pairs(
        manifest, target, teacher=teacher, identity_scorer=None, theme=theme,
        max_seconds=60, max_attempts=1, max_pairs=1, min_pairs=1, ssim_floors={"avatar": .5},
    )
    assert report["accepted"] == 1
    with tarfile.open(target) as archive:
        record = json.loads(archive.extractfile("pairs.jsonl").read())
    assert record["theme_id"] == theme and record["identity_audit"]["stage"] == stage
    assert record["seed"] == 2028


@pytest.mark.parametrize("edge", range(4))
def test_border_delta_detects_each_seam_without_sign_cancellation(edge):
    from ml.themes.identity import border_delta

    lightness = np.full((8, 8), 0.5)
    lightness[0, ::2] += 0.04
    lightness[0, 1::2] -= 0.04
    assert border_delta(np.rot90(lightness, edge)) == pytest.approx(0.04)


@pytest.mark.parametrize("limit", ["max_pairs", "max_attempts", "max_seconds"])
def test_c1_single_seed_accounting_and_caps(tmp_path, limit):
    from ml.gen_pairs import IdentityRejected

    seeds = []

    class Teacher:
        theme = "medieval"
        adapter_kind = "canny"
        seeds_per_attempt = 1

        def generate_audited(self, source, stage, seed, deadline):
            seeds.append(seed)
            if len(seeds) == 1:
                raise IdentityRejected("below cosine floor")
            if limit == "max_seconds" and len(seeds) == 3:
                assert deadline is not None
                raise TimeoutError
            return source, {"chosen": seed, "stage": stage}

    manifest = tmp_path / "sources.jsonl"
    manifest.write_text("\n".join(
        json.dumps(_source_entry(*_make_source_pair(tmp_path, f"pair{i}"))) for i in range(4)
    ))
    report = generate_pairs(
        manifest, tmp_path / "pairs.tar", teacher=Teacher(), identity_scorer=None,
        theme="medieval", min_pairs=1, max_pairs=1 if limit == "max_pairs" else 4,
        max_attempts=2 if limit == "max_attempts" else 4, max_seconds=60,
        ssim_floors={"avatar": 0.5},
    )
    assert seeds == ([2026, 2027, 2028] if limit == "max_seconds" else [2026, 2027])
    assert report["attempts"] == len(seeds)
    assert report["accepted"] == 1 and report["rejected"] == {"identity_audit": 1}
    assert report["stop_reason"] == limit


def test_candidate_visibility_and_training_isolation(tmp_path, monkeypatch):
    import shutil
    from types import SimpleNamespace

    from ml.themes import hero
    from ml.themes.identity import IdentityQualityError
    from work.c1.candidate_sheet import sheet

    palette = {"skin": [0.5, 0, 0], "hair": [0.2, 0, 0]}
    debug = tmp_path / "NOT_FOR_TRAINING"
    archive = tmp_path / "pairs.tar"
    manifest = tmp_path / "sources.jsonl"
    row = _source_entry(*_make_source_pair(tmp_path))

    class Teacher:
        theme = "medieval"
        adapter_kind = "canny"
        seeds_per_attempt = 1

        def generate_audited(self, source, stage, seed, deadline, *, debug_dir, attempt):
            def remove(raw, theme, *, stats):
                if attempt == 3:
                    raise IdentityQualityError("blob_crop")
                stats["purge_fraction"] = 0.0
                return raw.convert("RGBA")

            def inspect(image, paths):
                if attempt == 2 and image is not source:
                    raise IdentityQualityError("expected one face")
                return image, palette, image

            class Pipe:
                def set_ip_adapter_scale(self, scale):
                    pass

                def __call__(self, **kwargs):
                    return SimpleNamespace(images=source.convert("RGB"))

            monkeypatch.setattr(hero, "remove_key", remove)
            monkeypatch.setattr(hero, "analyze", inspect)
            monkeypatch.setattr(hero, "decode_latents", lambda pipe, image: image)
            plan = {"theme_id": self.theme, "lora_config": {"trigger": "test", "prompt_style": "test"}}
            scorer = SimpleNamespace(similarity=lambda a, b: 0.4 if attempt == 1 else 0.95)
            return hero.render_stages(
                Pipe(), plan, source, source, scorer, {}, "cpu", seed, stage, deadline,
                seeds_per_attempt=1, debug_dir=debug_dir, attempt=attempt,
            )[stage]

    def run(count, directory):
        manifest.write_text((json.dumps(row) + "\n") * count)
        return generate_pairs(
            manifest, archive, teacher=Teacher(), identity_scorer=None, theme="medieval",
            min_pairs=1, debug_dir=directory,
            ssim_floors=json.loads(Path("work/c1/c1_config.json").read_text())["pair_ssim_floors"],
        )

    with pytest.raises(ValueError, match="accepted 0 pairs"):
        run(3, tmp_path / "all-rejected")
    assert not archive.exists()
    report = run(5, debug)
    assert report["accepted"] == 1
    assert report["rejected"] == {"identity_audit": 3, "exact_pixel_duplicate": 1}
    root = debug / "medieval"
    for n in range(1, 6):
        folder = root / f"{n:04d}"
        stem = folder / f"{2025+n}-portrait"
        audit = json.loads(stem.with_suffix(".json").read_text())
        assert audit["usage"] == "NOT_FOR_TRAINING"
        assert stem.with_suffix(".png").exists() == (n != 3)
        assert stem.with_suffix(".raw.png").exists() == (n in (2, 3))
        if n == 1:
            assert not audit["pass"] and audit["cosine"] == 0.4
        if n in (2, 3):
            assert audit["error"] == ("expected one face" if n == 2 else "blob_crop")
        decision = json.loads((folder / "decision.json").read_text())
        assert decision["accepted"] == (n == 4)
    with tarfile.open(archive) as tar:
        record = json.loads(tar.extractfile("pairs.jsonl").read())
        assert set(tar.getnames()) == {"pairs.jsonl", *record["files"].values()}
        assert b"NOT_FOR_TRAINING" not in archive.read_bytes()
    bundle = Path(shutil.make_archive(str(debug), "zip", debug))
    assert sheet(bundle, tmp_path / "sheet.png") == 5


@pytest.mark.parametrize("theme", ["medieval", "darkfantasy"])
def test_c1_projected_theme_and_source_blacklist(tmp_path, theme):
    from ml.gen_pairs import PALETTES
    from ml.train_student import _palette_accuracy, _palette_tensor

    cfg = json.loads(Path("work/c1/c1_config.json").read_text())
    assert cfg["target_mode"] == "projected_theme"
    assert cfg["source_blacklist"] == [2037, 2038, 2294, 2312, 2457]
    image, control = _make_source_pair(tmp_path)
    sprite = Image.new("RGBA", (64, 64))
    draw = ImageDraw.Draw(sprite)
    draw.rectangle((8, 8, 55, 55), fill="#624960")
    draw.ellipse((16, 16, 48, 48), fill="#e1bc87")
    sprite.save(tmp_path / image)
    manifest = tmp_path / "sources.jsonl"
    manifest.write_text((json.dumps(_source_entry(image, control)) + "\n") * 3)
    calls = []

    class Teacher:
        adapter_kind = "canny"
        seeds_per_attempt = 1

        def generate_audited(self, source, stage, seed, deadline, **debug):
            calls.append(seed)
            return sprite, {"chosen": seed, "stage": stage}

    teacher = Teacher()
    teacher.theme = theme

    def generate(name, **kwargs):
        archive = tmp_path / name
        report = generate_pairs(
            manifest, archive, teacher=teacher, identity_scorer=None, theme=theme,
            min_pairs=1, max_attempts=1, seed=2037, source_blacklist=cfg["source_blacklist"],
            ssim_floors=cfg["pair_ssim_floors"], **kwargs,
        )
        assert report["attempts"] == report["accepted"] == 1
        assert report["rejected"] == {"source_blacklist": 2}
        with tarfile.open(archive) as tar:
            record = json.loads(tar.extractfile("pairs.jsonl").read())
            assert record["seed"] == 2039 and record["theme_id"] == theme
            return {key: tar.extractfile(path).read() for key, path in record["files"].items()}

    actual = generate("projected.tar", debug_dir=tmp_path / "debug")
    previous = generate("v1.tar", target_mode="v1")
    assert calls == [2039, 2039]
    assert actual.keys() == {"clean", "teacher", "reference", "input", "source"}
    assert [key for key in actual if actual[key] != previous[key]] == ["clean"]
    assert Image.open(io.BytesIO(actual["teacher"])).tobytes() == sprite.tobytes()
    target = np.array(Image.open(io.BytesIO(actual["clean"])))
    assert target.shape == (32, 32, 4)
    assert set(np.unique(target[..., 3])) == {0, 255}
    table = brand(PALETTES[theme])
    assert np.array_equal(target[5, 4, :3], table[0])
    visible = target[..., 3] == 255
    # Independent exact byte lookup. Nearest-index agreement alone permits off-table RGB.
    matches = (target[:, :, None, :3] == table).all(-1)
    assert matches[visible].any(-1).all()
    expected = torch.from_numpy(table[matches.argmax(-1)]).permute(2, 0, 1)[None].float() / 255
    rgba = torch.from_numpy(target).permute(2, 0, 1)[None].float() / 255
    palette = _palette_tensor(torch.device("cpu"), theme)
    assert _palette_accuracy(rgba, expected, rgba[:, 3:], palette) == 1.0


def test_source_blacklist_survives_reordering_and_blocks_diagnostics(tmp_path):
    from ml.source_hygiene import BLOCKED

    rows = []
    for image_id, digest in BLOCKED.values():
        rows.extend([_source_entry(image_id=image_id), _source_entry(pixel_sha256={"source": digest})])
    manifest = tmp_path / "sources.jsonl"
    manifest.write_text("\n".join(map(json.dumps, rows)))
    with pytest.raises(ValueError, match="source_blacklist"):
        generate_pairs(
            manifest, tmp_path / "pairs.tar", teacher=None, identity_scorer=None,
            min_pairs=1, seed=9000, debug_dir=tmp_path / "debug",
        )
    assert not (tmp_path / "debug").exists()
    assert not (tmp_path / "pairs.tar").exists()
    for row in rows:
        with pytest.raises(ValueError, match="source_blacklist"):
            _verify_source(row)


def test_agreement_anchor_exact_visible_and_empty():
    from ml.losses import oklab_l1

    prediction = torch.rand(1, 3, 8, 8, requires_grad=True)
    source = torch.zeros_like(prediction)
    alpha = torch.ones_like(source[:, :1])
    palette = torch.tensor([[0., 0., 0.], [1., 1., 1.]])

    def anchor(target):
        return distillation_loss(
            prediction, target, source=source, alpha=alpha, epoch=0,
            dino=nn.L1Loss(), discriminator=nn.Identity(), palette=palette,
        )["anchor"]

    torch.testing.assert_close(anchor(source), oklab_l1(prediction, source))
    different = source.clone()
    different[:, 0] += 1 / 255
    assert anchor(different).item() == 0
    different[:, :, 0] = 0
    alpha[:, :, 0, 1:] = 0
    torch.testing.assert_close(
        anchor(different), oklab_l1(prediction[:, :, :1, :1], source[:, :, :1, :1])
    )
    anchor(different).backward()
    assert prediction.grad[:, :, 1:].count_nonzero() == 0
    assert prediction.grad[:, :, :, 1:].count_nonzero() == 0


def test_off_lattice_counts_only_visible_pixels():
    from ml.train_student import _palette_metrics

    palette = torch.tensor([[0., 0., 0.], [1., 1., 1.]])
    rgb = torch.tensor([0., 0.5, 0.5]).expand(1, 3, 1, 3)
    alpha = torch.tensor([[[[1., 1., 0.]]]])
    assert _palette_metrics(rgb, rgb, alpha, palette) == (1.0, 0.5)
