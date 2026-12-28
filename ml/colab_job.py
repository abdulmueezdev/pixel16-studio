"""Colab entrypoint; all model, pair, loss, train, and export logic stays in modules."""

from __future__ import annotations

import gc
import hashlib
import json
import sys
from pathlib import Path

PARCHMENT = (247, 243, 234)
MIDNIGHT = (28, 36, 71)


def _render_samples(
    model,
    dataset_path: Path,
    samples_dir: Path,
    device,
    sample_quotas: dict[str, int] | None = None,
) -> list[dict]:
    import numpy as np
    import torch
    from PIL import Image, ImageDraw

    from ml.train_student import PairTarDataset, _project_and_ssim

    samples_dir.mkdir(parents=True, exist_ok=True)
    raw_quotas = sample_quotas or {"avatar": 4, "icon": 1, "scene": 1}
    quotas = [(preset, int(raw_quotas.get(preset, 0))) for preset in ("avatar", "icon", "scene")]
    selected: list[int] = []
    with PairTarDataset(dataset_path, "validation") as validation:
        by_preset: dict[str, list[int]] = {"avatar": [], "icon": [], "scene": []}
        for idx, record in enumerate(validation.records):
            if record["preset"] in by_preset:
                by_preset[record["preset"]].append(idx)
        for preset, count in quotas:
            if count > 0:
                selected.extend(by_preset[preset][:count])
        model.eval()
        results: list[dict] = []
        for slot, idx in enumerate(selected):
            row = validation[idx]
            record = validation.records[idx]
            preset = row["preset"]
            ref = row["reference"]
            visible = ref[3].numpy() >= 0.5
            inp = row["input"][:3].unsqueeze(0).to(device)
            with torch.inference_mode():
                pred = model(inp, preset, row["theme_id"])[0].cpu()
            v1_proj, v1_ssim = _project_and_ssim(row["input"][:3], ref, preset, row["theme_id"])
            v2_proj, v2_ssim = _project_and_ssim(pred, ref, preset, row["theme_id"])

            def to_tile(rgb_arr: np.ndarray, mask: np.ndarray, h: int, w: int) -> Image.Image:
                scale = max(1, 256 // h)
                matted = np.where(mask[..., None], rgb_arr, np.asarray(PARCHMENT) / 255.0)
                img = Image.fromarray(np.rint(np.clip(matted, 0.0, 1.0) * 255.0).astype(np.uint8))
                return img.resize((w * scale, h * scale), Image.Resampling.NEAREST)

            src_arr = row["input"][:3].permute(1, 2, 0).numpy()
            h, w = src_arr.shape[:2]
            v1_tile = to_tile(v1_proj, visible, h, w)
            v2_tile = to_tile(v2_proj, visible, h, w)
            tile_w, tile_h = v1_tile.size
            source_tile: Image.Image | None = None
            src_member_name = record.get("files", {}).get("source")
            if src_member_name and src_member_name in validation._members:
                stream = validation._stream().extractfile(validation._members[src_member_name])
                if stream is not None:
                    with Image.open(stream) as opened:
                        rgba = opened.convert("RGBA")
                    bg = Image.new("RGBA", rgba.size, (*PARCHMENT, 255))
                    matted_src = Image.alpha_composite(bg, rgba).convert("RGB")
                    source_tile = matted_src.resize((tile_w, tile_h), Image.Resampling.LANCZOS)
            if source_tile is None:
                source_tile = to_tile(src_arr, visible, h, w)
            tiles = [
                ("Source", source_tile),
                (f"v1 SSIM {v1_ssim:.3f}", v1_tile),
                (f"v2 SSIM {v2_ssim:.3f}", v2_tile),
            ]
            tile_w, tile_h = tiles[0][1].size
            header_h, divider = 22, 2
            canvas = Image.new("RGB", (tile_w * 3 + divider * 4, tile_h + header_h + divider * 2), PARCHMENT)
            draw = ImageDraw.Draw(canvas)
            for col, (label, tile) in enumerate(tiles):
                x = divider + col * (tile_w + divider)
                draw.rectangle((x - divider, 0, x + tile_w + divider - 1, canvas.height - 1), outline=MIDNIGHT, width=divider)
                draw.text((x + 6, 5), f"{preset}: {label}", fill=MIDNIGHT)
                canvas.paste(tile, (x, header_h + divider))
            filename = f"sample-{slot + 1:02d}-{preset}-{record.get('id', idx)}.png"
            canvas.save(samples_dir / filename, format="PNG")
            results.append({
                "file": filename,
                "preset": preset,
                "pair_id": record.get("id"),
                "v1_ssim": round(v1_ssim, 6),
                "v2_ssim": round(v2_ssim, 6),
            })
    return results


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
    from ml.remote_weights import ensure_job_weights
    from ml.teachers import load_teacher
    from ml.train_student import load_lpips, train, verify_lpips_bundle

    config_path = Path("/content/m6/config.json")
    config = json.loads(config_path.read_text())

    def local_path(value: str) -> Path:
        path = Path(value)
        return path if path.is_absolute() else config_path.parent / path

    print("[colab] stage 1/5: verifying/downloading pinned weights", flush=True)
    ensure_job_weights(config, config_path.parent)
    verify_lpips_bundle(local_path(config["lpips_bundle"]), local_path(config["lpips_manifest"]))
    teacher_config_path = local_path(config["teacher_config"])
    teacher_config = json.loads(teacher_config_path.read_text())
    if (
        teacher_config.get("dtype") == "bfloat16"
        and torch.cuda.is_available()
        and torch.cuda.get_device_capability(0)[0] < 8
    ):
        print("[colab] GPU lacks native bf16 (sm < 80); falling back to float16 teacher + fp32 VAE", flush=True)
        teacher_config["dtype"] = "float16"
    teacher = load_teacher(teacher_config, root=teacher_config_path.parent)
    identity = DINOv2IdentityFloor(
        local_path(config["dinov2_bundle"]), local_path(config["dinov2_manifest"]),
        device=teacher_config.get("device", "cuda"),
    )
    dataset = local_path(config["dataset"])
    print("[colab] stage 2/5: generating filtered pairs", flush=True)
    pair_report = generate_pairs(
        local_path(config["source_manifest"]), dataset, teacher=teacher,
        identity_scorer=identity,
        identity_floor=config.get("dinov2_min_cosine", config.get("identity_floor", 0.72)),
        ssim_floors=config.get("pair_ssim_floors"),
        min_pairs=config.get("min_pairs", 5000),
        max_pairs=config.get("max_pairs"),
        max_attempts=config.get("max_attempts"),
        max_seconds=config.get("max_seconds"),
        require_splits=True,
        seed=config.get("seed", 2026),
    )
    print(f"[colab] pairs done: {json.dumps(pair_report, sort_keys=True)}", flush=True)
    del teacher, identity
    gc.collect()
    if torch.cuda.is_available():
        torch.cuda.empty_cache()

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    model = NAFNetSmall().to(device)
    discriminator = PatchDiscriminator().to(device)
    resume_checkpoint = None
    if config.get("resume"):
        resume_checkpoint = torch.load(local_path(config["resume"]), map_location=device, weights_only=True)
        model.load_state_dict(resume_checkpoint["model"])
        discriminator.load_state_dict(resume_checkpoint["discriminator"])
    lpips = load_lpips(local_path(config["lpips_bundle"]), local_path(config["lpips_manifest"]), device)
    batch_size = int(config.get("batch_size", 16))
    if torch.cuda.is_available() and torch.cuda.get_device_capability(0)[0] < 8:
        batch_size = min(batch_size, int(config.get("t4_batch_size", 8)))
    print(f"[colab] stage 3/5: training NAFNet-Small student (batch_size={batch_size})", flush=True)
    training_report = train(
        dataset, model=model, discriminator=discriminator, lpips=lpips,
        device=device, epochs=config.get("epochs", 50), batch_size=batch_size,
        checkpoint_dir=local_path(config["checkpoint_dir"]), seed=config.get("seed", 2026),
        resume_checkpoint=resume_checkpoint,
    )
    print("[colab] stage 4/5: exporting FP16-conv ONNX and checking held-out parity", flush=True)
    export_report = export_model(
        model, local_path(config["onnx_output"]), height=config.get("export_height", 256),
        width=config.get("export_width", 256), opset=config.get("opset", 18),
        validation_archive=dataset, themed=bool(config.get("theme_exemplar_manifest")),
    )
    print("[colab] stage 5/5: rendering side-by-side validation samples", flush=True)
    sample_report = _render_samples(
        model.to(device),
        dataset,
        local_path(config.get("samples_dir", "samples")),
        device,
        sample_quotas=config.get("sample_quotas"),
    )
    digest = hashlib.sha256(local_path(config["onnx_output"]).read_bytes()).hexdigest()
    report = {
        "pairs": pair_report,
        "training": training_report,
        "onnx": export_report,
        "onnx_sha256": digest,
        "samples": sample_report,
        "device": torch.cuda.get_device_name(0) if device.type == "cuda" else "cpu",
    }
    report_path = local_path(config.get("report", "report.json"))
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(json.dumps(report, indent=2, sort_keys=True))
    print(json.dumps(report, sort_keys=True), flush=True)


if __name__ == "__main__":
    main()
