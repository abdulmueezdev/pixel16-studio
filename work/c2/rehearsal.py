"""Synthetic CPU fixtures only. Never stage these samples as C1 data."""

import io
import json
import tarfile
from types import SimpleNamespace

import torch
from PIL import Image

from ml.gen_pairs import PALETTES


class PatchFixture(torch.nn.Module):
    """Offline stand-in exercising the frozen patch loss without DINO weights."""

    def forward(self, pixel_values, output_hidden_states):
        features = torch.nn.functional.avg_pool2d(pixel_values, 14, 14)
        patches = features.flatten(2).transpose(1, 2)
        tokens = torch.cat((patches[:, :1] * 0, patches), dim=1)
        return SimpleNamespace(hidden_states=[tokens] * 13)


def synthetic_pairs(path, *, classification=False):
    """Build disjoint training and validation groups in a temporary archive."""
    rows = []
    with tarfile.open(path, "x:") as archive:

        def add(name, payload):
            info = tarfile.TarInfo(name)
            info.size = len(payload)
            archive.addfile(info, io.BytesIO(payload))

        for i in range(8):
            for theme in PALETTES:
                name = f"synthetic-{theme}-{i}"
                source = Image.new("RGBA", (32, 32), (40 + 4 * i, 65, 88, 255))
                source.paste("#e5af78", (10, 4, 22, 15))
                source.paste("#907651", (6 + i, 15, 27, 29))
                target = source.copy()
                color = "#78803a" if theme == "medieval" else "#991839"
                target.paste(color, (6 + i, 15, 27, 29))
                if classification:
                    from engine.color import brand

                    colors = brand(PALETTES[theme])
                    for index, box in enumerate(((0, 0, 32, 32), (10, 4, 22, 15), (6 + i, 15, 27, 29))):
                        target.paste(tuple(map(int, colors[index])) + (255,), box)
                files = {}
                for label, frame in (("input", source), ("clean", target)):
                    buf = io.BytesIO()
                    frame.save(buf, "PNG")
                    files[label] = f"{name}-{label}.png"
                    add(files[label], buf.getvalue())
                files.update(
                    reference=files["input"],
                    source=files["input"],
                    teacher=files["clean"],
                )
                rows.append(
                    json.dumps(
                        {
                            "synthetic": True,
                            "id": name,
                            "identity_group": f"fixture-{i}",
                            "split": "train" if i < 2 else "validation",
                            "theme_id": theme,
                            "preset": "avatar",
                            "files": files,
                        }
                    )
                )
        add("pairs.jsonl", "\n".join(rows).encode())
