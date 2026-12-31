"""Clean-room, preset-conditioned NAFNet-Small pixel-art student.

The network follows the published NAFBlock design using ordinary PyTorch layers.
It contains no downloaded code, pretrained weights, custom autograd, or custom norm.
"""

from __future__ import annotations

from collections.abc import Sequence

import torch
from torch import nn
from torch.nn import functional as F

PRESETS = {"avatar": 0, "icon": 1, "scene": 2}
THEMES = {"none": 0, "medieval": 1, "darkfantasy": 2}
WIDTH = 24
ENCODER_BLOCKS = (1, 1, 2, 8)
MIDDLE_BLOCKS = 7
DECODER_BLOCKS = (1, 1, 1)


class LayerNorm2d(nn.Module):
    """Channel-last standard LayerNorm exposed as an NCHW module."""

    def __init__(self, channels: int) -> None:
        super().__init__()
        self.norm = nn.LayerNorm(channels, eps=1e-6)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return self.norm(x.permute(0, 2, 3, 1)).permute(0, 3, 1, 2)


class NAFBlock(nn.Module):
    """NAFBlock with two SimpleGate paths and learned residual scaling."""

    def __init__(self, channels: int, expansion: int = 2) -> None:
        super().__init__()
        hidden = channels * expansion
        if hidden % 2:
            raise ValueError("NAF hidden width must be even")
        self.norm1 = LayerNorm2d(channels)
        self.conv1 = nn.Conv2d(channels, hidden, 1)
        self.dwconv = nn.Conv2d(hidden, hidden, 3, padding=0, groups=hidden)
        self.sca = nn.Conv2d(hidden // 2, hidden // 2, 1)
        self.conv3 = nn.Conv2d(hidden // 2, channels, 1)
        self.norm2 = LayerNorm2d(channels)
        self.conv4 = nn.Conv2d(channels, hidden, 1)
        self.conv5 = nn.Conv2d(hidden // 2, channels, 1)
        self.beta = nn.Parameter(torch.zeros(1, channels, 1, 1))
        self.gamma = nn.Parameter(torch.zeros(1, channels, 1, 1))

    @staticmethod
    def simple_gate(x: torch.Tensor) -> torch.Tensor:
        left, right = x.chunk(2, dim=1)
        return left * right

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        y = self.dwconv(F.pad(self.conv1(self.norm1(x)), (1, 1, 1, 1), mode="replicate"))
        y = self.simple_gate(y)
        y = y * self.sca(F.adaptive_avg_pool2d(y, 1))
        x = x + self.beta * self.conv3(y)
        y = self.simple_gate(self.conv4(self.norm2(x)))
        return x + self.gamma * self.conv5(y)


class PresetFiLM(nn.Module):
    """Small learned FiLM/AdaIN affine per resolution level."""

    def __init__(self, embedding_size: int, channels: int, theme_size: int = 8) -> None:
        super().__init__()
        self.affine = nn.Linear(embedding_size, channels * 2)
        self.theme_affine = nn.Linear(theme_size, channels * 2, bias=False)
        # Start as identity conditioning, keeping the initial model well behaved.
        nn.init.zeros_(self.affine.weight)
        nn.init.zeros_(self.affine.bias)
        nn.init.zeros_(self.theme_affine.weight)

    def forward(
        self, x: torch.Tensor, condition: torch.Tensor, theme_condition: torch.Tensor
    ) -> torch.Tensor:
        scale, bias = self.affine(condition).chunk(2, dim=-1)
        theme_scale, theme_bias = self.theme_affine(theme_condition).chunk(2, dim=-1)
        scale, bias = scale + theme_scale, bias + theme_bias
        return x * (1 + scale[:, :, None, None]) + bias[:, :, None, None]


class NAFNetSmall(nn.Module):
    """Width-24 NAFNet for avatar, icon, and scene simplification.

    Inputs and outputs are RGB float tensors in [0, 1], shaped B×3×H×W. Input
    dimensions are padded to a multiple of eight internally and cropped back.
    ``preset`` accepts one preset name, integer ID, or one ID per batch element.
    """

    def __init__(
        self,
        width: int = WIDTH,
        encoder_blocks: Sequence[int] = ENCODER_BLOCKS,
        middle_blocks: int = MIDDLE_BLOCKS,
        decoder_blocks: Sequence[int] = DECODER_BLOCKS,
        *,
        classification: bool = False,
    ) -> None:
        super().__init__()
        if width != 24 or tuple(encoder_blocks) != ENCODER_BLOCKS:
            raise ValueError("M6 contract fixes width=24 and encoder blocks=[1,1,2,8]")
        if len(decoder_blocks) != 3 or middle_blocks < 1:
            raise ValueError("Expected three decoder depths and a non-empty bottleneck")
        self.width = width
        self.preset_embedding = nn.Embedding(len(PRESETS), 16)
        self.theme_embedding = nn.Embedding(len(THEMES), 8)
        nn.init.normal_(self.theme_embedding.weight, std=0.02)
        with torch.no_grad():
            self.theme_embedding.weight[THEMES["none"]].zero_()
        self.intro = nn.Conv2d(3, width, 3, padding=0)
        channels = [width * (2**level) for level in range(4)]
        self.encoder = nn.ModuleList(
            nn.Sequential(*(NAFBlock(c) for _ in range(depth)))
            for c, depth in zip(channels, encoder_blocks)
        )
        self.down = nn.ModuleList(
            nn.Conv2d(channels[i], channels[i + 1], 2, stride=2)
            for i in range(3)
        )
        self.middle = nn.Sequential(*(NAFBlock(channels[-1]) for _ in range(middle_blocks)))
        self.upsample = nn.ModuleList(
            nn.Upsample(scale_factor=2, mode="nearest") for _ in range(3)
        )
        self.up = nn.ModuleList(
            nn.Conv2d(channels[i + 1], channels[i], 3, padding=0)
            for i in reversed(range(3))
        )
        self.decoder = nn.ModuleList(
            nn.Sequential(*(NAFBlock(channels[level]) for _ in range(decoder_blocks[level - 1])))
            for level in (2, 1, 0)
        )
        self.film = nn.ModuleList(PresetFiLM(16, c) for c in channels)
        self.output_norm = LayerNorm2d(width)
        self.palettes: torch.Tensor
        self.classification = classification
        if classification:
            from engine.color import brand
            from ml.gen_pairs import PALETTES

            tables = [torch.tensor(brand(PALETTES[t]) if t != "none" else brand()) for t in THEMES]
            self.register_buffer("palettes", torch.stack(tables).float() / 255)
            self.class_head = nn.Conv2d(width, 32, 3, padding=0)
            return
        self.rgb_head = nn.Conv2d(width, 3, 3, padding=0)
        # Zero-init residual head so epoch 0 starts at exact input identity.
        nn.init.zeros_(self.rgb_head.weight)
        if self.rgb_head.bias is not None:
            nn.init.zeros_(self.rgb_head.bias)

    @staticmethod
    def _preset_ids(preset: str | int | torch.Tensor, batch: int, device: torch.device):
        if isinstance(preset, str):
            if preset not in PRESETS:
                raise ValueError(f"unknown preset: {preset}")
            return torch.full((batch,), PRESETS[preset], device=device, dtype=torch.long)
        if isinstance(preset, int):
            if preset not in PRESETS.values():
                raise ValueError(f"unknown preset ID: {preset}")
            return torch.full((batch,), preset, device=device, dtype=torch.long)
        if isinstance(preset, (tuple, list)):
            if len(preset) != batch:
                raise ValueError("preset count must match the batch")
            try:
                return torch.tensor(
                    [PRESETS[value] if isinstance(value, str) else int(value) for value in preset],
                    device=device,
                    dtype=torch.long,
                )
            except (KeyError, ValueError, TypeError) as exc:
                raise ValueError("unknown preset in batch") from exc
        ids = preset.to(device=device, dtype=torch.long)
        if ids.ndim == 0:
            ids = ids.reshape(1)
        return ids.reshape(-1)

    @staticmethod
    def _theme_ids(
        theme_id: str | int | torch.Tensor | list[str | int] | tuple[str | int, ...],
        batch: int,
        device: torch.device,
    ):
        if isinstance(theme_id, str):
            if theme_id not in THEMES:
                raise ValueError(f"unknown theme: {theme_id}")
            return torch.full((batch,), THEMES[theme_id], device=device, dtype=torch.long)
        if isinstance(theme_id, int):
            if theme_id not in THEMES.values():
                raise ValueError(f"unknown theme ID: {theme_id}")
            return torch.full((batch,), theme_id, device=device, dtype=torch.long)
        if isinstance(theme_id, (tuple, list)):
            if len(theme_id) != batch:
                raise ValueError("theme count must match the batch")
            try:
                return torch.tensor(
                    [THEMES[value] if isinstance(value, str) else int(value) for value in theme_id],
                    device=device,
                    dtype=torch.long,
                )
            except (KeyError, ValueError, TypeError) as exc:
                raise ValueError("unknown theme in batch") from exc
        ids = theme_id.to(device=device, dtype=torch.long)
        if ids.ndim == 0:
            ids = ids.reshape(1)
        ids = ids.reshape(-1)
        if ids.numel() == 1 and batch > 1:
            ids = ids.expand(batch)
        if ids.numel() != batch:
            raise ValueError("theme IDs must match the batch")
        return ids

    def forward(
        self,
        image: torch.Tensor,
        preset: str | int | torch.Tensor = "avatar",
        theme_id: str | int | torch.Tensor | list[str | int] | tuple[str | int, ...] = "none",
        *,
        return_logits: bool = False,
    ):
        if image.ndim != 4 or image.shape[1] != 3:
            raise ValueError("expected B×3×H×W RGB input")
        original_h, original_w = image.shape[-2:]
        pad_h, pad_w = (-original_h) % 8, (-original_w) % 8
        if pad_h or pad_w:
            image = F.pad(image, (0, pad_w, 0, pad_h), mode="replicate")
        condition = self.preset_embedding(self._preset_ids(preset, image.shape[0], image.device))
        theme_ids = self._theme_ids(theme_id, image.shape[0], image.device)
        theme_condition = self.theme_embedding(theme_ids)
        theme_condition = theme_condition.masked_fill((theme_ids == THEMES["none"])[:, None], 0)
        x = self.intro(F.pad(image, (1, 1, 1, 1), mode="replicate"))
        skips = []
        for level, block in enumerate(self.encoder):
            x = self.film[level](block(x), condition, theme_condition)
            skips.append(x)
            if level < len(self.down):
                x = self.down[level](x)
        x = self.film[-1](self.middle(x), condition, theme_condition)
        for index, (upsample, up, block) in enumerate(
            zip(self.upsample, self.up, self.decoder)
        ):
            level = len(self.up) - index - 1
            x = up(F.pad(upsample(x), (1, 1, 1, 1), mode="replicate")) + skips[level]
            x = self.film[level](block(x), condition, theme_condition)
        if self.classification:
            features = F.pad(self.output_norm(x), (1, 1, 1, 1), mode="replicate")
            logits = self.class_head(features)[..., :original_h, :original_w]
            if return_logits:
                return logits
            indices = logits.argmax(1).flatten(1)
            tables = torch.index_select(self.palettes, 0, theme_ids)
            rgb = tables.gather(1, indices.unsqueeze(-1).expand(-1, -1, 3))
            return rgb.transpose(1, 2).reshape(-1, 3, original_h, original_w)
        if return_logits:
            raise ValueError("logits require palette classification")
        delta = self.rgb_head(F.pad(self.output_norm(x), (1, 1, 1, 1), mode="replicate"))
        result = torch.clamp(image + delta, 0.0, 1.0)
        return result[..., :original_h, :original_w]


def parameter_count(model: nn.Module | None = None) -> int:
    """Count trainable parameters for the default M6 network."""
    model = model or NAFNetSmall()
    return sum(parameter.numel() for parameter in model.parameters() if parameter.requires_grad)
