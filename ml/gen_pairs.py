"""Create a deduplicated, provenance-carrying tar of v1-cleaned teacher pairs."""

from __future__ import annotations

import argparse
import base64
import hashlib
import io
import json
import tarfile
import tempfile
from collections import defaultdict
from pathlib import Path

import numpy as np
import torch
from PIL import Image

from engine import framing
from engine.export import GRIDS
from engine.spatial import SSIM_FLOORS, collapse, ssim
from ml.teachers import load_teacher

ALLOWED_CODE_LICENSES = {"MIT", "Apache-2.0", "BSD-2-Clause", "BSD-3-Clause", "CC0-1.0"}
OPEN_IMAGES_LICENSE = "CC-BY-2.0"
PROHIBITED_SOURCES = {"FFHQ", "CelebA", "ImageNet", "RMBG-1.4", "RMBG-2.0", "RMBG-3.0",
                      "AnimeGANv2", "AnimeGANv3", "WuZongWei6/Pixelization", "nerijs/pixel-art-xl"}
DEFAULT_PROMPT = "faithful clean pixel art of the same subject, readable clusters, limited colors"


def pixel_hash(image: Image.Image) -> str:
    image = image.convert("RGBA")
    digest = hashlib.sha256()
    digest.update(image.width.to_bytes(4, "big"))
    digest.update(image.height.to_bytes(4, "big"))
    digest.update(image.tobytes())
    return digest.hexdigest()


def _verify_source(record: dict) -> None:
    source_id = str(record.get("source_id", ""))
    if any(banned.casefold() in source_id.casefold() for banned in PROHIBITED_SOURCES) or record.get("registration_photo") is True:
        raise ValueError(f"prohibited source in M6 manifest: {source_id}")
    license_id = record.get("license")
    if license_id in ALLOWED_CODE_LICENSES:
        return
    if license_id == OPEN_IMAGES_LICENSE and source_id == "open-images-v7":
        if not all(record.get(field) for field in ("source_url", "license_url", "image_id", "attribution")):
            raise ValueError("Open Images CC-BY-2.0 requires per-image source, license, ID, and attribution")
        if record.get("annotation_license") not in {None, ""}:
            raise ValueError("Open Images annotations are excluded from the image-pair input")
        return
    raise ValueError(f"source license is outside the M6 firewall: {license_id!r}")


def _load_rgba(path: Path) -> Image.Image:
    with Image.open(path) as image:
        return image.convert("RGBA")


def _resolve_asset(root: Path, relative: str) -> Path:
    path = (root / relative).resolve()
    if root not in path.parents or not path.is_file():
        raise ValueError("manifest image paths must be files within the manifest directory")
    return path


def _render_v1(frame: Image.Image, preset: str) -> tuple[Image.Image, float]:
    grid, colors = {
        "avatar": ("32x32", 16),
        "icon": ("16x16", 12),
        "scene": ("256x144", 32),
    }[preset]
    rgba = np.asarray(frame.convert("RGBA"), dtype=np.uint8)
    result, score = framing.render(
        rgba,
        remove_bg=False,
        face_crop=False,
        preset=preset,
        grid_size=grid,
        palette_id="DuoKhata-32",
        max_colors=colors,
        dither_strength=0.0,
        outline_mode="sel-out" if preset == "icon" else "none",
        scale_factor=2,
    )
    raw = base64.b64decode(result["native_1x_png"])
    return Image.open(io.BytesIO(raw)).convert("RGBA"), score


def _native_input(frame: Image.Image, preset: str, alpha: np.ndarray) -> Image.Image:
    grid, _ = {"avatar": ("32x32", 16), "icon": ("16x16", 12), "scene": ("256x144", 32)}[preset]
    rgba = np.asarray(frame.convert("RGBA"), dtype=np.uint8)
    prepared, mask = framing.prepare(rgba, preset, grid, False, False)
    height, width = map(int, grid.split("x")[::-1])
    _, reduced, visible = collapse(prepared, height, width, mask)
    rgb = np.rint(np.clip(reduced, 0, 1) * 255).astype(np.uint8)
    rgb[~visible] = 0
    if alpha.shape != visible.shape:
        raise ValueError("v1 source alpha does not match native grid")
    return Image.fromarray(np.dstack((rgb, alpha)))


def _native_identity_ssim(left: Image.Image, right: Image.Image) -> float:
    a, b = np.asarray(left.convert("RGBA")), np.asarray(right.convert("RGBA"))
    visible = (a[..., 3] == 255) & (b[..., 3] == 255)
    if a.shape != b.shape or visible.sum() < 49:
        return -1.0
    return ssim(a[..., :3] / 255, b[..., :3] / 255, visible)


