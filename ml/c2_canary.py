"""A28 CPU falsifier on the fixed B58 intake."""

import sys
from pathlib import Path

import torch

from ml.gen_pairs import PALETTES
from ml.losses import palette_cross_entropy, palette_labels
from ml.model import THEMES, NAFNetSmall
from ml.teachers import sha256_file
from ml.train_student import PairTarDataset, _project_and_ssim

B58_SHA = "58e8d6034bb4a3691953366357272533ac172c4014f4e2ed92a5d14288a2c7f8"


def canary(archive: Path) -> None:
    """Verify all labels and fit the first four training rows per theme."""
    if sha256_file(archive) != B58_SHA:
        raise ValueError("expected B58 intake")
    torch.manual_seed(2026)
    model = NAFNetSmall(classification=True)
    rows = []
    labels = []
    for split in ("train", "validation"):
        with PairTarDataset(archive, split) as dataset:
            for theme in PALETTES:
                table = model.palettes[THEMES[theme]]
                group = [
                    dataset[i]
                    for i, r in enumerate(dataset.records)
                    if r["theme_id"] == theme
                ]
                maps = palette_labels(torch.stack([r["clean"] for r in group]), table)
                print(
                    split, theme, len(group), "exact visible", int((maps != -100).sum())
                )
                if split == "train":
                    rows.extend(group[:4])
                    labels.append(maps[:4])
    target = torch.cat(labels)
    images = torch.stack([r["input"][:3] for r in rows])
    themes = [r["theme_id"] for r in rows]
    optimizer = torch.optim.AdamW(model.parameters(), lr=0.003, weight_decay=1e-4)
    scheduler = torch.optim.lr_scheduler.CosineAnnealingLR(optimizer, T_max=300)
    visible = target != -100
    for step in range(301):
        logits = model(images, "avatar", themes, return_logits=True)
        loss = palette_cross_entropy(logits, target)
        if step % 25 == 0:
            with torch.no_grad():
                accuracy = (
                    (logits.argmax(1)[visible] == target[visible]).float().mean().item()
                )
                rgb = model(images, "avatar", themes)
                scores = [
                    _project_and_ssim(x, r["reference"], "avatar", r["theme_id"])[1]
                    for x, r in zip(rgb, rows)
                ]
                print(
                    f"{step} {loss.item():.6f} {accuracy:.6f} {sum(scores) / len(rows):.6f}",
                    flush=True,
                )
                if accuracy >= 0.95:
                    return
        if step == 300:
            raise SystemExit("A28 failed, no GPU allocation")
        optimizer.zero_grad(set_to_none=True)
        loss.backward()
        optimizer.step()
        scheduler.step()


if __name__ == "__main__":
    canary(Path(sys.argv[1]))
