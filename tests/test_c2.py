import io
import json
import subprocess
import tarfile

import pytest
import torch
from PIL import Image

from ml.c2_job import EPOCHS, gate, prepare
from ml.gen_pairs import PALETTES, pixel_hash
from ml.losses import PatchDiscriminator
from ml.model import NAFNetSmall
from ml.train_student import train


def archive(path, theme, leak=False):
    with tarfile.open(path, "w") as tar:

        def add(name, blob):
            member = tarfile.TarInfo(name)
            member.size = len(blob)
            tar.addfile(member, io.BytesIO(blob))

        rows = []
        for i, split in enumerate(("train", "validation")):
            frame = Image.new("RGBA", (32, 32), (70 + 20 * i, 90, 60, 255))
            frame.paste("#b19e41", (10, 10, 22, 22))
            stream = io.BytesIO()
            frame.save(stream, format="PNG")
            name = f"{split}.png"
            add(name, stream.getvalue())
            rows.append(
                json.dumps(
                    {
                        "preset": "avatar",
                        "theme_id": theme,
                        "split": split,
                        "identity_group": "same" if leak else split,
                        "source_id": "fixture",
                        "source_url": "https://example.org/fixture",
                        "license": "CC0-1.0",
                        "license_url": "https://creativecommons.org/publicdomain/zero/1.0/",
                        "attribution": "test",
                        "seed": 9,
                        "teacher": {
                            "lora": {
                                "theme_id": theme,
                                "license": "CreativeML Open RAIL++-M",
                                "use_restrictions_included": True,
                                "bank_sha256": "a" * 64,
                                "sha256": "b" * 64,
                            }
                        },
                        "identity_audit": {
                            "chosen": 9,
                            "attempts": [{"pass": True, "seed": 9}],
                        },
                        "pixel_sha256": {
                            key: pixel_hash(frame)
                            for key in ("source", "teacher", "clean")
                        },
                        "files": dict.fromkeys(
                            ("source", "teacher", "input", "reference", "clean"), name
                        ),
                    }
                )
            )
        add("pairs.jsonl", "\n".join(rows).encode())
    return path


def test_c2_training_and_launch(tmp_path):
    torch.set_num_threads(1)
    inputs = [archive(tmp_path / f"{theme}.tar", theme) for theme in PALETTES]
    pairs = tmp_path / "pairs.tar"
    counts = prepare(inputs, pairs)
    assert len(counts) == 4 and EPOCHS == 50
    run = subprocess.run(
        ["bash", "work/c2/run_colab_c2.sh", "--dry-run", str(pairs)],
        capture_output=True,
        text=True,
        check=True,
    )
    assert "CPU_READY" in run.stdout
    model = NAFNetSmall()
    assert any(isinstance(m, torch.nn.ReplicationPad2d) for m in model.modules())
    report = train(
        pairs,
        model=model,
        discriminator=PatchDiscriminator(),
        dino=torch.nn.L1Loss(),
        device=torch.device("cpu"),
        epochs=1,
        batch_size=1,
        checkpoint_dir=tmp_path / "checkpoints",
        themed_avatars=True,
    )
    assert report["steps"] == 2
    assert (
        gate(report)["minimum_palette_accuracy"]
        == report["v1_reference"]["palette_accuracy"] - 0.02
    )
    assert (tmp_path / "checkpoints/student-best.pt").is_file()


def test_c2_leakage(tmp_path):
    with pytest.raises(ValueError, match="leakage"):
        prepare(
            [archive(tmp_path / "bad.tar", "medieval", True)], tmp_path / "pairs.tar"
        )


def test_c2_joint_gate():
    avatar = {"ssim": 0.8901706384198982, "max_border_dL": 0.03}
    report = {
        "v1_reference": {"palette_accuracy": 0.9},
        "validation": {"palette_accuracy": 0.88, "by_preset": {"avatar": avatar}},
    }
    assert gate(report)["pass"]
    for key, bad in [("ssim", 0.89), ("max_border_dL", 0.0301)]:
        original = avatar[key]
        avatar[key] = bad
        assert not gate(report)["pass"]
        avatar[key] = original
    report["v1_reference"]["palette_accuracy"] = 0.91
    assert not gate(report)["pass"]
