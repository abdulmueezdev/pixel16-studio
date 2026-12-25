"""Colab entrypoint; all model, pair, loss, train, and export logic stays in modules."""

from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path


def main() -> None:
    project = Path("/content/pixel16")
    if not project.is_dir():
        raise SystemExit("/content/pixel16 source bundle is missing")
    sys.path.insert(0, str(project))
    import torch

    from ml.export_onnx import export_model
    from ml.gen_pairs import DINOv2IdentityFloor, generate_pairs
    from ml.losses import PatchDiscriminator
    from ml.model import NAFNetSmall
    from ml.teachers import load_teacher
    from ml.train_student import load_lpips, train, verify_lpips_bundle

    config_path = Path("/content/m6/config.json")
    config = json.loads(config_path.read_text())

    def local_path(value: str) -> Path:
        path = Path(value)
        return path if path.is_absolute() else config_path.parent / path

    verify_lpips_bundle(local_path(config["lpips_bundle"]), local_path(config["lpips_manifest"]))
    teacher_config_path = local_path(config["teacher_config"])
    teacher_config = json.loads(teacher_config_path.read_text())
    teacher = load_teacher(teacher_config, root=teacher_config_path.parent)
    identity = DINOv2IdentityFloor(
        local_path(config["dinov2_bundle"]), local_path(config["dinov2_manifest"]),
        device=teacher_config.get("device", "cuda"),
    )
    dataset = local_path(config["dataset"])
    pair_report = generate_pairs(
        local_path(config["source_manifest"]), dataset, teacher=teacher,
        identity_scorer=identity, identity_floor=config.get("identity_floor", 0.72),
        min_pairs=config.get("min_pairs", 5000),
        max_pairs=config.get("max_pairs"),
        max_attempts=config.get("max_attempts"),
        max_seconds=config.get("max_seconds"),
        require_splits=True,
        seed=config.get("seed", 2026),
    )
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    model = NAFNetSmall().to(device)
    discriminator = PatchDiscriminator().to(device)
    resume_checkpoint = None
    if config.get("resume"):
        resume_checkpoint = torch.load(local_path(config["resume"]), map_location=device, weights_only=True)
        model.load_state_dict(resume_checkpoint["model"])
        discriminator.load_state_dict(resume_checkpoint["discriminator"])
    lpips = load_lpips(local_path(config["lpips_bundle"]), local_path(config["lpips_manifest"]), device)
    training_report = train(
        dataset, model=model, discriminator=discriminator, lpips=lpips,
        device=device, epochs=config.get("epochs", 50), batch_size=config.get("batch_size", 16),
        checkpoint_dir=local_path(config["checkpoint_dir"]), seed=config.get("seed", 2026),
        resume_checkpoint=resume_checkpoint,
    )
    export_report = export_model(
        model, local_path(config["onnx_output"]), height=config.get("export_height", 256),
        width=config.get("export_width", 256), opset=config.get("opset", 18),
        validation_archive=dataset,
    )
    digest = hashlib.sha256(local_path(config["onnx_output"]).read_bytes()).hexdigest()
    report = {"pairs": pair_report, "training": training_report, "onnx": export_report,
              "onnx_sha256": digest, "device": torch.cuda.get_device_name(0) if device.type == "cuda" else "cpu"}
    report_path = local_path(config.get("report", "report.json"))
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(json.dumps(report, indent=2, sort_keys=True))
    print(json.dumps(report, sort_keys=True))


if __name__ == "__main__":
    main()
