"""Clean-room analytical multi-scale Gabor/opponent perceptual feature bank."""

from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path

import torch
from torch import nn
from torch.nn import functional as F

ARTIFACT_ID = "pixel16-cleanroom-multiscale-gabor-lpips-v1"
FACTORY_SPEC = "ml.lpips_factory:build_multiscale_perceptual_features"


def _normalize_kernel(kernel: torch.Tensor) -> torch.Tensor:
    norm = kernel.pow(2).sum().sqrt().clamp_min(1e-6)
    return kernel / norm


def _gabor_3x3(theta_deg: float, freq: float, phase: float) -> torch.Tensor:
    theta = math.radians(theta_deg)
    cos_t, sin_t = math.cos(theta), math.sin(theta)
    grid = torch.tensor([-1.0, 0.0, 1.0], dtype=torch.float32)
    yy, xx = torch.meshgrid(grid, grid, indexing="ij")
    xr = xx * cos_t + yy * sin_t
    yr = -xx * sin_t + yy * cos_t
    env = torch.exp(-(xr.pow(2) + 0.65 * yr.pow(2)) / (2.0 * 0.9**2))
    wave = torch.cos(2.0 * math.pi * freq * xr + phase)
    kernel = env * wave
    return _normalize_kernel(kernel - kernel.mean())


def _stage1_weights() -> torch.Tensor:
    weights = torch.zeros(18, 3, 3, 3, dtype=torch.float32)
    # 3 opponent color channels (luminance, R-G, B-Y) centered on a 3x3 Gaussian.
    gauss = torch.tensor([[1.0, 2.0, 1.0], [2.0, 4.0, 2.0], [1.0, 2.0, 1.0]], dtype=torch.float32)
    gauss = _normalize_kernel(gauss)
    opponents = (
        (0.299, 0.587, 0.114),
        (0.5, -0.5, 0.0),
        (-0.25, -0.25, 0.5),
    )
    for out_idx, coeffs in enumerate(opponents):
        for ch, val in enumerate(coeffs):
            weights[out_idx, ch] = gauss * val
        weights[out_idx] = _normalize_kernel(weights[out_idx])

    # 15 oriented Gabor, Sobel, and Laplacian filters across 0/45/90/135 degrees.
    luma = torch.tensor([0.299, 0.587, 0.114], dtype=torch.float32).view(3, 1, 1)
    idx = 3
    for angle in (0.0, 45.0, 90.0, 135.0):
        weights[idx] = _gabor_3x3(angle, 0.35, 0.0) * luma
        idx += 1
        weights[idx] = _gabor_3x3(angle, 0.35, math.pi / 2.0) * luma
        idx += 1
    for angle in (0.0, 45.0, 90.0, 135.0):
        weights[idx] = _gabor_3x3(angle, 0.22, math.pi / 2.0) * torch.tensor([0.5, -0.5, 0.0]).view(3, 1, 1)
        idx += 1
    sobel_x = _normalize_kernel(torch.tensor([[-1.0, 0.0, 1.0], [-2.0, 0.0, 2.0], [-1.0, 0.0, 1.0]]))
    sobel_y = sobel_x.T
    laplacian = _normalize_kernel(torch.tensor([[0.0, 1.0, 0.0], [1.0, -4.0, 1.0], [0.0, 1.0, 0.0]]))
    weights[idx] = sobel_x * luma
    weights[idx + 1] = sobel_y * luma
    weights[idx + 2] = laplacian * luma
    for out_idx in range(3, 18):
        weights[out_idx] = _normalize_kernel(weights[out_idx])
    return weights


def _mixing_weights(out_channels: int, in_channels: int, seed_offset: int) -> torch.Tensor:
    weights = torch.zeros(out_channels, in_channels, 3, 3, dtype=torch.float32)
    angles = (0.0, 45.0, 90.0, 135.0)
    gauss = _normalize_kernel(torch.tensor([[1.0, 2.0, 1.0], [2.0, 4.0, 2.0], [1.0, 2.0, 1.0]]))
    for o in range(out_channels):
        angle = angles[(o + seed_offset) % len(angles)]
        spatial = gauss if o % 3 == 0 else _gabor_3x3(angle, 0.28 + 0.04 * (o % 3), (o % 2) * math.pi / 2.0)
        for i in range(in_channels):
            phase = 2.0 * math.pi * ((o + 1) * (i + 1) + seed_offset) / float(in_channels)
            gain = math.cos(phase)
            weights[o, i] = spatial * gain
        weights[o] = _normalize_kernel(weights[o])
    return weights


class MultiScalePerceptualNet(nn.Module):
    """Fixed three-scale analytical filterbank usable down to 16x16 icons."""

    def __init__(self) -> None:
        super().__init__()
        self.stage1 = nn.Conv2d(3, 18, 3, padding=1, bias=False)
        self.stage2 = nn.Conv2d(18, 24, 3, padding=1, bias=False)
        self.stage3 = nn.Conv2d(24, 24, 3, padding=1, bias=False)
        with torch.no_grad():
            self.stage1.weight.copy_(_stage1_weights())
            self.stage2.weight.copy_(_mixing_weights(24, 18, seed_offset=1))
            self.stage3.weight.copy_(_mixing_weights(24, 24, seed_offset=3))

    def forward(self, image: torch.Tensor) -> list[torch.Tensor]:
        f1 = F.relu(self.stage1(image))
        f2 = F.relu(self.stage2(F.avg_pool2d(f1, 2)))
        f3 = F.relu(self.stage3(F.avg_pool2d(f2, 2)))
        return [f1, f2, f3]


def build_multiscale_perceptual_features() -> MultiScalePerceptualNet:
    """Return the deterministic clean-room analytical perceptual network."""
    return MultiScalePerceptualNet().eval()


def write_cleanroom_lpips_bundle(bundle_path: str | Path, manifest_path: str | Path) -> dict:
    """Write the clean-room filterbank checkpoint and its provenance manifest."""
    bundle_path = Path(bundle_path)
    manifest_path = Path(manifest_path)
    bundle_path.parent.mkdir(parents=True, exist_ok=True)
    manifest_path.parent.mkdir(parents=True, exist_ok=True)
    net = build_multiscale_perceptual_features()
    payload = {
        "feature_state_dict": net.state_dict(),
        "channel_weights": [
            torch.full((18,), 1.0 / 18.0, dtype=torch.float32),
            torch.full((24,), 1.0 / 24.0, dtype=torch.float32),
            torch.full((24,), 1.0 / 24.0, dtype=torch.float32),
        ],
    }
    torch.save(payload, bundle_path)
    digest = hashlib.sha256(bundle_path.read_bytes()).hexdigest()
    manifest = {
        "artifact": ARTIFACT_ID,
        "factory": FACTORY_SPEC,
        "license": "MIT",
        "training_data": "analytical-multiscale-gabor-opponent-filterbank-smoke-only",
        "training_data_license": "CC0-1.0",
        "source_url": "local:ml/lpips_factory.py#build_multiscale_perceptual_features",
        "sha256": digest,
    }
    manifest_path.write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n")
    return manifest
