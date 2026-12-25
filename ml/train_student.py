"""Train the M6 student from the single generated pair tar archive."""

from __future__ import annotations

import argparse
import hashlib
import importlib
import json
import random
import tarfile
from collections import defaultdict
from contextlib import nullcontext
from pathlib import Path
from typing import TypedDict

import numpy as np
import torch
from PIL import Image
from torch.utils.data import Dataset

from engine.color import brand
from engine.spatial import SSIM_FLOORS
from ml.losses import (
    LPIPSFeatureDistance,
    PatchDiscriminator,
    distillation_loss,
    patchgan_discriminator_loss,
)
from ml.model import PRESETS, NAFNetSmall


class Pair(TypedDict):
    preset: str
    input: torch.Tensor
    clean: torch.Tensor


class PairTarDataset(Dataset):
    """Lazy tar reader; it never extracts untrusted archive paths to disk."""

    def __init__(self, archive: str | Path, split: str) -> None:
        self.archive = str(archive)
        with tarfile.open(self.archive, "r:") as stream:
            member = stream.extractfile("pairs.jsonl")
            if member is None:
                raise ValueError("dataset tar has no pairs.jsonl")
            self.records = [json.loads(line) for line in member.read().decode().splitlines() if line]
        self.records = [record for record in self.records if record.get("split") == split]
        if not self.records:
            raise ValueError(f"dataset has no {split!r} rows")
        for record in self.records:
            if not {"input", "clean", "source", "teacher"}.issubset(record["files"]):
                raise ValueError("pair metadata is missing a required image")

    def __len__(self) -> int:
        return len(self.records)

    def __getitem__(self, index: int) -> Pair:
        record = self.records[index]
        result: dict[str, torch.Tensor] = {}
        with tarfile.open(self.archive, "r:") as stream:
            for name in ("input", "clean"):
                data = stream.extractfile(record["files"][name])
                if data is None:
                    raise ValueError(f"missing {name} image in dataset tar")
                with Image.open(data) as image:
                    rgba = np.asarray(image.convert("RGBA"), dtype=np.uint8).copy()
                tensor = torch.from_numpy(rgba).permute(2, 0, 1).float() / 255
                result[name] = tensor
        if result["input"].shape != result["clean"].shape:
            raise ValueError("input and clean native grids must match")
        return Pair(preset=record["preset"], input=result["input"], clean=result["clean"])


def verify_lpips_bundle(path: str | Path, manifest_path: str | Path) -> dict:
    path = Path(path)
    manifest = json.loads(Path(manifest_path).read_text())
    if manifest.get("license") not in {"MIT", "Apache-2.0", "BSD-2-Clause", "BSD-3-Clause", "CC0-1.0"}:
        raise ValueError("LPIPS feature weights must have an allowlisted license")
    if any(banned.lower() in str(manifest.get("training_data", "")).lower()
           for banned in ("imagenet", "ffhq", "celeba", "rmbg", "animegan", "wuzongwei", "pixel-art-xl")):
        raise ValueError("LPIPS feature lineage includes a prohibited dataset")
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    if (manifest.get("sha256") != digest or not manifest.get("source_url")
            or not manifest.get("factory") or manifest.get("training_data_license") not in
            {"MIT", "Apache-2.0", "BSD-2-Clause", "BSD-3-Clause", "CC0-1.0"}):
        raise ValueError("LPIPS feature manifest must include verified source and SHA-256")
    return manifest


def load_lpips(path: str | Path, manifest_path: str | Path, device: torch.device):
    manifest = verify_lpips_bundle(path, manifest_path)
    module_name, separator, factory_name = manifest["factory"].partition(":")
    if not separator:
        raise ValueError("LPIPS factory must use module.path:callable syntax")
    factory = getattr(importlib.import_module(module_name), factory_name)
    features = factory()
    weights = torch.load(path, map_location="cpu", weights_only=True)
    if not isinstance(weights, dict) or not {"feature_state_dict", "channel_weights"}.issubset(weights):
        raise ValueError("LPIPS bundle must contain feature_state_dict and channel_weights")
    features.load_state_dict(weights["feature_state_dict"], strict=True)
    features.to(device).eval()
    channel_weights = [torch.as_tensor(value, dtype=torch.float32) for value in weights["channel_weights"]]
    return LPIPSFeatureDistance(features, channel_weights).to(device)


