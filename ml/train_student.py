"""Train the M6 student from the single generated pair tar archive."""

from __future__ import annotations

import argparse
import hashlib
import importlib
import json
import math
import os
import random
import tarfile
from collections import defaultdict
from contextlib import nullcontext
from pathlib import Path
from typing import Self, TypedDict

import numpy as np
import torch
from PIL import Image
from torch.utils.data import Dataset

from engine.color import brand, oklab, project
from engine.spatial import SSIM_FLOORS, ssim
from ml.gen_pairs import PALETTES
from ml.losses import (
    DinoPatchDistance,
    LPIPSFeatureDistance,
    PatchDiscriminator,
    distillation_loss,
    palette_cross_entropy,
    palette_labels,
    patchgan_discriminator_loss,
    straight_through_palette,
)
from ml.model import PRESETS, THEMES, NAFNetSmall
from ml.source_hygiene import check_source
from ml.themes.identity import border_delta

ALLOWED_LICENSES = {"MIT", "Apache-2.0", "BSD-2-Clause", "BSD-3-Clause", "CC0-1.0"}
ALLOWED_LPIPS_FACTORIES: frozenset[str] = frozenset({
    "ml.lpips_factory:build_vgg16_features",
    "ml.lpips_factory:build_alex_features",
    "ml.lpips_factory:build_squeeze_features",
    "ml.lpips_factory:build_multiscale_perceptual_features",
})
PRESET_PROJECTION = {
    "avatar": (16, "Pixel16-32", 0.0, False),
    "icon": (12, "Pixel16-32", 0.0, True),
    "scene": (32, "Pixel16-32", 0.0, False),
}


class Pair(TypedDict):
    preset: str
    theme_id: str
    input: torch.Tensor
    clean: torch.Tensor
    reference: torch.Tensor


class PairTarDataset(Dataset):
    """Indexed tar reader reusing one handle per worker without extracting to disk."""

    def __init__(self, archive: str | Path, split: str) -> None:
        self.archive = str(archive)
        self._handle: tarfile.TarFile | None = None
        self._pid: int | None = None
        with tarfile.open(self.archive, "r:") as stream:
            self._members: dict[str, tarfile.TarInfo] = {
                member.name: member for member in stream.getmembers() if member.isfile()
            }
            meta_info = self._members.get("pairs.jsonl")
            if meta_info is None:
                raise ValueError("dataset tar has no pairs.jsonl")
            member = stream.extractfile(meta_info)
            if member is None:
                raise ValueError("dataset tar has no pairs.jsonl")
            records = [json.loads(line) for line in member.read().decode().splitlines() if line]
        self.records = [record for record in records if record.get("split") == split]
        if not self.records:
            raise ValueError(f"dataset has no {split!r} rows")
        required = {"input", "clean", "reference", "source", "teacher"}
        for record in self.records:
            check_source(record)
            files = record["files"]
            if not required.issubset(files):
                raise ValueError("pair metadata is missing a required image")
            for key in ("input", "clean", "reference"):
                if files[key] not in self._members:
                    raise ValueError(f"missing {key} image in dataset tar: {files[key]}")

    def _stream(self) -> tarfile.TarFile:
        pid = os.getpid()
        if self._handle is None or self._pid != pid:
            self.close()
            self._handle = tarfile.open(self.archive, "r:")  # noqa: SIM115 - cached per worker PID and closed explicitly
            self._pid = pid
        return self._handle

    def close(self) -> None:
        if self._handle is not None:
            self._handle.close()
            self._handle = None
            self._pid = None

    def __enter__(self) -> Self:
        return self

    def __exit__(self, *args: object) -> None:
        self.close()

    def __del__(self) -> None:
        self.close()

    def __getstate__(self) -> dict:
        state = self.__dict__.copy()
        state["_handle"] = None
        state["_pid"] = None
        return state

    def __len__(self) -> int:
        return len(self.records)

    def __getitem__(self, index: int) -> Pair:
        record = self.records[index]
        stream = self._stream()
        result: dict[str, torch.Tensor] = {}
        for name in ("input", "clean", "reference"):
            data = stream.extractfile(self._members[record["files"][name]])
            if data is None:
                raise ValueError(f"missing {name} image in dataset tar")
            with Image.open(data) as image:
                rgba = np.asarray(image.convert("RGBA"), dtype=np.uint8).copy()
            result[name] = torch.from_numpy(rgba).permute(2, 0, 1).float() / 255
        if result["input"].shape != result["clean"].shape or result["input"].shape != result["reference"].shape:
            raise ValueError("input, clean, and reference native grids must match")
        return Pair(
            preset=record["preset"],
            theme_id=record.get("theme_id", "none"),
            input=result["input"],
            clean=result["clean"],
            reference=result["reference"],
        )


