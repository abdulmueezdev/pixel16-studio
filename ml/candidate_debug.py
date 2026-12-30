"""Opt-in candidate evidence. Never write under the pair packer's staging tree."""

import json
from pathlib import Path

from PIL.PngImagePlugin import PngInfo

LABEL = "NOT_FOR_TRAINING"


def directory(root, theme, attempt, *, fresh=False):
    if theme not in ("medieval", "darkfantasy", "none") or type(attempt) is not int:
        raise ValueError("invalid candidate path")
    folder = Path(root) / theme / f"{attempt:04d}"
    folder.mkdir(parents=True, exist_ok=not fresh)
    return folder


def _png(image, path):
    info = PngInfo()
    info.add_text("Usage", LABEL)
    image.save(path, pnginfo=info)


def save(root, theme, attempt, stage, source, sprite, report, raw=None):
    """Store one seed immediately, even if later seeds or gates fail."""
    folder = directory(root, theme, attempt)
    if stage not in ("portrait", "body", "source", "teacher"):
        raise ValueError("invalid candidate stage")
    stem = folder / f"{int(report['seed'])}-{stage}"
    if not (folder / "source.png").exists():
        _png(source, folder / "source.png")
    if sprite is not None:
        _png(sprite, stem.with_suffix(".png"))
    if raw is not None:
        _png(raw, stem.with_suffix(".raw.png"))
    data = dict(report, usage=LABEL, theme=theme, attempt=attempt, stage=stage)
    stem.with_suffix(".json").write_text(json.dumps(data, indent=2, default=float))


def finish(root, theme, attempt, reason, chosen=None):
    """Record the pair outcome separately from each seed's identity audit."""
    if root is not None:
        folder = directory(root, theme, attempt)
        (folder / "decision.json").write_text(
            json.dumps(
                {
                    "usage": LABEL,
                    "accepted": reason is None,
                    "reason": reason,
                    "chosen": chosen,
                }
            )
        )
