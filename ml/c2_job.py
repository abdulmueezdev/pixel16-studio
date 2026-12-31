"""Shared C2 training and evaluation. No pinning or model publication."""

import json
from pathlib import Path

import onnx
import torch

from engine.spatial import SSIM_FLOORS
from ml.colab_job import _render_samples
from ml.export_onnx import export_model
from ml.losses import DinoPatchDistance, PatchDiscriminator
from ml.model import THEMES, NAFNetSmall
from ml.recalibrate_palette import recalibrate
from ml.teachers import sha256_file
from ml.train_student import PairTarDataset, train


def verify_export(path, report):
    """Check that themed conditioning and edge replication survived export."""
    graph = onnx.load(path).graph
    pads = [node for node in graph.node if node.op_type == "Pad"]
    if not pads or not all(
        any(attr.name == "mode" and attr.s == b"edge" for attr in pad.attribute)
        for pad in pads
    ):
        raise ValueError("missing replicate padding")
    parity = report["parity"]
    if (
        {i.name for i in graph.input} != {"image", "theme_id", "preset_id"}
        or report["opset"] != 18
        or not report["fp16_conv_tensors"]
        or not parity["allclose"]
        or parity["samples"] != 12
        or set(parity["theme_ids_checked"])
        != {THEMES["medieval"], THEMES["darkfantasy"]}
    ):
        raise ValueError("incomplete themed ONNX verification")
    return len(pads)


def seam_gate(student: dict, v1: dict, clean: dict) -> bool:
    """Apply A25 to matched validation pair IDs before visual review."""
    if not student or student.keys() != v1.keys() or student.keys() != clean.keys():
        raise ValueError("seam checks require identical nonempty validation splits")
    return all(student[k] <= max(v1[k], clean[k]) + 0.005 for k in student)


def run(archive: Path, output: Path, encoder, *, synthetic: bool, checkpoints: Path,
        variant: str = "regression"):
    """Train the actual NAFNet, export its best epoch and evaluate identical splits."""
    device = torch.device("cpu" if synthetic else "cuda")
    counts = {}
    for split in ("train", "validation"):
        with PairTarDataset(archive, split) as dataset:
            if any(bool(row.get("synthetic")) != synthetic for row in dataset.records):
                raise ValueError("real and synthetic execution modes cannot mix")
            counts[split] = len(dataset)
    torch.manual_seed(2026)
    if variant not in ("regression", "classification"):
        raise ValueError("invalid C2 variant")
    model = NAFNetSmall(classification=variant == "classification")
    training = train(
        archive,
        model=model,
        discriminator=PatchDiscriminator(),
        dino=DinoPatchDistance(encoder),
        device=device,
        epochs=2 if synthetic else 50,
        batch_size=2 if synthetic else 8,
        checkpoint_dir=checkpoints,
        themed_avatars=True,
    )
    if not any(
        w.count_nonzero()
        for k, w in model.named_parameters()
        if k.endswith("theme_affine.weight")
    ):
        raise ValueError("theme FiLM weights did not update")
    name = "SYNTHETIC-ONLY.onnx" if synthetic else "student_fp16.onnx"
    path = output / name
    size = 32 if synthetic else 256
    print("[c2] exporting best checkpoint", flush=True)
    exported = export_model(
        model,
        path,
        height=size,
        width=size,
        validation_archive=archive,
        themed_avatars=True,
    )
    pads = verify_export(path, exported)
    report = {
        "phase": "C2",
        **({"variant": variant} if model.classification else {}),
        "synthetic": synthetic,
        "device": str(device),
        "counts": counts,
        "status": "SYNTHETIC_REHEARSAL_ONLY" if synthetic else "HELD_FOR_REVIEW",
        "pairs_sha256": sha256_file(archive),
        "training": training,
        "onnx": exported,
        "onnx_sha256": sha256_file(path),
        "replicate_pads": pads,
    }
    palette = recalibrate(report)
    if palette != training["promotion_gate"]:
        raise ValueError("fresh palette recalibration mismatch")
    avatar = training["validation"]["by_preset"]["avatar"]
    v1 = training["v1_reference"]
    report["absolute_diagnostics"] = {
        "avatar_ssim": avatar["ssim"] >= SSIM_FLOORS["avatar"],
        "border": avatar["max_border_dL"] <= 0.03,
    }
    report["visual_review"] = "PENDING"
    report["checks"] = {
        "avatar_ssim": avatar["ssim"] >= v1["by_preset"]["avatar"]["ssim"],
        "border": seam_gate(training["validation"]["seams"], v1["seams"], v1["clean_seams"]),
        "palette": palette["pass"],
        "parity": True,
        "theme_film_updated": True,
    }
    report["samples"] = _render_samples(
        model, archive, output / "review", torch.device("cpu"), {"avatar": 6}
    )
    (output / "report.json").write_text(json.dumps(report, indent=2, allow_nan=False))
    print(
        json.dumps(
            {k: report[k] for k in ("status", "counts", "checks", "replicate_pads")}
        ),
        flush=True,
    )
    print(json.dumps(exported["parity"]), flush=True)