def verify_lpips_bundle(
    path: str | Path,
    manifest_path: str | Path,
    *,
    allowed_factories: frozenset[str] | None = None,
) -> dict:
    allowed = ALLOWED_LPIPS_FACTORIES if allowed_factories is None else allowed_factories
    path = Path(path)
    manifest = json.loads(Path(manifest_path).read_text())
    if manifest.get("license") not in ALLOWED_LICENSES:
        raise ValueError("LPIPS feature weights must have an allowlisted license")
    training_data = manifest.get("training_data")
    if not isinstance(training_data, str) or not training_data.strip():
        raise ValueError("LPIPS manifest must declare non-empty training_data lineage")
    source_url = manifest.get("source_url")
    if not isinstance(source_url, str) or not source_url.strip():
        raise ValueError("LPIPS feature manifest must include verified source_url")
    lineage = f"{training_data} {source_url}".lower()
    if any(banned in lineage for banned in ("imagenet", "ffhq", "celeba", "rmbg", "animegan", "wuzongwei", "pixel-art-xl")):
        raise ValueError("LPIPS feature lineage includes a prohibited dataset")
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    if manifest.get("sha256") != digest or manifest.get("training_data_license") not in ALLOWED_LICENSES:
        raise ValueError("LPIPS feature manifest must include verified training_data_license and SHA-256")
    factory_spec = manifest.get("factory")
    if not isinstance(factory_spec, str) or ":" not in factory_spec or factory_spec not in allowed:
        raise ValueError(f"LPIPS factory is not in the approved allowlist: {factory_spec!r}")
    return manifest


def load_lpips(
    path: str | Path,
    manifest_path: str | Path,
    device: torch.device,
    *,
    allowed_factories: frozenset[str] | None = None,
):
    manifest = verify_lpips_bundle(path, manifest_path, allowed_factories=allowed_factories)
    module_name, _, factory_name = manifest["factory"].partition(":")
    factory = getattr(importlib.import_module(module_name), factory_name)
    if not callable(factory):
        raise ValueError(f"LPIPS factory is not callable: {manifest['factory']!r}")  # noqa: TRY004 - invalid factory contract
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


def _palette_tensor(device: torch.device, theme: str = "none") -> torch.Tensor:
    return torch.from_numpy((brand(PALETTES[theme]) if theme != "none" else brand()).copy()).to(device=device, dtype=torch.float32) / 255


def _project_and_ssim(
    rgb_chw: torch.Tensor,
    reference_rgba: torch.Tensor,
    preset: str,
    theme_id: str = "none",
) -> tuple[np.ndarray, float]:
    """Run shared runtime projection and masked matte SSIM against the native area reference."""
    rgb = rgb_chw.permute(1, 2, 0).detach().cpu().numpy().astype(np.float64)
    if not np.isfinite(rgb).all():
        raise ValueError("Non-finite prediction RGB")
    ref_rgb = reference_rgba[:3].permute(1, 2, 0).detach().cpu().numpy().astype(np.float64)
    visible = reference_rgba[3].detach().cpu().numpy() >= 0.5
    if not visible.any():
        raise ValueError("Empty visibility mask in validation pair")
    k, palette_id, dither_strength, outline = PRESET_PROJECTION[preset]
    palette_id = PALETTES.get(theme_id,palette_id)
    ids, table = project(
        np.clip(rgb, 0.0, 1.0), visible, k, palette_id, dither_strength, outline,
        preset=preset, theme_id=theme_id,
    )
    projected = np.zeros_like(ref_rgb)
    projected[visible] = table[ids[visible]] / 255.0
    score = ssim(ref_rgb, projected, visible)
    if not math.isfinite(score):
        raise ValueError("Non-finite SSIM score")
    return projected, score


