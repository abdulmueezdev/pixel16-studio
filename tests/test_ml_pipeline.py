from __future__ import annotations

import io
import json
import tarfile

import numpy as np
import pytest
import torch
from PIL import Image, ImageDraw
from torch import nn

from engine.color import brand
from ml.export_onnx import export_model
from ml.gen_pairs import generate_pairs
from ml.losses import LPIPSFeatureDistance, PatchDiscriminator, distillation_loss
from ml.model import NAFNetSmall, parameter_count
from ml.train_student import train


class TinyLPIPSFeatures(nn.Module):
    def __init__(self):
        super().__init__()
        self.first = nn.Conv2d(3, 8, 3, padding=1)
        self.second = nn.Conv2d(8, 8, 3, padding=1)

    def forward(self, image):
        first = torch.relu(self.first(image))
        return [first, torch.relu(self.second(torch.nn.functional.avg_pool2d(first, 2)))]


def test_nafnet_small_parameters_and_preset_shapes():
    torch.set_num_threads(1)
    model = NAFNetSmall().eval()
    count = parameter_count(model)
    assert 4_000_000 <= count <= 5_000_000
    assert abs(count - 4_460_000) < 350_000
    assert all(isinstance(module.norm, nn.LayerNorm) for module in model.modules()
               if module.__class__.__name__ == "LayerNorm2d")
    image = torch.rand(1, 3, 17, 19)
    with torch.inference_mode():
        outputs = [model(image, preset) for preset in ("avatar", "icon", "scene")]
    assert all(output.shape == image.shape for output in outputs)
    ids = torch.tensor([0, 1, 2])
    batch = torch.rand(3, 3, 16, 24)
    with torch.inference_mode():
        assert model(batch, ids).shape == batch.shape


def test_all_five_loss_terms_backpropagate_finite_gradients():
    torch.set_num_threads(1)
    prediction = torch.rand(2, 3, 24, 24, requires_grad=True)
    target = torch.rand(2, 3, 24, 24)
    palette = torch.from_numpy(brand().copy()).float() / 255
    lpips = LPIPSFeatureDistance(TinyLPIPSFeatures(), [torch.ones(8), torch.ones(8)])
    discriminator = PatchDiscriminator(channels=8)
    terms = distillation_loss(prediction, target, lpips=lpips, discriminator=discriminator,
                              palette=palette)
    assert set(terms) == {"oklab", "lpips", "patchgan", "sobel", "palette", "total"}
    for name in ("oklab", "lpips", "patchgan", "sobel", "palette"):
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
    lpips = LPIPSFeatureDistance(TinyLPIPSFeatures(), [torch.ones(8), torch.ones(8)])
    palette = torch.from_numpy(brand().copy()).float() / 255
    inputs = torch.rand(1, 3, 16, 24)
    target = torch.rand_like(inputs)
    optimizer = torch.optim.AdamW(model.parameters(), lr=2e-4)
    optimizer.zero_grad(set_to_none=True)
    loss = distillation_loss(model(inputs, "avatar"), target, lpips=lpips,
                             discriminator=discriminator, palette=palette)["total"]
    loss.backward()
    assert all(parameter.grad is None or torch.isfinite(parameter.grad).all()
               for parameter in model.parameters())
    optimizer.step()
    output = tmp_path / "student-fp16.onnx"
    report = export_model(model, output, height=16, width=24)
    assert report["params"] == parameter_count(model)
    assert report["fp16_conv_tensors"] > 0
    assert report["bytes"] == output.stat().st_size
    assert report["parity"]["allclose"] is True


class SameTeacher:
    adapter_kind = "canny"

    def generate(self, source, control, *, prompt, seed):
        return source.copy()


class SameIdentity:
    def similarity(self, source, teacher):
        return 1.0


def test_pair_tar_exact_dedupe_and_license_firewall(tmp_path):
    source = Image.new("RGBA", (64, 64), (245, 190, 65, 255))
    ImageDraw.Draw(source).ellipse((12, 12, 52, 52), fill=(30, 65, 95, 255))
    source.save(tmp_path / "sprite.png")
    Image.new("RGB", (64, 64), "white").save(tmp_path / "control.png")
    manifest = tmp_path / "sources.jsonl"
    entry = {"image": "sprite.png", "control_image": "control.png", "preset": "avatar",
             "control_kind": "canny", "license": "CC0-1.0", "source_id": "kenney-cc0",
             "identity_group": "sprite-one"}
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
    assert {"input", "source", "teacher", "clean"} == set(records[0]["files"])
    entry["license"] = "All Rights Reserved"
    manifest.write_text(json.dumps(entry))
    with pytest.raises(ValueError, match="outside the M6 firewall"):
        generate_pairs(manifest, tmp_path / "blocked.tar", teacher=SameTeacher(),
                       identity_scorer=SameIdentity(), min_pairs=1)


def test_training_loop_reports_all_preset_floors_and_saves_resumable_state(tmp_path):
    torch.set_num_threads(1)

    class TinyStudent(nn.Module):
        def __init__(self):
            super().__init__()
            self.rgb = nn.Conv2d(3, 3, 1)

        def forward(self, image, preset="avatar"):
            return torch.sigmoid(self.rgb(image))

    records = []
    archive = tmp_path / "training-pairs.tar"
    with tarfile.open(archive, "w") as stream:
        for preset in ("avatar", "icon", "scene"):
            for split in ("train", "validation"):
                name = f"{preset}-{split}.png"
                image = Image.fromarray(np.full((16, 16, 4), 255, dtype=np.uint8))
                image.save(tmp_path / name)
                stream.add(tmp_path / name, arcname=f"pairs/{name}")
                records.append({
                    "preset": preset,
                    "split": split,
                    "files": {key: f"pairs/{name}" for key in ("input", "clean", "source", "teacher")},
                })
        payload = "\n".join(json.dumps(record) for record in records).encode()
        info = tarfile.TarInfo("pairs.jsonl")
        info.size = len(payload)
        stream.addfile(info, io.BytesIO(payload))

    lpips = LPIPSFeatureDistance(TinyLPIPSFeatures(), [torch.ones(8), torch.ones(8)])
    report = train(
        archive,
        model=TinyStudent(),
        discriminator=PatchDiscriminator(channels=8),
        lpips=lpips,
        device=torch.device("cpu"),
        epochs=5,
        batch_size=1,
        checkpoint_dir=tmp_path / "checkpoints",
    )
    assert report["steps"] == 15
    assert set(report["validation"]["by_preset"]) == {"avatar", "icon", "scene"}
    assert set(report["validation"]["by_preset"]["avatar"]) == {
        "lpips", "ssim", "palette_accuracy", "ssim_floor", "structural_pass"
    }
    checkpoint = torch.load(tmp_path / "checkpoints/student-epoch-005.pt", weights_only=True)
    assert {"optimizer", "discriminator_optimizer", "scheduler", "scaler"} <= checkpoint.keys()
