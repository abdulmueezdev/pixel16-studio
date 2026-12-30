"""Offline two-pass forge. No model downloads or public gallery writes."""

import time
from pathlib import Path

from PIL import Image, ImageOps

from ml import candidate_debug
from ml.gen_pairs import DINOv2IdentityFloor, IdentityRejected
from ml.pair_canary import InfraError
from ml.prepare_smoke_sources import canny_edges
from ml.teachers import decode_latents
from ml.themes.clearance import screen, verify_pins
from ml.themes.identity import (
    BACKDROPS,
    SCALES,
    IdentityQualityError,
    analyze,
    audit,
    prompt_slots,
    remove_key,
)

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


def best(
    stage, render, inspect, similarity, source_head, source_colors, theme, seed,
    seeds_per_attempt=3, *, debug_dir=None, attempt=1,
):
    """Choose the highest cosine among seeds passing every stage audit."""
    if type(seeds_per_attempt) is not int or seeds_per_attempt < 1:
        raise ValueError("seeds_per_attempt must be a positive integer")
    candidates = []
    attempts = []
    for n in range(seed, seed + seeds_per_attempt):
        raw = render(n)
        sprite = None
        stats: dict = {}
        try:
            sprite = remove_key(raw, theme, stats=stats)
            head, palette, _ = inspect(sprite)
            score = similarity(source_head, head)
            report = audit(sprite, source_colors, palette)
            report.update(seed=n, cosine=score, purge_fraction=stats["purge_fraction"])
            report["pass"] = report["pass"] and score >= GATES[stage][2]
            attempts.append(report)
            if report["pass"]:
                candidates.append((score, n, sprite))
        except IdentityQualityError as exc:
            attempts.append({"seed": n, "error": str(exc)})
        except Exception as exc:
            if debug_dir is not None:
                candidate_debug.save(debug_dir, theme, attempt, stage, source_head, sprite,
                                     {"seed": n, "error": str(exc)}, raw)
            raise
        if debug_dir is not None:
            candidate_debug.save(debug_dir, theme, attempt, stage, source_head, sprite,
                                 attempts[-1], raw if "error" in attempts[-1] else None)
    if not candidates:
        raise IdentityRejected(f"{stage} failed all seeds: {attempts}")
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
    return render_stages(
        pipe, plan, source, mannequin, identity, paths, device, seed, "body"
    )


def render_stages(
    pipe, plan, source, mannequin, identity, paths, device, seed, goal, deadline=None,
    *, seeds_per_attempt=3, debug_dir=None, attempt=1,
):
    """Reuse adapters for a batch, anchoring body candidates to the chosen portrait."""
    import torch

    theme = plan["theme_id"]

    def inspect(image):
        try:
            return analyze(image, paths)
        except IdentityQualityError:
            raise
        except Exception as exc:
            raise InfraError(f"INFRA_ERROR identity analysis: {exc}") from exc

    try:
        source_head, palette, edges = inspect(source)
    except IdentityQualityError as exc:
        if debug_dir is not None:
            candidate_debug.save(debug_dir, theme, attempt, "source", source, None,
                                 {"seed": seed, "error": str(exc)})
        raise IdentityRejected(str(exc)) from exc
    edges = ImageOps.pad(edges, (1024, 1024), method=Image.Resampling.NEAREST)
    prompt = f"{plan['lora_config']['trigger']}, {plan['lora_config']['prompt_style']}, {prompt_slots(palette)}, isolated on a {BACKDROPS[theme]}"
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
            if deadline is not None and time.monotonic() >= deadline:
                raise TimeoutError("pair time cap reached")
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
            inspect,
            identity.similarity,
            source_head,
            palette,
            theme,
            seed,
            seeds_per_attempt=seeds_per_attempt, debug_dir=debug_dir, attempt=attempt,
        )
        results[stage] = (sprite, report)
        if stage == goal:
            break
        reference = sprite
    return results


def hero_source(path):
    """Require a reviewed source before reading the private local portrait."""
    from ml.teachers import verify_artifact_manifest

    verify_artifact_manifest(path, "CC0-1.0")
    with Image.open(path) as image:
        return ImageOps.pad(image.convert("RGB"), (1024, 1024))
