"""Offline-only SDXL-Lightning + T2I-Adapter teacher loading."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

from PIL import Image

from ml.themes.clearance import screen


def sha256_file(path: str | Path) -> str:
    digest = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def verify_artifact_manifest(path: str | Path, expected_license: str) -> dict:
    """Fail closed unless a local artifact has reviewed provenance and matching hash."""
    path = Path(path)
    manifest_path = Path(str(path) + ".license.json")
    if not path.is_file() or not manifest_path.is_file():
        raise ValueError(f"missing local artifact or license manifest: {path}")
    manifest = json.loads(manifest_path.read_text())
    screen(manifest)
    required = {"artifact", "source_url", "revision", "sha256", "license"}
    if not required.issubset(manifest) or manifest["license"] != expected_license:
        raise ValueError(f"unapproved license metadata for {path}")
    if manifest["sha256"] != sha256_file(path):
        raise ValueError(f"artifact digest mismatch for {path}")
    if expected_license == "CreativeML Open RAIL++-M" and not manifest.get(
        "use_restrictions_included", False
    ):
        raise ValueError("Open RAIL++-M restrictions must travel with the teacher")
    return manifest


def verify_directory_manifest(directory: str | Path, manifest_path: str | Path, expected_license: str) -> dict:
    directory = Path(directory).resolve()
    manifest = json.loads(Path(manifest_path).read_text())
    screen(manifest)
    files = manifest.get("files")
    if manifest.get("license") != expected_license or not isinstance(files, list) or not files:
        raise ValueError(f"invalid provenance manifest for local model directory: {directory}")
    if expected_license == "CreativeML Open RAIL++-M" and not manifest.get("use_restrictions_included"):
        raise ValueError("Open RAIL++-M restrictions must travel with the teacher")
    listed = set()
    for item in files:
        path = (directory / item["path"]).resolve()
        if directory not in path.parents or not path.is_file():
            raise ValueError("model directory manifest path is invalid")
        if "bytes" in item and path.stat().st_size != item["bytes"]:
            raise ValueError("model file byte count mismatch")
        if sha256_file(path) != item.get("sha256"):
            raise ValueError(f"model directory digest mismatch: {item['path']}")
        listed.add(path.relative_to(directory).as_posix())
    actual = {path.relative_to(directory).as_posix() for path in directory.rglob("*") if path.is_file()}
    if actual != listed:
        raise ValueError("model directory manifest must cover every local file")
    return manifest


class SDXLLightningAdapterTeacher:
    """Four-step SDXL-Lightning teacher conditioned by an Apache T2I-Adapter.

    All checkpoints are local paths and are checked before Diffusers is imported.
    ``control_kind`` is either ``canny`` or ``depth``; the control image is
    supplied by the manifest so no unapproved depth estimator is downloaded.
    """

    def __init__(
        self,
        *,
        base_dir: str | Path,
        base_license_manifest: str | Path,
        unet_checkpoint: str | Path,
        adapter_dir: str | Path,
        adapter_license_manifest: str | Path,
        adapter_kind: str,
        dtype: str = "float16",
        device: str = "cuda",
        defer_placement: bool = False,
        strength: float = 0.40,
        adapter_conditioning_scale: float = 0.80,
    ) -> None:
        if adapter_kind not in {"canny", "depth"}:
            raise ValueError("T2I-Adapter kind must be canny or depth")
        if not 0.0 < strength <= 1.0:
            raise ValueError("teacher SDEdit strength must be in (0, 1]")
        if not 0.0 < adapter_conditioning_scale <= 2.0:
            raise ValueError("adapter_conditioning_scale must be in (0, 2]")
        verify_artifact_manifest(unet_checkpoint, "CreativeML Open RAIL++-M")
        base_manifest = verify_directory_manifest(base_dir, base_license_manifest, "CreativeML Open RAIL++-M")
        adapter_manifest = verify_directory_manifest(adapter_dir, adapter_license_manifest, "Apache-2.0")
        if not Path(base_dir).is_dir() or not Path(adapter_dir).is_dir():
            raise ValueError("SDXL base and T2I-Adapter must be staged locally")
        if dtype not in {"float16", "bfloat16", "float32"}:
            raise ValueError("unsupported teacher precision")
        try:
            import torch
            from accelerate import init_empty_weights
            from diffusers import (
                EulerDiscreteScheduler,
                StableDiffusionXLAdapterPipeline,
                T2IAdapter,
                UNet2DConditionModel,
            )
            from safetensors.torch import load_file
        except ImportError as exc:
            raise RuntimeError("teacher generation requires the optional diffusers stack") from exc

        torch_dtype = getattr(torch, dtype)
        use_fp16_variant = dtype in {"float16", "bfloat16"}
        adapter_variant = (
            "fp16"
            if use_fp16_variant and (Path(adapter_dir) / "diffusion_pytorch_model.fp16.safetensors").is_file()
            else None
        )
        base_variant = (
            "fp16"
            if use_fp16_variant and (Path(base_dir) / "vae" / "diffusion_pytorch_model.fp16.safetensors").is_file()
            else None
        )
        base_unet_config = json.loads((Path(base_dir) / "unet" / "config.json").read_text())
        adapter = T2IAdapter.from_pretrained(
            str(adapter_dir), torch_dtype=torch_dtype, variant=adapter_variant, local_files_only=True
        )
        # Bind the verified tensors directly instead of allocating a second FP32 UNet.
        with init_empty_weights(include_buffers=False):
            unet = UNet2DConditionModel.from_config(base_unet_config)
        unet.load_state_dict(load_file(str(unet_checkpoint), device="cpu"), strict=True, assign=True)
        unet = unet.to(dtype=torch_dtype)
        self.pipeline = StableDiffusionXLAdapterPipeline.from_pretrained(
            str(base_dir),
            unet=unet,
            adapter=adapter,
            torch_dtype=torch_dtype,
            variant=base_variant,
            local_files_only=True,
        )
        from diffusers.models.attention_processor import AttnProcessor2_0

        self.pipeline.unet.set_attn_processor(AttnProcessor2_0())
        self.pipeline.vae.to(dtype=torch.float32)
        self.pipeline.vae.enable_tiling()
        if not defer_placement:
            if device.startswith("cuda") and torch.cuda.get_device_capability()[0] < 8:
                self.pipeline.enable_model_cpu_offload()
            else:
                self.pipeline.to(device)
        self.pipeline.scheduler = EulerDiscreteScheduler.from_config(
            self.pipeline.scheduler.config, timestep_spacing="trailing"
        )
        self.adapter_kind = adapter_kind
        self.strength = float(strength)
        self.adapter_conditioning_scale = float(adapter_conditioning_scale)
        self.provenance = {
            "base": {key: base_manifest.get(key) for key in ("artifact", "source_url", "revision", "license", "files")},
            "lightning_unet": {key: json.loads(Path(str(unet_checkpoint) + ".license.json").read_text()).get(key)
                               for key in ("artifact", "source_url", "revision", "license", "sha256")},
            "adapter": {key: adapter_manifest.get(key) for key in ("artifact", "source_url", "revision", "license", "files")},
            "adapter_kind": adapter_kind,
            "strength": self.strength,
            "adapter_conditioning_scale": self.adapter_conditioning_scale,
        }

    def generate(
        self,
        source: Image.Image,
        control: Image.Image,
        *,
        prompt: str,
        seed: int,
    ) -> Image.Image:
        import numpy as np
        import torch

        if control.size != source.size:
            raise ValueError(
                f"control size {control.size} does not match source size {source.size}"
            )
        device = self.pipeline._execution_device
        generator = torch.Generator(device=device).manual_seed(seed)
        if 0.0 < self.strength < 1.0:
            with torch.inference_mode():
                prompt_embeds, _, pooled_prompt_embeds, _ = self.pipeline.encode_prompt(
                    prompt=prompt,
                    device=device,
                    num_images_per_prompt=1,
                    do_classifier_free_guidance=False,
                )
                unet_dtype = self.pipeline.unet.dtype
                vae_dtype = self.pipeline.vae.dtype
                prompt_embeds = prompt_embeds.to(device=device, dtype=unet_dtype)
                pooled_prompt_embeds = pooled_prompt_embeds.to(device=device, dtype=unet_dtype)
                h, w = source.height, source.width
                add_time_ids = torch.tensor([[h, w, 0, 0, h, w]], device=device, dtype=unet_dtype)
                src_arr = np.asarray(source.convert("RGB"), dtype=np.float32) / 127.5 - 1.0
                src_tensor = torch.from_numpy(src_arr).permute(2, 0, 1).unsqueeze(0).to(device=device, dtype=vae_dtype)
                init_latents = self.pipeline.vae.encode(src_tensor).latent_dist.mean * self.pipeline.vae.config.scaling_factor
                init_latents = init_latents.to(device=device, dtype=unet_dtype)
                ctrl_arr = np.asarray(control.convert("RGB"), dtype=np.float32) / 255.0
                ctrl_tensor = torch.from_numpy(ctrl_arr).permute(2, 0, 1).unsqueeze(0).to(
                    device=device, dtype=self.pipeline.adapter.dtype
                )
                adapter_state = [
                    state.to(dtype=unet_dtype) * self.adapter_conditioning_scale
                    for state in self.pipeline.adapter(ctrl_tensor)
                ]
                scheduler = self.pipeline.scheduler
                scheduler.set_timesteps(4, device=device)
                scheduler._step_index = None
                timesteps = scheduler.timesteps
                start_idx = max(
                    0,
                    min(len(timesteps) - 1, len(timesteps) - max(1, round(len(timesteps) * self.strength))),
                )
                noise = torch.randn(init_latents.shape, generator=generator, device=device, dtype=unet_dtype)
                latents = scheduler.add_noise(init_latents, noise, timesteps[start_idx : start_idx + 1])
                for t in timesteps[start_idx:]:
                    latent_input = scheduler.scale_model_input(latents, t)
                    noise_pred = self.pipeline.unet(
                        latent_input,
                        t,
                        encoder_hidden_states=prompt_embeds,
                        down_intrablock_additional_residuals=[state.clone() for state in adapter_state],
                        added_cond_kwargs={"text_embeds": pooled_prompt_embeds, "time_ids": add_time_ids},
                    ).sample
                    latents = scheduler.step(noise_pred, t, latents, return_dict=False)[0]
                decoded = self.pipeline.vae.decode(
                    (latents / self.pipeline.vae.config.scaling_factor).to(dtype=vae_dtype), return_dict=False
                )[0]
                if not bool(torch.isfinite(decoded).all()):
                    raise ValueError("teacher decoded non-finite image")
                pixels = (decoded[0].float().clamp(-1.0, 1.0) * 0.5 + 0.5).permute(1, 2, 0).cpu().numpy()
                image = Image.fromarray(np.rint(pixels * 255.0).astype(np.uint8))
        else:
            image = self.pipeline(
                prompt=prompt,
                image=control.convert("RGB"),
                num_inference_steps=4,
                guidance_scale=0.0,
                adapter_conditioning_scale=self.adapter_conditioning_scale,
                generator=generator,
                output_type="latent",
                height=source.height,
                width=source.width,
            ).images
            image = decode_latents(self.pipeline, image)
        if image.size != source.size:
            raise ValueError(
                f"teacher output size {image.size} does not match expected {source.size}"
            )
        return image.convert("RGBA")


def decode_latents(pipe, latents):
    """Keep the official decoder and its inputs in FP32 for both teacher precisions."""
    import torch

    with torch.inference_mode():
        decoded = pipe.vae.decode(latents.float() / pipe.vae.config.scaling_factor).sample
        if not torch.isfinite(decoded).all():
            raise ValueError("non-finite teacher output")
        return pipe.image_processor.postprocess(decoded, output_type="pil")[0]


def load_teacher(config: dict, root: str | Path | None = None, *, defer_placement=False) -> SDXLLightningAdapterTeacher:
    """Create the supported local teacher from a JSON config object."""
    if config.get("kind") != "sdxl-lightning-4step-t2i-adapter":
        raise ValueError("unsupported teacher kind")
    root = Path.cwd() if root is None else Path(root)

    def local_path(name: str) -> Path:
        path = Path(config[name])
        return path if path.is_absolute() else root / path

    return SDXLLightningAdapterTeacher(
        base_dir=local_path("base_dir"),
        base_license_manifest=local_path("base_license_manifest"),
        unet_checkpoint=local_path("unet_checkpoint"),
        adapter_dir=local_path("adapter_dir"),
        adapter_license_manifest=local_path("adapter_license_manifest"),
        adapter_kind=config["adapter_kind"],
        dtype=config.get("dtype", "float16"),
        defer_placement=defer_placement,
        device=config.get("device", "cuda"),
        strength=float(config.get("strength", 0.40)),
        adapter_conditioning_scale=float(config.get("adapter_conditioning_scale", 0.80)),
    )