OFF_LATTICE_EPSILON = 0.005


def _palette_metrics(prediction: torch.Tensor, target: torch.Tensor, alpha: torch.Tensor, palette: torch.Tensor):
    from ml.losses import rgb_to_oklab

    pred_lab = rgb_to_oklab(_as_rgb(prediction)).permute(0, 2, 3, 1)
    target_lab = rgb_to_oklab(_as_rgb(target)).permute(0, 2, 3, 1)
    palette_lab = rgb_to_oklab(palette.T[None, :, :, None]).squeeze(0).squeeze(-1).T
    distance_sq, pred_id = (pred_lab.unsqueeze(-2) - palette_lab).square().sum(-1).min(-1)
    target_id = (target_lab.unsqueeze(-2) - palette_lab).square().sum(-1).argmin(-1)
    visible = alpha[:, 0] > 0.5
    if not bool(visible.any()):
        raise ValueError("Empty visibility mask in validation pair")
    accuracy = float((pred_id[visible] == target_id[visible]).float().mean().item())
    if not math.isfinite(accuracy):
        raise ValueError("Non-finite palette accuracy")
    off_lattice = (distance_sq[visible] > OFF_LATTICE_EPSILON**2).float().mean()
    return accuracy, float(off_lattice.item())


def _palette_accuracy(prediction: torch.Tensor, target: torch.Tensor, alpha: torch.Tensor, palette: torch.Tensor):
    return _palette_metrics(prediction, target, alpha, palette)[0]


