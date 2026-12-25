"""Five-term pixel-art distillation objective; perceptual features are injected.

No pretrained feature weights are bundled here. Production training must provide a
license-reviewed LPIPS feature module and manifest. Tests use a tiny test-only module.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence

import torch
from torch import nn
from torch.nn import functional as F

LOSS_WEIGHTS = {"oklab": 12.0, "lpips": 2.0, "patchgan": 0.25, "sobel": 1.5, "palette": 2.0}


def _srgb_to_linear(x: torch.Tensor) -> torch.Tensor:
    x = x.clamp(0, 1)
    return torch.where(x <= 0.04045, x / 12.92, ((x + 0.055) / 1.055).pow(2.4))


def rgb_to_oklab(rgb: torch.Tensor) -> torch.Tensor:
    """Differentiable normalized sRGB BCHW to Oklab BCHW."""
    if rgb.ndim != 4 or rgb.shape[1] != 3:
        raise ValueError("expected B×3×H×W RGB tensor")
    if rgb.dtype == torch.float16:
        rgb = rgb.float()
    linear = _srgb_to_linear(rgb).permute(0, 2, 3, 1)
    lms = linear @ linear.new_tensor(
        [[0.4122214708, 0.5363325363, 0.0514459929],
         [0.2119034982, 0.6806995451, 0.1073969566],
         [0.0883024619, 0.2817188376, 0.6299787005]]
    ).T
    lms = lms.clamp_min(1e-8).pow(1 / 3)
    lab = lms @ linear.new_tensor(
        [[0.2104542553, 0.7936177850, -0.0040720468],
         [1.9779984951, -2.4285922050, 0.4505937099],
         [0.0259040371, 0.7827717662, -0.8086757660]]
    ).T
    return lab.permute(0, 3, 1, 2)


def oklab_l1(prediction: torch.Tensor, target: torch.Tensor) -> torch.Tensor:
    return (rgb_to_oklab(prediction) - rgb_to_oklab(target)).abs().mean()


class LPIPSFeatureDistance(nn.Module):
    """LPIPS feature-distance adapter around an externally supplied feature net.

    ``feature_net`` must return an ordered list of matching BCHW feature maps.
    It is frozen by this wrapper. The bundle's provenance is checked by the CLI.
    """

    def __init__(self, feature_net: nn.Module, channel_weights: Sequence[torch.Tensor]) -> None:
        super().__init__()
        if feature_net is None or not channel_weights:
            raise ValueError("a cleared LPIPS feature and learned calibration bundle are required")
        self.feature_net = feature_net.eval()
        for parameter in self.feature_net.parameters():
            parameter.requires_grad_(False)
        self.channel_weights = nn.ParameterList(
            nn.Parameter(weight.detach().float().reshape(-1), requires_grad=False)
            for weight in channel_weights
        )

    @staticmethod
    def _normalize(features: torch.Tensor) -> torch.Tensor:
        return features / torch.sqrt(torch.sum(features * features, dim=1, keepdim=True) + 1e-10)

    def forward(self, prediction: torch.Tensor, target: torch.Tensor) -> torch.Tensor:
        pred_features = self.feature_net(prediction)
        with torch.no_grad():
            target_features = self.feature_net(target)
        if not isinstance(pred_features, (tuple, list)) or len(pred_features) != len(target_features):
            raise ValueError("LPIPS feature net must return matching feature sequences")
        losses = []
        if len(pred_features) != len(self.channel_weights):
            raise ValueError("LPIPS feature count and learned calibration weights differ")
        for pred, truth, weights in zip(pred_features, target_features, self.channel_weights):
            if pred.shape != truth.shape or pred.ndim != 4:
                raise ValueError("LPIPS feature maps must be matching BCHW tensors")
            if weights.numel() != pred.shape[1]:
                raise ValueError("LPIPS calibration channel count is invalid")
            delta = self._normalize(pred) - self._normalize(truth)
            losses.append((delta.square() * weights.view(1, -1, 1, 1)).sum(1).mean())
        return torch.stack(losses).mean()


class PatchDiscriminator(nn.Module):
    """Small training-only PatchGAN discriminator."""

    def __init__(self, channels: int = 32) -> None:
        super().__init__()
        self.net = nn.Sequential(
            nn.Conv2d(3, channels, 4, 2, 1), nn.LeakyReLU(0.2, inplace=False),
            nn.Conv2d(channels, channels * 2, 4, 2, 1, bias=False),
            nn.GroupNorm(4, channels * 2), nn.LeakyReLU(0.2, inplace=False),
            nn.Conv2d(channels * 2, channels * 4, 4, 2, 1, bias=False),
            nn.GroupNorm(8, channels * 4), nn.LeakyReLU(0.2, inplace=False),
            nn.Conv2d(channels * 4, 1, 3, 1, 1),
        )

    def forward(self, image: torch.Tensor) -> torch.Tensor:
        return self.net(image)


def patchgan_generator_loss(discriminator: nn.Module, prediction: torch.Tensor) -> torch.Tensor:
    return F.softplus(-discriminator(prediction)).mean()


def patchgan_discriminator_loss(
    discriminator: nn.Module, prediction: torch.Tensor, target: torch.Tensor
) -> torch.Tensor:
    fake = discriminator(prediction.detach())
    real = discriminator(target)
    return (F.softplus(fake).mean() + F.softplus(-real).mean()) * 0.5


def sobel_l1(prediction: torch.Tensor, target: torch.Tensor) -> torch.Tensor:
    luminance = prediction.new_tensor([0.2126, 0.7152, 0.0722]).view(1, 3, 1, 1)
    pred = (prediction * luminance).sum(1, keepdim=True)
    truth = (target * luminance).sum(1, keepdim=True)
    kx = prediction.new_tensor([[-1, 0, 1], [-2, 0, 2], [-1, 0, 1]]).view(1, 1, 3, 3) / 8
    ky = kx.transpose(-1, -2)
    return (F.conv2d(pred, kx, padding=1) - F.conv2d(truth, kx, padding=1)).abs().mean() + (
        F.conv2d(pred, ky, padding=1) - F.conv2d(truth, ky, padding=1)
    ).abs().mean()


def straight_through_palette(
    prediction: torch.Tensor,
    palette: torch.Tensor,
    *,
    temperature: float = 0.01,
) -> tuple[torch.Tensor, torch.Tensor]:
    """Nearest-palette forward values and soft gradients plus usage distribution."""
    if palette.ndim != 2 or palette.shape[1] != 3 or palette.shape[0] < 2:
        raise ValueError("palette must have shape K×3 with K >= 2")
    lab = rgb_to_oklab(prediction).permute(0, 2, 3, 1)
    palette = palette.to(device=prediction.device, dtype=prediction.dtype).clamp(0, 1)
    palette_lab = rgb_to_oklab(palette.T[None, :, :, None]).squeeze(0).squeeze(-1).T
    distance = (lab.unsqueeze(-2) - palette_lab).square().sum(-1)
    soft = torch.softmax(-distance / temperature, dim=-1)
    indices = distance.argmin(dim=-1)
    hard = F.one_hot(indices, num_classes=palette.shape[0]).to(prediction.dtype)
    hard_rgb = hard @ palette
    soft_rgb = soft @ palette
    quantized = hard_rgb + soft_rgb - soft_rgb.detach()
    return quantized.permute(0, 3, 1, 2), soft.mean(dim=(0, 1, 2))


def palette_ste_loss(
    prediction: torch.Tensor,
    target: torch.Tensor,
    palette: torch.Tensor,
    target_histogram: torch.Tensor | None = None,
) -> torch.Tensor:
    quantized, usage = straight_through_palette(prediction, palette)
    pixel = (quantized - target).abs().mean()
    if target_histogram is None:
        target_histogram = torch.full_like(usage, 1 / usage.numel())
    else:
        target_histogram = target_histogram.to(device=usage.device, dtype=usage.dtype)
        if target_histogram.shape != usage.shape or bool((target_histogram < 0).any()):
            raise ValueError("target palette histogram must be nonnegative and match K")
        target_histogram = target_histogram / target_histogram.sum().clamp_min(1e-8)
    balance = F.kl_div(usage.clamp_min(1e-8).log(), target_histogram, reduction="sum")
    return pixel + balance


def distillation_loss(
    prediction: torch.Tensor,
    target: torch.Tensor,
    *,
    lpips: Callable[[torch.Tensor, torch.Tensor], torch.Tensor],
    discriminator: nn.Module,
    palette: torch.Tensor,
    target_histogram: torch.Tensor | None = None,
) -> dict[str, torch.Tensor]:
    """Return five raw terms and the fixed-weight total objective."""
    terms = {
        "oklab": oklab_l1(prediction, target),
        "lpips": lpips(prediction, target),
        "patchgan": patchgan_generator_loss(discriminator, prediction),
        "sobel": sobel_l1(prediction, target),
        "palette": palette_ste_loss(prediction, target, palette, target_histogram),
    }
    terms["total"] = sum((weight * terms[name] for name, weight in LOSS_WEIGHTS.items()), prediction.new_zeros(()))
    return terms
