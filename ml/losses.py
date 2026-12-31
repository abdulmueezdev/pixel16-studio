"""Theme student objective with a frozen, locally verified feature encoder."""

from __future__ import annotations

from collections.abc import Callable, Sequence

import torch
from torch import nn
from torch.nn import functional as F


class DinoPatchDistance(nn.Module):
    """Mean patch L1 at zero-based transformer blocks 4, 8 and 11."""

    def __init__(self, encoder: nn.Module):
        super().__init__()
        self.encoder = encoder.eval().requires_grad_(False)

    def features(self, rgb):
        x = F.interpolate(rgb.float(), size=(224, 224), mode="nearest")
        x = (
            x - x.new_tensor([0.485, 0.456, 0.406])[None, :, None, None]
        ) / x.new_tensor([0.229, 0.224, 0.225])[None, :, None, None]
        states = self.encoder(pixel_values=x, output_hidden_states=True).hidden_states
        # State zero is the embedding. Remove CLS before comparing patches.
        return [states[i + 1][:, 1:].float() for i in (4, 8, 11)]

    def forward(self, prediction, target):
        with torch.no_grad():
            reference = self.features(target)
        return torch.stack(
            [F.l1_loss(a, b) for a, b in zip(self.features(prediction), reference)]
        ).mean()


def weights(epoch, *, themed_avatars=True):
    palette = 0.05
    if not themed_avatars:
        palette = 0.0 if epoch < 15 else 0.15 + 0.15 * min(epoch - 15, 35) / 35
    return {
        "oklab": 1.0,
        "ssim": 0.20,
        "dino": 0.30,
        "palette": palette,
        "anchor": 0.10 if themed_avatars else 0.0,
        "patchgan": 0.03 if epoch >= 10 else 0.0,
    }


def lab_ssim_loss(x, y):
    def mean(z):
        return F.avg_pool2d(z, 7, 1, 3, count_include_pad=False)

    x, y = x.float(), y.float()
    a, b = mean(x), mean(y)
    covariance = mean(x * y) - a * b
    variance = (mean(x * x + y * y) - a * a - b * b).clamp_min(0)
    return (
        1
        - (
            ((2 * a * b + 1e-4) / (a * a + b * b + 1e-4))
            * ((2 * covariance + 9e-4) / (variance + 9e-4))
        ).mean()
    )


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
    lms = (
        linear
        @ linear.new_tensor(
            [
                [0.4122214708, 0.5363325363, 0.0514459929],
                [0.2119034982, 0.6806995451, 0.1073969566],
                [0.0883024619, 0.2817188376, 0.6299787005],
            ]
        ).T
    )
    lms = lms.clamp_min(1e-8).pow(1 / 3)
    lab = (
        lms
        @ linear.new_tensor(
            [
                [0.2104542553, 0.7936177850, -0.0040720468],
                [1.9779984951, -2.4285922050, 0.4505937099],
                [0.0259040371, 0.7827717662, -0.8086757660],
            ]
        ).T
    )
    return lab.permute(0, 3, 1, 2)


def oklab_l1(prediction: torch.Tensor, target: torch.Tensor) -> torch.Tensor:
    return (rgb_to_oklab(prediction) - rgb_to_oklab(target)).abs().mean()


class LPIPSFeatureDistance(nn.Module):
    """LPIPS feature-distance adapter around an externally supplied feature net.

    ``feature_net`` must return an ordered list of matching BCHW feature maps.
    It is frozen by this wrapper. The bundle's provenance is checked by the CLI.
    """

    def __init__(
        self, feature_net: nn.Module, channel_weights: Sequence[torch.Tensor]
    ) -> None:
        super().__init__()
        if feature_net is None or not channel_weights:
            raise ValueError(
                "a cleared LPIPS feature and learned calibration bundle are required"
            )
        self.feature_net = feature_net.eval()
        for parameter in self.feature_net.parameters():
            parameter.requires_grad_(False)
        self.channel_weights = nn.ParameterList(
            nn.Parameter(weight.detach().float().reshape(-1), requires_grad=False)
            for weight in channel_weights
        )

    @staticmethod
    def _normalize(features: torch.Tensor) -> torch.Tensor:
        return features / torch.sqrt(
            torch.sum(features * features, dim=1, keepdim=True) + 1e-10
        )

    def forward(self, prediction: torch.Tensor, target: torch.Tensor) -> torch.Tensor:
        pred_features = self.feature_net(prediction)
        with torch.no_grad():
            target_features = self.feature_net(target)
        if not isinstance(pred_features, (tuple, list)) or len(pred_features) != len(
            target_features
        ):
            raise ValueError("LPIPS feature net must return matching feature sequences")
        losses = []
        if len(pred_features) != len(self.channel_weights):
            raise ValueError(
                "LPIPS feature count and learned calibration weights differ"
            )
        for pred, truth, weights in zip(
            pred_features, target_features, self.channel_weights
        ):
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
            nn.Conv2d(3, channels, 4, 2, 1),
            nn.LeakyReLU(0.2, inplace=False),
            nn.Conv2d(channels, channels * 2, 4, 2, 1, bias=False),
            nn.GroupNorm(4, channels * 2),
            nn.LeakyReLU(0.2, inplace=False),
            nn.Conv2d(channels * 2, channels * 4, 4, 2, 1, bias=False),
            nn.GroupNorm(8, channels * 4),
            nn.LeakyReLU(0.2, inplace=False),
            nn.Conv2d(channels * 4, 1, 3, 1, 1),
        )

    def forward(self, image: torch.Tensor) -> torch.Tensor:
        return self.net(image)