@torch.inference_mode()
def evaluate(model, dataset: PairTarDataset, dino, device: torch.device, palette: torch.Tensor, *, themed_avatars=False):
    if model is not None:
        model.eval()
    values: dict[str, dict[str, list[float]]] = defaultdict(lambda: defaultdict(list))
    seams: dict[str, float] = {}
    clean_seams: dict[str, float] = {}
    for index in range(len(dataset)):
        row = dataset[index]
        source = row["input"].unsqueeze(0).to(device)
        target = row["clean"].unsqueeze(0).to(device)
        reference = row["reference"]
        truth = _as_rgb(target)
        alpha = target[:, 3:4]
        if row["theme_id"] not in THEMES:
            raise ValueError(f"unknown pair theme: {row['theme_id']}")
        if model is not None:
            prediction = (
                model(_as_rgb(source), row["preset"])
                if row["theme_id"] == "none"
                else model(_as_rgb(source), row["preset"], row["theme_id"])
            )
            if not bool(torch.isfinite(prediction).all()):
                raise ValueError("Non-finite student prediction")
            _, ssim_score = _project_and_ssim(
                prediction[0], reference, row["preset"], row["theme_id"]
            )
            metric_tensor = prediction.float()
        else:
            projected, ssim_score = _project_and_ssim(
                row["input"][:3], reference, row["preset"], row["theme_id"]
            )
            metric_tensor = torch.from_numpy(projected.astype(np.float32)).permute(2, 0, 1).unsqueeze(0).to(device)
        lightness = oklab(metric_tensor[0].permute(1, 2, 0).cpu().numpy())[..., 0]
        seam = border_delta(lightness)
        values[row["preset"]]["border_dL"].append(seam)
        if themed_avatars:
            pair_id = dataset.records[index]["id"]
            if pair_id in seams:
                raise ValueError("duplicate validation pair ID")
            seams[pair_id] = seam
            if model is None:
                clean = row["clean"][:3].permute(1, 2, 0).numpy()
                clean_seams[pair_id] = border_delta(oklab(clean)[..., 0])
        dino_score = float(dino(metric_tensor, truth.float()).item())
        row_palette = _palette_tensor(device, row["theme_id"]) if themed_avatars else palette
        palette_score, off_lattice = _palette_metrics(metric_tensor, truth.float(), alpha, row_palette)
        if themed_avatars:
            values[row["preset"]]["off_lattice_fraction"].append(off_lattice)
        if not all(math.isfinite(score) for score in (dino_score, ssim_score, palette_score)):
            raise ValueError("Non-finite validation metric")
        values[row["preset"]]["dino"].append(dino_score)
        values[row["preset"]]["ssim"].append(ssim_score)
        values[row["preset"]]["palette_accuracy"].append(palette_score)
    required = ("avatar",) if themed_avatars else tuple(PRESETS)
    missing = set(required) - set(values)
    if missing:
        raise ValueError(f"held-out split is missing preset(s): {', '.join(sorted(missing))}")
    by_preset = {}
    for preset in required:
        scores = {name: float(np.mean(items)) for name, items in values[preset].items()}
        if themed_avatars:
            scores["max_border_dL"] = max(values[preset]["border_dL"])
        scores["border_pass"] = max(values[preset]["border_dL"]) <= 0.03
        scores["ssim_floor"] = SSIM_FLOORS[preset]
        scores["structural_pass"] = scores["ssim"] >= SSIM_FLOORS[preset]
        by_preset[preset] = scores
    return {
        **({"seams": seams} if themed_avatars else {}),
        **({"clean_seams": clean_seams} if clean_seams else {}),
        "by_preset": by_preset,
        "structural_gate_pass": all(scores["structural_pass"] for scores in by_preset.values()),
        "dino": float(np.mean([scores["dino"] for scores in by_preset.values()])),
        "ssim": float(np.mean([scores["ssim"] for scores in by_preset.values()])),
        "palette_accuracy": float(np.mean([scores["palette_accuracy"] for scores in by_preset.values()])),
    }


def _palette_promotion_gate(student: dict, v1_reference: dict) -> dict[str, object]:
    baseline = float(v1_reference["palette_accuracy"])
    observed = float(student["palette_accuracy"])
    threshold = baseline - 0.02
    return {
        "split": "validation",
        "v1_baseline": baseline,
        "margin": 0.02,
        "minimum_palette_accuracy": threshold,
        "student_palette_accuracy": observed,
        "pass": observed >= threshold,
    }


def _checkpoint_rank(metrics: dict, v1: dict, *, themed_avatars: bool) -> tuple[bool, float, float]:
    if themed_avatars:
        passes = metrics["ssim"] >= v1["ssim"] and bool(_palette_promotion_gate(metrics, v1)["pass"])
        return passes, metrics["ssim"], metrics["palette_accuracy"]

    avatar = metrics["by_preset"]["avatar"]
    return (
        metrics["structural_gate_pass"],
        float(avatar["structural_pass"] and metrics["by_preset"]["scene"]["structural_pass"]),
        avatar["palette_accuracy"] + 0.5 * metrics["palette_accuracy"]
        + metrics["ssim"] - 5.0 * metrics["dino"],
    )