class DINOv2IdentityFloor:
    """Identity cosine gate over a local Transformers DINOv2-S/14 bundle."""

    def __init__(self, bundle: str | Path, manifest: str | Path, device: str = "cpu") -> None:
        bundle = Path(bundle)
        verify_dinov2_bundle(bundle, manifest)
        try:
            from transformers import Dinov2Model
        except ImportError as exc:
            raise RuntimeError("DINOv2 filtering requires the optional transformers package") from exc
        self.model = Dinov2Model.from_pretrained(
            str(bundle), local_files_only=True, use_safetensors=True
        ).to(device).eval()
        self.device = device
        self.model.to(device)

    @torch.inference_mode()
    def embedding(self, image: Image.Image) -> torch.Tensor:
        rgb = image.convert("RGB").resize((224, 224), Image.Resampling.BICUBIC)
        value = torch.from_numpy(np.asarray(rgb, dtype=np.float32).copy() / 255).permute(2, 0, 1)
        value = value.unsqueeze(0).to(self.device)
        value = (value - value.new_tensor([0.485, 0.456, 0.406])[None, :, None, None]) / value.new_tensor(
            [0.229, 0.224, 0.225]
        )[None, :, None, None]
        feature = self.model(pixel_values=value).last_hidden_state[:, 0]
        return torch.nn.functional.normalize(feature.float(), dim=-1)

    def similarity(self, left: Image.Image, right: Image.Image) -> float:
        return float((self.embedding(left) * self.embedding(right)).sum(dim=-1).item())


def verify_dinov2_bundle(bundle: str | Path, manifest_path: str | Path) -> dict:
    manifest = json.loads(Path(manifest_path).read_text())
    bundle = Path(bundle).resolve()
    files = manifest.get("files")
    if (manifest.get("model") != "DINOv2-S/14" or manifest.get("license") != "Apache-2.0"
            or manifest.get("training_data") != "LVD-142M"):
        raise ValueError("DINOv2 bundle must be Apache-2.0 and LVD-142M based")
    if not bundle.is_dir() or not isinstance(files, list) or not files:
        raise ValueError("DINOv2 manifest must enumerate the local model files")
    for item in files:
        file_path = (bundle / item["path"]).resolve()
        if bundle not in file_path.parents or not file_path.is_file():
            raise ValueError("DINOv2 file manifest path is invalid")
        if hashlib.sha256(file_path.read_bytes()).hexdigest() != item.get("sha256"):
            raise ValueError(f"DINOv2 digest mismatch: {item['path']}")
    listed = {str(item["path"]) for item in files}
    actual = {path.relative_to(bundle).as_posix() for path in bundle.rglob("*") if path.is_file()}
    if actual != listed:
        raise ValueError("DINOv2 manifest must cover every local model file")
    return manifest


def _split_for(identity_group: str, seed: int) -> str:
    digest = hashlib.sha256(f"{seed}:{identity_group}".encode()).digest()
    value = int.from_bytes(digest[:8], "big") / 2**64
    return "train" if value < 0.8 else "validation" if value < 0.9 else "test"