def patchgan_generator_loss(
    discriminator: nn.Module, prediction: torch.Tensor
) -> torch.Tensor:
    return -discriminator(prediction).mean()


def patchgan_discriminator_loss(
    discriminator: nn.Module, prediction: torch.Tensor, target: torch.Tensor
) -> torch.Tensor:
    fake = discriminator(prediction.detach())
    real = discriminator(target)
    return (F.relu(1 + fake).mean() + F.relu(1 - real).mean()) * 0.5


def palette_labels(clean: torch.Tensor, palette: torch.Tensor) -> torch.Tensor:
    """Map RGBA to exact nearest Oklab classes, ignoring invisible pixels."""
    target = rgb_to_oklab(clean[:, :3]).movedim(1, -1)
    table = rgb_to_oklab(palette.T[None, :, :, None])[0, :, :, 0].T
    indices = (target.unsqueeze(-2) - table).square().sum(-1).argmin(-1)
    visible = clean[:, 3] > 0.5
    if not torch.equal(palette[indices][visible], clean[:, :3].movedim(1, -1)[visible]):
        raise ValueError("visible clean target outside theme palette")
    return indices.masked_fill(~visible, -100)


def palette_cross_entropy(logits: torch.Tensor, labels: torch.Tensor) -> torch.Tensor:
    """Mean over visible pixels, with zero gradient for an empty mask."""
    loss = F.cross_entropy(logits, labels, reduction="sum")
    return loss / (labels != -100).sum().clamp_min(1)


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


# A26: usage is one batch-wide K-vector. Keep the coefficient independent of K.
HISTOGRAM_KL_SCALE = 0.10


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
    return pixel + HISTOGRAM_KL_SCALE * balance


def distillation_loss(
    prediction: torch.Tensor,
    target: torch.Tensor,
    *,
    epoch: int,
    source: torch.Tensor | None = None,
    alpha: torch.Tensor | None = None,
    dino: Callable[[torch.Tensor, torch.Tensor], torch.Tensor],
    discriminator: nn.Module,
    palette: torch.Tensor,
    target_histogram: torch.Tensor | None = None,
) -> dict[str, torch.Tensor]:
    coefficients = weights(epoch, themed_avatars=source is not None)
    x, y = rgb_to_oklab(prediction), rgb_to_oklab(target)
    zero = prediction.new_zeros(())
    anchor = zero
    if source is not None:
        # Paired flips and nearest crops preserve exact byte equality. On this
        # mask the target Lab tensor is also the source Lab tensor.
        agreement = (source == target).all(dim=1, keepdim=True)
        if alpha is not None:
            agreement = agreement & (alpha > 0.5)
        anchor = ((x - y).abs().mean(1, keepdim=True) * agreement).sum() / agreement.sum().clamp_min(1)
    terms = {
        "anchor": anchor,
        "oklab": ((x - y).square() + 1e-6).sqrt().mean(),
        "ssim": lab_ssim_loss(x, y),
        "dino": dino(prediction, target),
        "patchgan": patchgan_generator_loss(discriminator, prediction)
        if coefficients["patchgan"]
        else zero,
        "palette": palette_ste_loss(prediction, target, palette, target_histogram)
        if coefficients["palette"]
        else zero,
    }
    terms["total"] = sum(
        (weight * terms[name] for name, weight in coefficients.items()), zero
    )
    return terms