def _augment(source: torch.Tensor, target: torch.Tensor, *, rng: random.Random, palette: torch.Tensor):
    del palette
    if rng.random() < 0.5:
        source, target = source.flip(-1), target.flip(-1)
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
    dino,
    device: torch.device,
    epochs: int,
    batch_size: int,
    checkpoint_dir: str | Path,
    seed: int = 2026,
    learning_rate: float = 2e-4,
    resume_checkpoint: dict | None = None,
    themed_avatars: bool = False,
) -> dict:
    classification = isinstance(model, NAFNetSmall) and model.classification
    if classification and not themed_avatars:
        raise ValueError("palette classification requires C2 themed avatars")
    if epochs < 1 or batch_size < 1:
        raise ValueError("epochs and batch size must be positive")
    torch.manual_seed(seed)
    rng = random.Random(seed)
    with PairTarDataset(archive, "train") as dataset, PairTarDataset(archive, "validation") as validation:
        if themed_avatars:
            for split in (dataset, validation):
                if {(r["preset"], r["theme_id"]) for r in split.records} != {("avatar", t) for t in PALETTES}:
                    raise ValueError("C2 needs both themed avatars in each split")
        missing = ({"avatar"} if themed_avatars else set(PRESETS)) - {record["preset"] for record in validation.records}
        if missing:
            raise ValueError(f"held-out split is missing preset(s): {', '.join(sorted(missing))}")
        train_groups = {str(r["identity_group"]) for r in dataset.records if r.get("identity_group")}
        val_groups = {str(r["identity_group"]) for r in validation.records if r.get("identity_group")}
        overlap = train_groups & val_groups
        if overlap:
            raise ValueError(f"identity-group overlap between train and validation: {sorted(overlap)[:3]}")
        model.to(device)
        discriminator.to(device)
        dino.to(device)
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
            buckets[record["theme_id"] if themed_avatars else record["preset"]].append(index)
        step = int(resume_checkpoint.get("step", 0)) if resume_checkpoint else 0
        v1_reference = evaluate(None, validation, dino, device, palette, themed_avatars=themed_avatars)
        best_rank: tuple[bool, float, float] | None = None
        best_state: dict[str, torch.Tensor] | None = None
        best_metrics: dict | None = None
        best_epoch = first_epoch - 1
        directory = Path(checkpoint_dir)
        for epoch in range(first_epoch, epochs + 1):
            model.train()
            for key, bucket in buckets.items():
                if themed_avatars:
                    palette = _palette_tensor(device, key)
                indices = bucket.copy()
                rng.shuffle(indices)
                for start in range(0, len(indices), batch_size):
                    rows = [dataset[index] for index in indices[start : start + batch_size]]
                    source = torch.stack([row["input"] for row in rows]).to(device)
                    target = torch.stack([row["clean"] for row in rows]).to(device)
                    preset_batch = [row["preset"] for row in rows]
                    theme_batch = [row["theme_id"] for row in rows]
                    sources, targets = zip(*[
                        _augment(source[i], target[i], rng=rng, palette=palette)
                        for i in range(len(rows))
                    ])
                    source_rgb = _as_rgb(torch.stack(sources))
                    augmented_target = torch.stack(targets)
                    if classification:
                        labels = palette_labels(augmented_target, palette)
                        optimizer.zero_grad(set_to_none=True)
                        with autocast:
                            logits = model(source_rgb, preset_batch, theme_batch, return_logits=True)
                            loss = palette_cross_entropy(logits, labels)
                        scaler.scale(loss).backward()
                        scaler.step(optimizer)
                        scaler.update()
                        step += 1
                        continue
                    target_rgb = _as_rgb(augmented_target)
                    with torch.no_grad():
                        # Match each batch's actual color distribution instead of forcing uniform 1/32 usage.
                        _, target_histogram = straight_through_palette(target_rgb.detach(), palette)
                    optimizer.zero_grad(set_to_none=True)
                    discriminator_optimizer.zero_grad(set_to_none=True)
                    if epoch-1 >= 10:
                        with autocast:
                            prediction = (
                                model(source_rgb, preset_batch)
                                if all(theme == "none" for theme in theme_batch)
                                else model(source_rgb, preset_batch, theme_batch)
                            )
                            d_loss = patchgan_discriminator_loss(discriminator, prediction, target_rgb)
                        scaler.scale(d_loss).backward()
                        scaler.step(discriminator_optimizer)
                    optimizer.zero_grad(set_to_none=True)
                    for parameter in discriminator.parameters():
                        parameter.requires_grad_(False)
                    with autocast:
                        prediction = (
                            model(source_rgb, preset_batch)
                            if all(theme == "none" for theme in theme_batch)
                            else model(source_rgb, preset_batch, theme_batch)
                        )
                        terms = distillation_loss(
                            prediction,
                            target_rgb,
                            source=source_rgb if themed_avatars else None,
                            alpha=augmented_target[:, 3:4],
                            dino=dino, epoch=epoch-1,
                            discriminator=discriminator,
                            palette=palette,
                            target_histogram=target_histogram,
                        )
                    scaler.scale(terms["total"]).backward()
                    scaler.step(optimizer)
                    scaler.update()
                    for parameter in discriminator.parameters():
                        parameter.requires_grad_(True)
                    step += 1
            scheduler.step()
            print(f"[train] epoch={epoch}/{epochs} step={step}", flush=True)
            if epoch % 5 == 0 or epoch == epochs:
                directory.mkdir(parents=True, exist_ok=True)
                eval_metrics = evaluate(model, validation, dino, device, palette, themed_avatars=themed_avatars)
                rank = _checkpoint_rank(eval_metrics, v1_reference, themed_avatars=themed_avatars)
                payload = {
                    "epoch": epoch,
                    "step": step,
                    "model": model.state_dict(),
                    "discriminator": discriminator.state_dict(),
                    "optimizer": optimizer.state_dict(),
                    "discriminator_optimizer": discriminator_optimizer.state_dict(),
                    "scheduler": scheduler.state_dict(),
                    "scaler": scaler.state_dict(),
                }
                if epoch % 5 == 0:
                    torch.save(payload, directory / f"student-epoch-{epoch:03d}.pt")
                if best_rank is None or rank > best_rank:
                    best_rank = rank
                    best_epoch = epoch
                    best_metrics = eval_metrics
                    best_state = {k: v.detach().cpu().clone() for k, v in model.state_dict().items()}
                    torch.save(payload, directory / "student-best.pt")
                diagnostic = ""
                if themed_avatars:
                    fraction = eval_metrics["by_preset"]["avatar"]["off_lattice_fraction"]
                    diagnostic = f"off_lattice_fraction={fraction:.6f} "
                print(
                    f"[train] epoch={epoch}/{epochs} step={step} "
                    f"val_ssim={eval_metrics['ssim']:.4f} val_dino={eval_metrics['dino']:.5f} "
                    f"val_pal={eval_metrics['palette_accuracy']:.4f} "
                    f"{diagnostic}rank_pass={rank[0]} best_epoch={best_epoch}",
                    flush=True,
                )
        if best_state is not None:
            model.load_state_dict({k: v.to(device) for k, v in best_state.items()})
        metrics = best_metrics if best_metrics is not None else evaluate(model, validation, dino, device, palette, themed_avatars=themed_avatars)
    palette_gate = _palette_promotion_gate(metrics, v1_reference)
    print(
        "[promotion] palette_accuracy "
        f"v1_baseline={palette_gate['v1_baseline']!r} "
        f"minimum={palette_gate['minimum_palette_accuracy']!r} "
        f"student={palette_gate['student_palette_accuracy']!r} "
        f"pass={palette_gate['pass']}",
        flush=True,
    )
    return {
        "epochs": epochs,
        "best_epoch": best_epoch,
        "steps": step,
        "validation": metrics,
        "v1_reference": v1_reference,
        "promotion_gate": palette_gate,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", required=True)
    parser.add_argument("--dino-bundle", required=True)
    parser.add_argument("--dino-manifest", required=True)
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
    from ml.gen_pairs import DINOv2IdentityFloor

    dino = DinoPatchDistance(DINOv2IdentityFloor(args.dino_bundle, args.dino_manifest, str(device)).model)
    print(json.dumps(train(args.dataset, model=model, discriminator=discriminator, dino=dino,
                           device=device, epochs=args.epochs, batch_size=args.batch_size,
                           checkpoint_dir=args.checkpoint_dir, resume_checkpoint=checkpoint), sort_keys=True))


if __name__ == "__main__":
    main()