def generate_pairs(
    manifest_path: str | Path,
    output_tar: str | Path,
    *,
    teacher,
    identity_scorer,
    identity_floor: float = 0.72,
    ssim_floors: dict[str, float] | None = None,
    seed: int = 2026,
    min_pairs: int = 5000,
) -> dict:
    """Generate pairs from a JSONL manifest and atomically pack one uncompressed tar."""
    floors = SSIM_FLOORS if ssim_floors is None else ssim_floors
    manifest_path = Path(manifest_path)
    root = manifest_path.resolve().parent
    output_tar = Path(output_tar)
    output_tar.parent.mkdir(parents=True, exist_ok=True)
    rows = [json.loads(line) for line in manifest_path.read_text().splitlines() if line.strip()]
    if not rows:
        raise ValueError("input manifest has no sources")
    seen: set[tuple[str, str, str]] = set()
    split_groups: dict[str, str] = {}
    source_groups: dict[str, str] = {}
    accepted = 0
    rejected: dict[str, int] = defaultdict(int)
    with tempfile.TemporaryDirectory(prefix="pixel16-pairs-") as temporary:
        work = Path(temporary)
        records_path = work / "pairs.jsonl"
        with records_path.open("w", encoding="utf-8") as metadata:
            for row_number, row in enumerate(rows):
                _verify_source(row)
                preset = row.get("preset")
                if preset not in GRIDS:
                    raise ValueError(f"invalid preset on row {row_number + 1}")
                source = _load_rgba(_resolve_asset(root, row["image"]))
                control_path = row.get("control_image")
                if not control_path:
                    raise ValueError("each source requires a Canny or depth control_image")
                control_kind = row.get("control_kind")
                if control_kind not in {"canny", "depth"} or control_kind != teacher.adapter_kind:
                    raise ValueError("source control_kind must match the licensed T2I-Adapter")
                if control_kind == "depth" and not row.get("control_method"):
                    raise ValueError("depth controls require recorded derivation provenance")
                control = Image.open(_resolve_asset(root, control_path)).convert("RGB")
                teacher_result = teacher.generate(
                    source,
                    control,
                    prompt=row.get("prompt", DEFAULT_PROMPT),
                    seed=seed + row_number,
                ).convert("RGBA")
                if teacher_result.size != source.size:
                    teacher_result = teacher_result.resize(source.size, Image.Resampling.LANCZOS)
                if preset == "icon":
                    teacher_result.putalpha(source.getchannel("A"))
                if identity_scorer.similarity(source, teacher_result) < identity_floor:
                    rejected["dinov2_identity"] += 1
                    continue
                source_native, _ = _render_v1(source, preset)
                clean_native, structural = _render_v1(teacher_result, preset)
                input_native = _native_input(source, preset, np.asarray(source_native)[..., 3])
                if structural < floors[preset] or _native_identity_ssim(source_native, clean_native) < floors[preset]:
                    rejected["ssim_floor"] += 1
                    continue
                hashes = (pixel_hash(source), pixel_hash(teacher_result), pixel_hash(clean_native))
                if hashes in seen:
                    rejected["exact_pixel_duplicate"] += 1
                    continue
                seen.add(hashes)
                identity_group = str(row.get("identity_group") or hashes[0])
                identity_group = source_groups.setdefault(hashes[0], identity_group)
                split = split_groups.setdefault(identity_group, _split_for(identity_group, seed))
                pair_id = hashlib.sha256("|".join(hashes).encode()).hexdigest()[:24]
                files = {}
                for label, image in (("source", source), ("teacher", teacher_result),
                                     ("input", input_native), ("clean", clean_native)):
                    relative = f"pairs/{pair_id}-{label}.png"
                    image_path = work / relative
                    image_path.parent.mkdir(parents=True, exist_ok=True)
                    image.save(image_path, format="PNG")
                    files[label] = relative
                record = {
                    "id": pair_id,
                    "preset": preset,
                    "split": split,
                    "identity_group": identity_group,
                    "source_id": row.get("source_id"),
                    "source_url": row.get("source_url"),
                    "license_url": row.get("license_url"),
                    "attribution": row.get("attribution"),
                    "license": row["license"],
                    "teacher": getattr(teacher, "provenance", {"model": "injected-test-teacher"}),
                    "seed": seed + row_number,
                    "pixel_sha256": dict(zip(("source", "teacher", "clean"), hashes)),
                    "v1_ssim": structural,
                    "files": files,
                }
                metadata.write(json.dumps(record, sort_keys=True) + "\n")
                accepted += 1
        if accepted < min_pairs:
            raise ValueError(f"accepted {accepted} pairs; minimum is {min_pairs}")
        grouped: dict[str, set[str]] = defaultdict(set)
        for group, split in split_groups.items():
            grouped[split].add(group)
        sets = list(grouped.values())
        for index, left in enumerate(sets):
            if any(left & right for right in sets[index + 1 :]):
                raise AssertionError("identity-group split leakage")
        temporary_tar = output_tar.with_suffix(output_tar.suffix + ".tmp")
        with tarfile.open(temporary_tar, "w") as archive:
            archive.add(records_path, arcname="pairs.jsonl")
            for path in sorted((work / "pairs").glob("*.png")):
                archive.add(path, arcname=path.relative_to(work).as_posix())
        temporary_tar.replace(output_tar)
    return {"accepted": accepted, "rejected": dict(rejected), "output": str(output_tar)}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", required=True, help="licensed input JSONL")
    parser.add_argument("--teacher-config", required=True, help="local model config JSON")
    parser.add_argument("--dinov2-bundle", required=True, help="local TorchScript bundle")
    parser.add_argument("--dinov2-manifest", required=True, help="DINOv2 license/digest JSON")
    parser.add_argument("--output", required=True, help="one output .tar")
    parser.add_argument("--identity-floor", type=float, default=0.72)
    parser.add_argument("--min-pairs", type=int, default=5000)
    args = parser.parse_args()
    config = json.loads(Path(args.teacher_config).read_text())
    teacher = load_teacher(config)
    scorer = DINOv2IdentityFloor(args.dinov2_bundle, args.dinov2_manifest, device=config.get("device", "cuda"))
    print(json.dumps(generate_pairs(args.manifest, args.output, teacher=teacher, identity_scorer=scorer,
                                    identity_floor=args.identity_floor, min_pairs=args.min_pairs), sort_keys=True))


if __name__ == "__main__":
    main()
