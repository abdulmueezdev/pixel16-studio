"""Offline-only SDXL-Lightning + T2I-Adapter teacher loading."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

from PIL import Image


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
    ) -> None:
        if adapter_kind not in {"canny", "depth"}:
            raise ValueError("T2I-Adapter kind must be canny or depth")
        verify_artifact_manifest(unet_checkpoint, "CreativeML Open RAIL++-M")
        base_manifest = verify_directory_manifest(base_dir, base_license_manifest, "CreativeML Open RAIL++-M")
        adapter_manifest = verify_directory_manifest(adapter_dir, adapter_license_manifest, "Apache-2.0")
        if not Path(base_dir).is_dir() or not Path(adapter_dir).is_dir():
            raise ValueError("SDXL base and T2I-Adapter must be staged locally")
        if dtype not in {"float16", "bfloat16", "float32"}:
            raise ValueError("unsupported teacher precision")
        try:
            import torch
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
        base_unet_config = json.loads((Path(base_dir) / "unet" / "config.json").read_text())
        adapter = T2IAdapter.from_pretrained(
            str(adapter_dir), torch_dtype=torch_dtype, local_files_only=True
        )
        unet = UNet2DConditionModel.from_config(base_unet_config).to(device=device, dtype=torch_dtype)
        unet.load_state_dict(load_file(str(unet_checkpoint), device=device), strict=True)
        self.pipeline = StableDiffusionXLAdapterPipeline.from_pretrained(
            str(base_dir),
            unet=unet,
            adapter=adapter,
            torch_dtype=torch_dtype,
            local_files_only=True,
        ).to(device)
        self.pipeline.scheduler = EulerDiscreteScheduler.from_config(
            self.pipeline.scheduler.config, timestep_spacing="trailing"
        )
        self.adapter_kind = adapter_kind
        self.provenance = {
            "base": {key: base_manifest.get(key) for key in ("artifact", "source_url", "revision", "license", "files")},
            "lightning_unet": {key: json.loads(Path(str(unet_checkpoint) + ".license.json").read_text()).get(key)
                               for key in ("artifact", "source_url", "revision", "license", "sha256")},
            "adapter": {key: adapter_manifest.get(key) for key in ("artifact", "source_url", "revision", "license", "files")},
            "adapter_kind": adapter_kind,
        }

    def generate(
        self,
        source: Image.Image,
        control: Image.Image,
        *,
        prompt: str,
        seed: int,
    ) -> Image.Image:
        import torch

        if control.size != source.size:
            raise ValueError(
                f"control size {control.size} does not match source size {source.size}"
            )
        generator = torch.Generator(device=self.pipeline._execution_device).manual_seed(seed)
        image = self.pipeline(
            prompt=prompt,
            image=control.convert("RGB"),
            num_inference_steps=4,
            guidance_scale=0.0,
            adapter_conditioning_scale=0.7,
            generator=generator,
            height=source.height,
            width=source.width,
        ).images[0]
        if image.size != source.size:
            raise ValueError(
                f"teacher output size {image.size} does not match expected {source.size}"
            )
        return image.convert("RGBA")


def load_teacher(config: dict, root: str | Path | None = None) -> SDXLLightningAdapterTeacher:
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
        device=config.get("device", "cuda"),
    )
