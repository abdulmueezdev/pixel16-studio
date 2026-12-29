"""Offline SDXL base UNet training. Dry runs validate the plan without allocating a GPU."""

import argparse
import json
import os
from pathlib import Path

from ml.c1_scope import checkpoints
from ml.teachers import sha256_file, verify_directory_manifest
from ml.themes.bank import validate_bank_manifest
from ml.themes.clearance import screen
from ml.themes.exemplars import training_rows


def recipe(theme):
    if theme not in ("medieval", "darkfantasy"):
        raise ValueError("unknown theme")
    return json.loads((Path(__file__).parent / "lora" / f"{theme}.json").read_text())


def _training_dtype(torch):
    # Turing can report emulated BF16 support. Native BF16 starts at Ampere.
    return torch.bfloat16 if torch.cuda.get_device_capability()[0] >= 8 else torch.float16


def train(theme, bank, base, manifest, output, execute=False):
    cfg = recipe(theme)
    if bank.name == "training.json":
        cfg["checkpoints"] = checkpoints()
        cfg["steps"] = cfg["checkpoints"][-1]
    rows = (
        training_rows(bank)
        if bank.name == "training.json"
        else validate_bank_manifest(bank)
    )
    evidence = verify_directory_manifest(base, manifest, cfg["model_license"])
    screen(rows)
    for row in rows:
        row["caption"] = (
            cfg["trigger"] + ", " + (row.get("caption") or cfg["prompt_style"])
        )
    if evidence.get("repo_id") != cfg["training_base"] or any(
        row["theme_id"] != theme for row in rows
    ):
        raise ValueError("wrong SDXL base or exemplar theme")
    if not execute:
        return {"config": cfg, "exemplars": len(rows), "gpu_allocated": False}

    import bitsandbytes as bnb
    import numpy as np
    import torch
    from diffusers import DDPMScheduler, StableDiffusionXLPipeline
    from diffusers.optimization import get_cosine_schedule_with_warmup
    from diffusers.utils import convert_state_dict_to_diffusers
    from peft import LoraConfig, get_peft_model_state_dict
    from PIL import Image, ImageOps

    output.mkdir(parents=True, exist_ok=False)
    cache = output / "latents"
    cache.mkdir()
    torch.manual_seed(2026)
    dtype = _training_dtype(torch)
    pipe = StableDiffusionXLPipeline.from_pretrained(
        str(base),
        local_files_only=True,
        variant="fp16",
        torch_dtype=dtype,
        use_safetensors=True,
    )
    noise_schedule = DDPMScheduler.from_config(pipe.scheduler.config)
    if noise_schedule.config.prediction_type != "epsilon":
        raise ValueError("expected SDXL epsilon prediction")
    for module in (pipe.vae, pipe.unet, pipe.text_encoder, pipe.text_encoder_2):
        module.requires_grad_(False)
    pipe.vae.float().to("cuda")
    pipe.vae.enable_tiling()
    with torch.no_grad():
        for row in rows:
            with Image.open(bank.parent / row["file"]) as src:
                rgba = ImageOps.pad(
                    src.convert("RGBA"), (1024, 1024), method=Image.Resampling.NEAREST
                )
                rgb = Image.new("RGB", rgba.size, "gray")
                rgb.paste(rgba, mask=rgba.getchannel("A"))
            x = (
                torch.tensor(np.asarray(rgb), device="cuda").permute(2, 0, 1)[None]
                / 127.5
                - 1
            )
            z = pipe.vae.encode(x).latent_dist.sample() * pipe.vae.config.scaling_factor
            torch.save(z.cpu(), cache / (row["id"] + ".pt"))
        pipe.vae.cpu()
        del pipe.vae
        pipe.text_encoder.to("cuda")
        pipe.text_encoder_2.to("cuda")
        prompts = {}
        for caption in {
            "",
            *(row.get("caption") or cfg["prompt_style"] for row in rows),
        }:
            tokens, _, pooled, _ = pipe.encode_prompt(
                prompt=caption, device="cuda", do_classifier_free_guidance=False
            )
            prompts[caption] = (tokens.cpu(), pooled.cpu())
        pipe.text_encoder.cpu()
        pipe.text_encoder_2.cpu()
        del pipe.text_encoder, pipe.text_encoder_2

    net = pipe.unet.to("cuda").train()
    net.enable_gradient_checkpointing()
    net.add_adapter(
        LoraConfig(
            r=cfg["rank"], lora_alpha=cfg["alpha"], target_modules=cfg["target_modules"]
        )
    )
    params = [p for p in net.parameters() if p.requires_grad]
    for param in params:
        param.data = param.data.float()
    optimizer = bnb.optim.AdamW8bit(params, lr=cfg["lr"], weight_decay=0.05)
    schedule = get_cosine_schedule_with_warmup(
        optimizer, round(cfg["steps"] * cfg["warmup"]), cfg["steps"]
    )
    scaler = torch.amp.GradScaler("cuda", enabled=dtype == torch.float16)
    time_ids = torch.tensor(
        [[1024, 1024, 0, 0, 1024, 1024]], device="cuda", dtype=dtype
    )
    for step in range(1, cfg["steps"] + 1):
        optimizer.zero_grad(set_to_none=True)
        for micro in range(2):
            row = rows[((step - 1) * 2 + micro) % len(rows)]
            x = torch.load(
                cache / (row["id"] + ".pt"), weights_only=True, map_location="cuda"
            )
            if torch.rand(()) < 0.5:
                x = x.flip(-1)
            caption = row.get("caption") or cfg["prompt_style"]
            tokens, pooled = prompts[
                "" if torch.rand(()) < cfg["caption_dropout"] else caption
            ]
            noise = torch.randn_like(x) + cfg["noise_offset"] * torch.randn_like(
                x[:, :, :1, :1]
            )
            t = torch.randint(
                noise_schedule.config.num_train_timesteps, (1,), device="cuda"
            )
            noisy = noise_schedule.add_noise(x, noise, t)
            alpha = noise_schedule.alphas_cumprod.to(x.device)[t]
            snr = alpha / (1 - alpha)
            with torch.autocast("cuda", dtype=dtype):
                pred = net(
                    noisy,
                    t,
                    tokens.cuda(),
                    added_cond_kwargs={
                        "text_embeds": pooled.cuda(),
                        "time_ids": time_ids,
                    },
                ).sample
                loss = (
                    (pred.float() - noise).square().mean()
                    * snr.clamp_max(cfg["min_snr"])
                    / snr
                ).mean()
            scaler.scale(loss / 2).backward()
        scaler.unscale_(optimizer)
        torch.nn.utils.clip_grad_norm_(params, 1.0)
        scaler.step(optimizer)
        scaler.update()
        schedule.step()
        if step == 1 or step % 25 == 0:
            print(f"[c1] {theme} LoRA step={step}/{cfg['steps']} loss={loss.item():.5f}", flush=True)
        if step in cfg["checkpoints"]:
            path = output / f"{theme}-{step}.safetensors"
            state = convert_state_dict_to_diffusers(get_peft_model_state_dict(net))
            # Diffusers defaults alpha to rank when importing plain LoRA tensors.
            for name in state:
                if ".up." in name:
                    state[name] = state[name] * (cfg["alpha"] / cfg["rank"])
            pipe.save_lora_weights(
                output,
                unet_lora_layers=state,
                weight_name=path.name,
                safe_serialization=True,
            )
            record = {
                "artifact": path.name,
                "step": step,
                "bank_sha256": sha256_file(bank),
                "theme_id": theme,
                "theme_exemplar_manifest": os.path.relpath(bank, output),
                "license": evidence["license"],
                "revision": evidence["revision"],
                "source_url": evidence["source_url"],
                "use_restrictions_included": True,
                "sha256": sha256_file(path),
            }
            Path(str(path) + ".license.json").write_text(json.dumps(record, indent=2))
            if step == cfg["steps"]:
                final = output / f"{theme}.safetensors"
                final.hardlink_to(path)
                record["artifact"] = final.name
                Path(str(final) + ".license.json").write_text(
                    json.dumps(record, indent=2)
                )
    return {"checkpoints": cfg["checkpoints"], "theme": theme}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--theme", required=True)
    for arg in ("bank", "base", "manifest", "output"):
        parser.add_argument("--" + arg, required=True, type=Path)
    parser.add_argument("--execute", action="store_true")
    print(json.dumps(train(**vars(parser.parse_args()))))
