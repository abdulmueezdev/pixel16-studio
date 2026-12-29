"""Offline two-pass forge. No model downloads or public gallery writes."""

from pathlib import Path

from PIL import Image, ImageOps

from ml.gen_pairs import DINOv2IdentityFloor
from ml.prepare_smoke_sources import canny_edges
from ml.teachers import decode_latents
from ml.themes.clearance import screen, verify_pins
from ml.themes.identity import KEYS, analyze, audit, prompt_slots, remove_key

SCALES = {
    "portrait": {
        "down": {"block_1": [0.35, 0.35], "block_2": [0.55, 0.70]},
        "mid": 0.55,
        "up": {"block_0": [0.35, 0.0, 0.25]},
    },
    "body": {
        "down": {"block_1": [0.25, 0.25], "block_2": [0.45, 0.20]},
        "mid": 0.50,
        "up": {"block_0": [0.30, 0.0, 0.20]},
    },
}
# Canny scale, conditioning fraction, minimum head cosine.
GATES = {"portrait": (0.75, 0.80, 0.72), "body": (0.85, 0.85, 0.65)}


def attach(pipe, paths, lora, device, offload):
    from transformers import CLIPVisionConfig, CLIPVisionModelWithProjection

    config = CLIPVisionConfig(
        hidden_act="gelu",
        hidden_size=1280,
        intermediate_size=5120,
        num_attention_heads=16,
        num_hidden_layers=32,
        patch_size=14,
        projection_dim=1024,
    )
    folder = paths["openclip"].parent
    if set(folder.iterdir()) != {paths["openclip"]}:
        raise ValueError("unexpected CLIP files")
    encoder = CLIPVisionModelWithProjection.from_pretrained(
        str(folder),
        config=config,
        local_files_only=True,
        use_safetensors=True,
        dtype=pipe.unet.dtype,
    )
    pipe.register_modules(image_encoder=encoder)
    ip = paths["ip_adapter"]
    pipe.load_ip_adapter(
        str(ip.parent),
        subfolder="",
        weight_name=ip.name,
        image_encoder_folder=None,
        local_files_only=True,
    )
    pipe.load_lora_weights(
        str(lora.parent),
        weight_name=lora.name,
        adapter_name="theme",
        local_files_only=True,
    )
    pipe.set_adapters("theme", adapter_weights=0.45)
    if offload:
        pipe.enable_model_cpu_offload()
    else:
        pipe.to(device)


def best(stage, render, inspect, similarity, source_head, source_colors, theme, seed):
    """Score three seeds, rejecting missing masks, identity drift and seams."""
    candidates = []
    attempts = []
    for n in range(seed, seed + 3):
        raw = render(n)
        try:
            sprite = remove_key(raw, theme)
            head, palette, _ = inspect(sprite)
            score = similarity(source_head, head)
            report = audit(sprite, source_colors, palette)
            report.update(seed=n, cosine=score)
            report["pass"] = report["pass"] and score >= GATES[stage][2]
            attempts.append(report)
            if report["pass"]:
                candidates.append((score, n, sprite))
        except ValueError as exc:
            attempts.append({"seed": n, "error": str(exc)})
    if not candidates:
        raise ValueError(f"{stage} failed all seeds: {attempts}")
    _, chosen, image = max(candidates)
    return image, {"chosen": chosen, "attempts": attempts}


def two_pass(teacher, plan, config, root: Path, lora, source, mannequin, seed):
    import torch

    screen(config)
    paths = verify_pins(root / config["recipe_root"])
    identity = DINOv2IdentityFloor(
        root / config["dinov2_bundle"], root / config["dinov2_manifest"]
    )
    device = config.get("device", "cpu")
    pipe = teacher.pipeline
    attach(
        pipe,
        paths,
        lora,
        device,
        device.startswith("cuda") and torch.cuda.get_device_capability()[0] < 8,
    )
    theme = plan["theme_id"]
    source_head, palette, edges = analyze(source, paths)
    prompt = f"{plan['lora_config']['trigger']}, {plan['lora_config']['prompt_style']}, {prompt_slots(palette)}, solid flat {KEYS[theme]} background"
    results = {}
    reference = source_head
    for stage in ("portrait", "body"):
        scale, factor, _ = GATES[stage]
        control = edges if stage == "portrait" else canny_edges(mannequin)
        pipe.set_ip_adapter_scale(SCALES[stage])

        def render(
            n,
            stage=stage,
            control=control,
            reference=reference,
            scale=scale,
            factor=factor,
        ):
            latents = pipe(
                prompt=f"{prompt}, {'hero portrait' if stage == 'portrait' else 'full body, feet visible'}",
                image=control,
                ip_adapter_image=reference.convert("RGB"),
                num_inference_steps=4,
                guidance_scale=0.0,
                adapter_conditioning_scale=scale,
                adapter_conditioning_factor=factor,
                generator=torch.Generator(device=device).manual_seed(n),
                output_type="latent",
                height=1024,
                width=1024,
            ).images
            return decode_latents(pipe, latents)

        sprite, report = best(
            stage,
            render,
            lambda img: analyze(img, paths),
            identity.similarity,
            source_head,
            palette,
            theme,
            seed,
        )
        results[stage] = (sprite, report)
        reference = sprite
    return results


def hero_source(path):
    """Require a reviewed source before reading the private local portrait."""
    from ml.teachers import verify_artifact_manifest

    verify_artifact_manifest(path, "CC0-1.0")
    with Image.open(path) as image:
        return ImageOps.pad(image.convert("RGB"), (1024, 1024))