def _autocast(device: torch.device):
    if device.type != "cuda":
        return nullcontext(), None
    device_name = torch.cuda.get_device_name(device).upper()
    dtype = torch.bfloat16 if "L4" in device_name else torch.float16
    return torch.autocast("cuda", dtype=dtype), dtype


def _as_rgb(batch: torch.Tensor) -> torch.Tensor:
    return batch[:, :3].contiguous()


def _palette_tensor(device: torch.device) -> torch.Tensor:
    return torch.from_numpy(brand().copy()).to(device=device, dtype=torch.float32) / 255


def _ssim_batch(prediction: torch.Tensor, target: torch.Tensor, alpha: torch.Tensor) -> float:
    weights = prediction.new_tensor([0.2126, 0.7152, 0.0722]).view(1, 3, 1, 1)
    x = (_as_rgb(prediction) * weights).sum(1, keepdim=True)
    y = (_as_rgb(target) * weights).sum(1, keepdim=True)
    if x.shape[-2] < 7 or x.shape[-1] < 7:
        return float("nan")
    mu_x, mu_y = torch.nn.functional.avg_pool2d(x, 7, 1), torch.nn.functional.avg_pool2d(y, 7, 1)
    ex2 = torch.nn.functional.avg_pool2d(x.square(), 7, 1)
    ey2 = torch.nn.functional.avg_pool2d(y.square(), 7, 1)
    exy = torch.nn.functional.avg_pool2d(x * y, 7, 1)
    cov = exy - mu_x * mu_y
    var = ex2 + ey2 - mu_x.square() - mu_y.square()
    score = ((2 * mu_x * mu_y + 0.0001) * (2 * cov + 0.0009)) / (
        (mu_x.square() + mu_y.square() + 0.0001) * (var + 0.0009)
    )
    valid = torch.nn.functional.avg_pool2d(alpha, 7, 1) > 0.5
    values = score[valid]
    return float(values.mean().clamp(-1, 1).item()) if values.numel() else float("nan")


def _palette_accuracy(prediction: torch.Tensor, target: torch.Tensor, alpha: torch.Tensor, palette: torch.Tensor):
    from ml.losses import rgb_to_oklab

    pred_lab = rgb_to_oklab(_as_rgb(prediction)).permute(0, 2, 3, 1)
    target_lab = rgb_to_oklab(_as_rgb(target)).permute(0, 2, 3, 1)
    palette_lab = rgb_to_oklab(palette.T[None, :, :, None]).squeeze(0).squeeze(-1).T
    pred_id = (pred_lab.unsqueeze(-2) - palette_lab).square().sum(-1).argmin(-1)
    target_id = (target_lab.unsqueeze(-2) - palette_lab).square().sum(-1).argmin(-1)
    visible = alpha[:, 0] > 0.5
    return float((pred_id[visible] == target_id[visible]).float().mean().item())


@torch.inference_mode()
def evaluate(model, dataset: PairTarDataset, lpips, device: torch.device, palette: torch.Tensor):
    model.eval()
    values: dict[str, dict[str, list[float]]] = defaultdict(lambda: defaultdict(list))
    for index in range(len(dataset)):
        row = dataset[index]
        source = row["input"].unsqueeze(0).to(device)
        target = row["clean"].unsqueeze(0).to(device)
        prediction = model(_as_rgb(source), row["preset"])
        truth = _as_rgb(target)
        alpha = target[:, 3:4]
        values[row["preset"]]["lpips"].append(float(lpips(prediction.float(), truth.float()).item()))
        values[row["preset"]]["ssim"].append(_ssim_batch(prediction.float(), truth.float(), alpha))
        values[row["preset"]]["palette_accuracy"].append(
            _palette_accuracy(prediction.float(), truth.float(), alpha, palette)
        )
    missing = set(PRESETS) - set(values)
    if missing:
        raise ValueError(f"held-out split is missing preset(s): {', '.join(sorted(missing))}")
    by_preset = {}
    for preset in PRESETS:
        scores = {name: float(np.nanmean(items)) for name, items in values[preset].items()}
        scores["ssim_floor"] = SSIM_FLOORS[preset]
        scores["structural_pass"] = scores["ssim"] >= SSIM_FLOORS[preset]
        by_preset[preset] = scores
    return {
        "by_preset": by_preset,
        "structural_gate_pass": all(scores["structural_pass"] for scores in by_preset.values()),
        "lpips": float(np.mean([scores["lpips"] for scores in by_preset.values()])),
        "ssim": float(np.mean([scores["ssim"] for scores in by_preset.values()])),
        "palette_accuracy": float(np.mean([scores["palette_accuracy"] for scores in by_preset.values()])),
    }


def _augment(source: torch.Tensor, target: torch.Tensor, *, rng: random.Random, palette: torch.Tensor):
    if rng.random() < 0.5:
        source, target = source.flip(-1), target.flip(-1)
    # Exact palette entry swaps: any matched byte-valued swatch stays on-table.
    if rng.random() < 0.15:
        left, right = rng.sample(range(len(palette)), 2)
        a = (palette[left] * 255).round().to(torch.uint8)
        b = (palette[right] * 255).round().to(torch.uint8)
        def swap(image):
            pixels = (image[:3] * 255).round().to(torch.uint8)
            is_a = (pixels == a[:, None, None]).all(0)
            is_b = (pixels == b[:, None, None]).all(0)
            swapped = pixels.clone()
            swapped[:, is_a], swapped[:, is_b] = b[:, None], a[:, None]
            result = image.clone()
            result[:3] = swapped.float() / 255
            return result
        source, target = swap(source), swap(target)
    # Integer crop and nearest expansion preserve the pixel lattice exactly.
    if rng.random() < 0.15 and min(target.shape[-2:]) >= 12:
        h, w = target.shape[-2:]
        margin_y, margin_x = rng.randrange(0, max(1, h // 10)), rng.randrange(0, max(1, w // 10))
        top = rng.randrange(0, margin_y + 1) if margin_y else 0
        left = rng.randrange(0, margin_x + 1) if margin_x else 0
        bottom, right = h - (margin_y - top), w - (margin_x - left)
        def crop_expand(image):
            cropped = image[:, top:bottom, left:right]
            return torch.nn.functional.interpolate(
                cropped.unsqueeze(0), size=(h, w), mode="nearest"
            ).squeeze(0)
        source, target = crop_expand(source), crop_expand(target)
    return source, target


def train(
    archive: str | Path,
    *,
    model: torch.nn.Module,
    discriminator: PatchDiscriminator,
    lpips,
    device: torch.device,
    epochs: int,
    batch_size: int,
    checkpoint_dir: str | Path,
    seed: int = 2026,
    learning_rate: float = 2e-4,
    resume_checkpoint: dict | None = None,
) -> dict:
    if epochs < 1 or batch_size < 1:
        raise ValueError("epochs and batch size must be positive")
    torch.manual_seed(seed)
    rng = random.Random(seed)
    dataset = PairTarDataset(archive, "train")
    validation = PairTarDataset(archive, "validation")
    model.to(device)
    discriminator.to(device)
    lpips.to(device)
    autocast, amp_dtype = _autocast(device)
    scaler = torch.amp.GradScaler(
        "cuda", enabled=device.type == "cuda" and amp_dtype is torch.float16
    )
    palette = _palette_tensor(device)
    optimizer = torch.optim.AdamW(model.parameters(), lr=learning_rate, weight_decay=1e-4)
    discriminator_optimizer = torch.optim.AdamW(discriminator.parameters(), lr=learning_rate * 0.5)
    scheduler = torch.optim.lr_scheduler.CosineAnnealingLR(optimizer, T_max=epochs)
    first_epoch = 1
    if resume_checkpoint:
        required = {"optimizer", "discriminator_optimizer", "scheduler", "scaler", "epoch"}
        if not required.issubset(resume_checkpoint):
            raise ValueError("resume checkpoint is missing optimizer or mixed-precision state")
        optimizer.load_state_dict(resume_checkpoint["optimizer"])
        discriminator_optimizer.load_state_dict(resume_checkpoint["discriminator_optimizer"])
        scheduler.load_state_dict(resume_checkpoint["scheduler"])
        scaler.load_state_dict(resume_checkpoint["scaler"])
        first_epoch = int(resume_checkpoint["epoch"]) + 1
    buckets: dict[str, list[int]] = defaultdict(list)
    for index, record in enumerate(dataset.records):
        buckets[record["preset"]].append(index)
    step = int(resume_checkpoint.get("step", 0)) if resume_checkpoint else 0
    for epoch in range(first_epoch, epochs + 1):
        model.train()
        for bucket in buckets.values():
            indices = bucket.copy()
            rng.shuffle(indices)
            for start in range(0, len(indices), batch_size):
                rows = [dataset[index] for index in indices[start : start + batch_size]]
                source = torch.stack([row["input"] for row in rows]).to(device)
                target = torch.stack([row["clean"] for row in rows]).to(device)
                preset_batch = [row["preset"] for row in rows]
                source_rgb, target_rgb = _as_rgb(source), _as_rgb(target)
                sources, targets = zip(*[
                    _augment(source_rgb[i], target_rgb[i], rng=rng, palette=palette)
                    for i in range(len(rows))
                ])
                source_rgb = torch.stack(sources)
                target_rgb = torch.stack(targets)
                optimizer.zero_grad(set_to_none=True)
                discriminator_optimizer.zero_grad(set_to_none=True)
                with autocast:
                    prediction = model(source_rgb, preset_batch)
                    d_loss = patchgan_discriminator_loss(discriminator, prediction, target_rgb)
                scaler.scale(d_loss).backward()
                scaler.step(discriminator_optimizer)
                optimizer.zero_grad(set_to_none=True)
                for parameter in discriminator.parameters():
                    parameter.requires_grad_(False)
                with autocast:
                    prediction = model(source_rgb, preset_batch)
                    terms = distillation_loss(
                        prediction, target_rgb, lpips=lpips, discriminator=discriminator, palette=palette
                    )
                scaler.scale(terms["total"]).backward()
                scaler.step(optimizer)
                scaler.update()
                for parameter in discriminator.parameters():
                    parameter.requires_grad_(True)
                step += 1
        scheduler.step()
        if epoch % 5 == 0:
            directory = Path(checkpoint_dir)
            directory.mkdir(parents=True, exist_ok=True)
            torch.save(
                {
                    "epoch": epoch,
                    "step": step,
                    "model": model.state_dict(),
                    "discriminator": discriminator.state_dict(),
                    "optimizer": optimizer.state_dict(),
                    "discriminator_optimizer": discriminator_optimizer.state_dict(),
                    "scheduler": scheduler.state_dict(),
                    "scaler": scaler.state_dict(),
                },
                directory / f"student-epoch-{epoch:03d}.pt",
            )
    metrics = evaluate(model, validation, lpips, device, palette)
    return {"epochs": epochs, "steps": step, "validation": metrics,
            "v1_reference": {"lpips": 0.0, "ssim": 1.0, "palette_accuracy": 1.0}}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", required=True)
    parser.add_argument("--lpips-bundle", required=True)
    parser.add_argument("--lpips-manifest", required=True)
    parser.add_argument("--checkpoint-dir", required=True, help="Drive or mounted output directory")
    parser.add_argument("--epochs", type=int, default=50)
    parser.add_argument("--batch-size", type=int, default=16)
    parser.add_argument("--resume")
    args = parser.parse_args()
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    model = NAFNetSmall().to(device)
    discriminator = PatchDiscriminator().to(device)
    checkpoint = None
    if args.resume:
        checkpoint = torch.load(args.resume, map_location=device, weights_only=True)
        model.load_state_dict(checkpoint["model"])
        discriminator.load_state_dict(checkpoint["discriminator"])
    lpips = load_lpips(args.lpips_bundle, args.lpips_manifest, device)
    print(json.dumps(train(args.dataset, model=model, discriminator=discriminator, lpips=lpips,
                           device=device, epochs=args.epochs, batch_size=args.batch_size,
                           checkpoint_dir=args.checkpoint_dir, resume_checkpoint=checkpoint), sort_keys=True))


if __name__ == "__main__":
    main()
