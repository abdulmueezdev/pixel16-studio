"""Build a bounded, license-verified M6 smoke dataset and pinned HF manifests."""

from __future__ import annotations

import argparse
import csv
import hashlib
import html
import http.cookiejar
import io
import json
import re
import tarfile
import urllib.request
import zipfile
from pathlib import Path

import numpy as np
from PIL import Image, ImageOps

from ml.gen_pairs import (
    PROHIBITED_SOURCES,
    _render_v1,
    _split_for,
    pixel_hash,
    validate_manifest_coverage,
    validate_source_geometry,
    validate_source_row,
)
from ml.lpips_factory import write_cleanroom_lpips_bundle
from ml.remote_weights import HF_PREFIX, validate_remote_manifest

OI_CSV_URL = "https://storage.googleapis.com/openimages/2018_04/validation/validation-images-with-rotation.csv"
OI_S3_URL = "https://s3.amazonaws.com/open-images-dataset/validation/{image_id}.jpg"
OI_LICENSE_URL = "https://creativecommons.org/licenses/by/2.0/"
KENNEY_PAGE_URL = "https://kenney.nl/assets/animal-pack-redux"
CC0_LICENSE_URL = "https://creativecommons.org/publicdomain/zero/1.0/"
CONTROL_METHOD = "pixel16-numpy-canny-v1"
USER_AGENT = "Mozilla/5.0 (Pixel16Studio/1.0)"

SDXL_BASE_REPO = "stabilityai/stable-diffusion-xl-base-1.0"
SDXL_BASE_REV = "462165984030d82259a11f4367a4eed129e94a7b"
SDXL_BASE_FILES = (
    "LICENSE.md",
    "model_index.json",
    "scheduler/scheduler_config.json",
    "text_encoder/config.json",
    "text_encoder/model.fp16.safetensors",
    "text_encoder_2/config.json",
    "text_encoder_2/model.fp16.safetensors",
    "tokenizer/merges.txt",
    "tokenizer/special_tokens_map.json",
    "tokenizer/tokenizer_config.json",
    "tokenizer/vocab.json",
    "tokenizer_2/merges.txt",
    "tokenizer_2/special_tokens_map.json",
    "tokenizer_2/tokenizer_config.json",
    "tokenizer_2/vocab.json",
    "unet/config.json",
    "vae/config.json",
    "vae/diffusion_pytorch_model.fp16.safetensors",
)
LIGHTNING_REPO = "ByteDance/SDXL-Lightning"
LIGHTNING_REV = "c9a24f48e1c025556787b0c58dd67a091ece2e44"
LIGHTNING_UNET_PATH = "sdxl_lightning_4step_unet.safetensors"
ADAPTER_REPO = "TencentARC/t2i-adapter-canny-sdxl-1.0"
ADAPTER_REV = "2d7244ba45ded9129cfbf8e96a4befb7f6094210"
ADAPTER_FILES = ("README.md", "config.json", "diffusion_pytorch_model.fp16.safetensors")
DINOV2_REPO = "facebook/dinov2-small"
DINOV2_REV = "ed25f3a31f01632728cabb09d1542f84ab7b0056"
DINOV2_FILES = ("README.md", "config.json", "preprocessor_config.json", "model.safetensors")


def _canny_single(gray: np.ndarray, low_ratio: float = 0.08, high_ratio: float = 0.20) -> np.ndarray:
    k = np.array([1.0, 4.0, 6.0, 4.0, 1.0], dtype=np.float32) / 16.0
    pad_x = np.pad(gray, ((0, 0), (2, 2)), mode="edge")
    blur_x = sum(k[i] * pad_x[:, i : i + gray.shape[1]] for i in range(5))
    pad_y = np.pad(blur_x, ((2, 2), (0, 0)), mode="edge")
    smooth = sum(k[i] * pad_y[i : i + gray.shape[0], :] for i in range(5))
    p = np.pad(smooth, 1, mode="edge")
    gx = (p[:-2, 2:] + 2.0 * p[1:-1, 2:] + p[2:, 2:]) - (p[:-2, :-2] + 2.0 * p[1:-1, :-2] + p[2:, :-2])
    gy = (p[2:, :-2] + 2.0 * p[2:, 1:-1] + p[2:, 2:]) - (p[:-2, :-2] + 2.0 * p[:-2, 1:-1] + p[:-2, 2:])
    mag = np.hypot(gx, gy)
    peak = float(mag.max())
    if peak <= 1e-6:
        return np.zeros(gray.shape, dtype=bool)
    angle = np.rad2deg(np.arctan2(gy, gx)) % 180.0
    mp = np.pad(mag, 1, mode="constant")
    c = mp[1:-1, 1:-1]
    dir0 = (angle < 22.5) | (angle >= 157.5)
    dir1 = (angle >= 22.5) & (angle < 67.5)
    dir2 = (angle >= 67.5) & (angle < 112.5)
    dir3 = (angle >= 112.5) & (angle < 157.5)
    n1 = np.where(dir0, mp[1:-1, 2:], np.where(dir1, mp[:-2, 2:], np.where(dir2, mp[:-2, 1:-1], mp[:-2, :-2])))
    n2 = np.where(dir0, mp[1:-1, :-2], np.where(dir1, mp[2:, :-2], np.where(dir2, mp[2:, 1:-1], mp[2:, 2:])))
    nms = np.where((c >= n1) & (c >= n2) & (dir0 | dir1 | dir2 | dir3), c, 0.0)
    high, low = peak * high_ratio, peak * low_ratio
    strong = nms >= high
    weak = (nms >= low) & ~strong
    edges = strong.copy()
    while True:
        ep = np.pad(edges, 1, mode="constant")
        nbr = ep[:-2, :-2] | ep[:-2, 1:-1] | ep[:-2, 2:] | ep[1:-1, :-2] | ep[1:-1, 2:] | ep[2:, :-2] | ep[2:, 1:-1] | ep[2:, 2:]
        promoted = weak & nbr & ~edges
        if not promoted.any():
            break
        edges |= promoted
    return edges


def canny_edges(image: Image.Image) -> Image.Image:
    """Deterministic pure-NumPy Canny edge detector preserving exact source geometry."""
    rgba = image.convert("RGBA")
    arr = np.asarray(rgba, dtype=np.float32) / 255.0
    alpha = arr[..., 3]
    has_transparency = float(alpha.min()) < 0.99
    rgb: np.ndarray = (
        arr[..., :3] * alpha[..., None] + 0.5 * (1.0 - alpha[..., None])
        if has_transparency
        else arr[..., :3]
    )
    gray = 0.2126 * rgb[..., 0] + 0.7152 * rgb[..., 1] + 0.0722 * rgb[..., 2]
    edges = _canny_single(gray)
    if has_transparency:
        edges |= _canny_single(alpha, low_ratio=0.12, high_ratio=0.30)
    out = np.where(edges[..., None], 255, 0).astype(np.uint8)
    return Image.fromarray(np.repeat(out, 3, axis=2), mode="RGB")


def _crop_fit(image: Image.Image, target_w: int, target_h: int) -> Image.Image:
    w, h = image.size
    target_ratio = target_w / target_h
    if w / h > target_ratio:
        crop_w = max(1, round(h * target_ratio))
        left = (w - crop_w) // 2
        cropped = image.crop((left, 0, left + crop_w, h))
    else:
        crop_h = max(1, round(w / target_ratio))
        top = (h - crop_h) // 2
        cropped = image.crop((0, top, w, top + crop_h))
    return cropped.resize((target_w, target_h), Image.Resampling.LANCZOS)


def _fetch_open_images(
    out_images: Path,
    out_controls: Path,
    per_preset: int,
    seen_hashes: set[str],
) -> tuple[list[dict], list[dict]]:
    avatars: list[dict] = []
    scenes: list[dict] = []
    used_ids: set[str] = set()
    req = urllib.request.Request(OI_CSV_URL, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=30) as resp:
        reader = csv.DictReader(io.TextIOWrapper(resp, encoding="utf-8", errors="replace"))
        for row in reader:
            if len(avatars) >= per_preset and len(scenes) >= per_preset:
                break
            if row.get("License") != OI_LICENSE_URL:
                continue
            image_id = (row.get("ImageID") or "").strip()
            original_url = (row.get("OriginalURL") or "").strip()
            author = (row.get("Author") or "").strip()
            if not image_id or not original_url or not author or image_id in used_ids:
                continue
            haystack = f"{original_url} {author}".casefold()
            if any(banned.casefold() in haystack for banned in PROHIBITED_SOURCES):
                continue
            s3_url = OI_S3_URL.format(image_id=image_id)
            try:
                img_req = urllib.request.Request(s3_url, headers={"User-Agent": USER_AGENT})
                with urllib.request.urlopen(img_req, timeout=15) as r_img:
                    raw = r_img.read()
                with Image.open(io.BytesIO(raw)) as opened:
                    im = ImageOps.exif_transpose(opened).convert("RGBA")
            except (OSError, ValueError, urllib.error.URLError) as exc:
                print(f"[smoke] skip {image_id}: {exc}", flush=True)
                continue
            rot_raw = (row.get("Rotation") or "").strip()
            if rot_raw:
                try:
                    angle = float(rot_raw)
                    if angle % 360.0 != 0.0:
                        im = im.rotate(-angle, expand=True)
                except ValueError:
                    pass
            w, h = im.size
            chosen: tuple[str, Image.Image, float] | None = None
            if len(scenes) < per_preset and w >= 640 and (w / max(1, h)) >= 1.25:
                candidate = _crop_fit(im, 1024, 576)
                _, score = _render_v1(candidate, "scene")
                if score >= 0.85:
                    chosen = ("scene", candidate, score)
            elif len(avatars) < per_preset and min(w, h) >= 384:
                candidate = _crop_fit(im, 768, 768)
                _, score = _render_v1(candidate, "avatar")
                if score >= 0.87:
                    chosen = ("avatar", candidate, score)
            if chosen is None:
                continue
            preset, image, _ = chosen
            digest = pixel_hash(image)
            if digest in seen_hashes:
                continue
            seen_hashes.add(digest)
            used_ids.add(image_id)
            target_list = avatars if preset == "avatar" else scenes
            fname = f"{preset}-{len(target_list) + 1:02d}-{image_id}.png"
            image.save(out_images / fname, format="PNG")
            canny_edges(image).save(out_controls / fname, format="PNG")
            target_list.append({
                "image": f"images/{fname}",
                "control_image": f"controls/{fname}",
                "preset": preset,
                "source_kind": "photo",
                "control_kind": "canny",
                "control_method": CONTROL_METHOD,
                "license": "CC-BY-2.0",
                "license_url": OI_LICENSE_URL,
                "source_id": "open-images-v7",
                "image_id": image_id,
                "source_url": original_url,
                "attribution": f"{author} via Open Images V7 (CC-BY-2.0, id={image_id})",
                "_pixel_hash": digest,
            })
    if len(avatars) < per_preset or len(scenes) < per_preset:
        raise RuntimeError(f"Open Images fetch short: avatars={len(avatars)}, scenes={len(scenes)}")
    return avatars, scenes


def _fetch_kenney_icons(
    out_images: Path,
    out_controls: Path,
    per_preset: int,
    seen_hashes: set[str],
) -> list[dict]:
    cj = http.cookiejar.CookieJar()
    opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(cj))
    opener.addheaders = [("User-Agent", USER_AGENT)]
    page_html = html.unescape(opener.open(KENNEY_PAGE_URL, timeout=20).read().decode("utf-8", errors="replace"))
    match = re.search(r"data-download-id='([^']+)'", page_html)
    if not match:
        raise RuntimeError("Could not locate Kenney download ID on asset page")
    dl_req = urllib.request.Request(
        f"https://kenney.nl/download-link/{match.group(1)}",
        headers={"Referer": KENNEY_PAGE_URL, "Accept": "application/json"},
    )
    zip_url = json.loads(opener.open(dl_req, timeout=20).read().decode())["url"]
    zip_bytes = opener.open(zip_url, timeout=60).read()
    icons: list[dict] = []
    with zipfile.ZipFile(io.BytesIO(zip_bytes)) as zf:
        lic_names = [n for n in zf.namelist() if n.lower().endswith("license.txt")]
        if not lic_names:
            raise RuntimeError("Kenney ZIP missing License.txt")
        lic_text = zf.read(lic_names[0]).decode("utf-8", errors="replace").lower()
        if "cc0" not in lic_text or "creativecommons.org/publicdomain/zero/1.0" not in lic_text:
            raise RuntimeError("Kenney License.txt failed CC0-1.0 verification")
        candidates = sorted(
            (n for n in zf.namelist() if n.startswith("PNG/") and n.lower().endswith(".png")
             and not any(skip in n.lower() for skip in ("sheet", "preview", "sample"))),
            key=lambda n: (0 if n.startswith("PNG/Round/") else 1, n),
        )
        for member in candidates:
            if len(icons) >= per_preset:
                break
            with Image.open(io.BytesIO(zf.read(member))) as opened:
                sprite = opened.convert("RGBA")
            alpha_ext = sprite.getchannel("A").getextrema()
            if alpha_ext != (0, 255):
                continue
            scale = 580.0 / max(sprite.width, sprite.height)
            rw, rh = max(1, round(sprite.width * scale)), max(1, round(sprite.height * scale))
            resized = sprite.resize((rw, rh), Image.Resampling.LANCZOS)
            canvas = Image.new("RGBA", (768, 768), (0, 0, 0, 0))
            canvas.paste(resized, ((768 - rw) // 2, (768 - rh) // 2), resized)
            nat, score = _render_v1(canvas, "icon")
            visible = int((np.asarray(nat)[..., 3] == 255).sum())
            if visible < 60 or score < 0.90:
                continue
            digest = pixel_hash(canvas)
            if digest in seen_hashes:
                continue
            seen_hashes.add(digest)
            stem = Path(member).stem
            fname = f"icon-{len(icons) + 1:02d}-{stem}.png"
            canvas.save(out_images / fname, format="PNG")
            canny_edges(canvas).save(out_controls / fname, format="PNG")
            icons.append({
                "image": f"images/{fname}",
                "control_image": f"controls/{fname}",
                "preset": "icon",
                "source_kind": "photo",
                "control_kind": "canny",
                "control_method": CONTROL_METHOD,
                "license": "CC0-1.0",
                "license_url": CC0_LICENSE_URL,
                "source_id": "kenney-animal-pack-redux-cc0",
                "source_url": f"{KENNEY_PAGE_URL}#{member}",
                "attribution": "Kenney Vleugels (Kenney.nl) - Animal Pack Remastered (CC0-1.0)",
                "_pixel_hash": digest,
            })
    if len(icons) < per_preset:
        raise RuntimeError(f"Kenney fetch short: icons={len(icons)}")
    return icons


def _pick_group_for_split(target_split: str, prefix: str, seed: int, used: set[str]) -> str:
    for idx in range(10000):
        candidate = f"{prefix}-{idx}"
        if candidate not in used and _split_for(candidate, seed) == target_split:
            used.add(candidate)
            return candidate
    raise RuntimeError(f"Could not find identity group for split {target_split}")


def _assign_and_interleave(
    by_preset: dict[str, list[dict]],
    *,
    val_per_preset: int,
    seed: int,
) -> list[dict]:
    used_groups: set[str] = set()
    front: dict[str, list[dict]] = {}
    tail: dict[str, list[dict]] = {}
    for preset, rows in by_preset.items():
        val_rows: list[dict] = []
        train_rows: list[dict] = []
        for idx, row in enumerate(rows):
            clean = {k: v for k, v in row.items() if not k.startswith("_")}
            target_split = "validation" if idx < val_per_preset else "train"
            clean["identity_group"] = _pick_group_for_split(target_split, f"smoke-{preset}", seed, used_groups)
            (val_rows if target_split == "validation" else train_rows).append(clean)
        # Front-load 6 validation rows per preset so max_pairs=50 covers all splits.
        front[preset] = val_rows[:6] + train_rows[:6]
        tail[preset] = val_rows[6:] + train_rows[6:]
    ordered: list[dict] = []
    for bucket in (front, tail):
        max_len = max(len(items) for items in bucket.values())
        for i in range(max_len):
            for preset in ("avatar", "icon", "scene"):
                if i < len(bucket[preset]):
                    ordered.append(bucket[preset][i])
    return ordered


def _hf_tree_digests(repo_id: str, revision: str, wanted: tuple[str, ...]) -> list[dict]:
    tree_url = f"{HF_PREFIX}api/models/{repo_id}/tree/{revision}?recursive=true"
    with urllib.request.urlopen(urllib.request.Request(tree_url, headers={"User-Agent": USER_AGENT}), timeout=30) as r:
        tree = {item["path"]: item for item in json.loads(r.read().decode()) if item.get("type") == "file"}
    entries: list[dict] = []
    for rel in wanted:
        item = tree.get(rel)
        if item is None:
            raise RuntimeError(f"Missing {rel} in {repo_id}@{revision}")
        lfs = item.get("lfs")
        if isinstance(lfs, dict) and isinstance(lfs.get("oid"), str):
            digest = lfs["oid"]
        else:
            file_url = f"{HF_PREFIX}{repo_id}/resolve/{revision}/{rel}"
            with urllib.request.urlopen(urllib.request.Request(file_url, headers={"User-Agent": USER_AGENT}), timeout=30) as rf:
                digest = hashlib.sha256(rf.read()).hexdigest()
        entries.append({"path": rel, "sha256": digest})
    return entries


def _build_hf_manifests(output_dir: Path) -> None:
    manifests = output_dir / "manifests"
    models_dir = output_dir / "models"
    manifests.mkdir(parents=True, exist_ok=True)
    models_dir.mkdir(parents=True, exist_ok=True)

    base_manifest = {
        "remote_fetch": True,
        "artifact": "sdxl-base-1.0-fp16-minimal",
        "repo_id": SDXL_BASE_REPO,
        "revision": SDXL_BASE_REV,
        "source_url": f"{HF_PREFIX}{SDXL_BASE_REPO}",
        "license": "CreativeML Open RAIL++-M",
        "use_restrictions_included": True,
        "files": _hf_tree_digests(SDXL_BASE_REPO, SDXL_BASE_REV, SDXL_BASE_FILES),
    }
    validate_remote_manifest(base_manifest, "CreativeML Open RAIL++-M", require_files=True)
    (manifests / "sdxl_base.manifest.json").write_text(json.dumps(base_manifest, indent=2, sort_keys=True) + "\n")

    unet_entry = _hf_tree_digests(LIGHTNING_REPO, LIGHTNING_REV, (LIGHTNING_UNET_PATH,))[0]
    unet_manifest = {
        "remote_fetch": True,
        "artifact": "sdxl_lightning_4step_unet.safetensors",
        "repo_id": LIGHTNING_REPO,
        "revision": LIGHTNING_REV,
        "remote_path": LIGHTNING_UNET_PATH,
        "source_url": f"{HF_PREFIX}{LIGHTNING_REPO}",
        "license": "CreativeML Open RAIL++-M",
        "use_restrictions_included": True,
        "sha256": unet_entry["sha256"],
    }
    validate_remote_manifest(unet_manifest, "CreativeML Open RAIL++-M", require_files=False)
    (models_dir / f"{LIGHTNING_UNET_PATH}.license.json").write_text(
        json.dumps(unet_manifest, indent=2, sort_keys=True) + "\n"
    )

    adapter_manifest = {
        "remote_fetch": True,
        "artifact": "t2i-adapter-canny-sdxl-1.0-fp16",
        "repo_id": ADAPTER_REPO,
        "revision": ADAPTER_REV,
        "source_url": f"{HF_PREFIX}{ADAPTER_REPO}",
        "license": "Apache-2.0",
        "files": _hf_tree_digests(ADAPTER_REPO, ADAPTER_REV, ADAPTER_FILES),
    }
    validate_remote_manifest(adapter_manifest, "Apache-2.0", require_files=True)
    (manifests / "t2i_adapter_canny.manifest.json").write_text(
        json.dumps(adapter_manifest, indent=2, sort_keys=True) + "\n"
    )

    dino_manifest = {
        "remote_fetch": True,
        "artifact": "dinov2-small",
        "model": "DINOv2-S/14",
        "training_data": "LVD-142M",
        "repo_id": DINOV2_REPO,
        "revision": DINOV2_REV,
        "source_url": f"{HF_PREFIX}{DINOV2_REPO}",
        "license": "Apache-2.0",
        "files": _hf_tree_digests(DINOV2_REPO, DINOV2_REV, DINOV2_FILES),
    }
    validate_remote_manifest(
        dino_manifest,
        "Apache-2.0",
        require_files=True,
        expected_model="DINOv2-S/14",
        expected_training_data="LVD-142M",
    )
    (manifests / "dinov2_small.manifest.json").write_text(json.dumps(dino_manifest, indent=2, sort_keys=True) + "\n")

    teacher_cfg = {
        "kind": "sdxl-lightning-4step-t2i-adapter",
        "base_dir": "../models/sdxl-base",
        "base_license_manifest": "sdxl_base.manifest.json",
        "unet_checkpoint": f"../models/{LIGHTNING_UNET_PATH}",
        "adapter_dir": "../models/t2i-adapter-canny-sdxl",
        "adapter_license_manifest": "t2i_adapter_canny.manifest.json",
        "adapter_kind": "canny",
        "dtype": "bfloat16",
        "device": "cuda",
        "strength": 0.25,
    }
    (manifests / "teacher_config.json").write_text(json.dumps(teacher_cfg, indent=2, sort_keys=True) + "\n")


def validate_smoke_bundle(work_dir: str | Path, *, seed: int = 2026) -> dict:
    """Validate prepared smoke sources, provenance, geometry, uniqueness, and splits."""
    root = Path(work_dir).resolve()
    manifest_path = root / "sources.jsonl"
    rows = [json.loads(line) for line in manifest_path.read_text().splitlines() if line.strip()]
    hashes: list[str] = []
    seen: set[str] = set()
    by_preset: dict[str, int] = {"avatar": 0, "icon": 0, "scene": 0}
    for idx, row in enumerate(rows):
        img_p, ctrl_p, preset, source_kind = validate_source_row(row, root, "canny", row_number=idx + 1)
        with Image.open(img_p) as im, Image.open(ctrl_p) as ct:
            validate_source_geometry(im.size, ct.size, preset, source_kind)
            digest = pixel_hash(im)
        if digest in seen:
            raise ValueError(f"duplicate smoke source pixel hash on row {idx + 1}")
        seen.add(digest)
        hashes.append(digest)
        by_preset[preset] += 1
    splits = validate_manifest_coverage(rows, seed=seed, fallback_groups=hashes)
    return {"total": len(rows), "by_preset": by_preset, "splits": splits}


def prepare_smoke_bundle(output_dir: str | Path, *, per_preset: int = 22, seed: int = 2026) -> dict:
    root = Path(output_dir).resolve()
    out_images = root / "images"
    out_controls = root / "controls"
    out_images.mkdir(parents=True, exist_ok=True)
    out_controls.mkdir(parents=True, exist_ok=True)

    seen_hashes: set[str] = set()
    print(f"[smoke] fetching {per_preset} avatar + {per_preset} scene CC-BY-2.0 photos from Open Images V7 ...", flush=True)
    avatars, scenes = _fetch_open_images(out_images, out_controls, per_preset, seen_hashes)
    print(f"[smoke] fetching {per_preset} CC0-1.0 transparent sprites from Kenney.nl ...", flush=True)
    icons = _fetch_kenney_icons(out_images, out_controls, per_preset, seen_hashes)

    ordered = _assign_and_interleave(
        {"avatar": avatars, "icon": icons, "scene": scenes},
        val_per_preset=8,
        seed=seed,
    )
    (root / "sources.jsonl").write_text("".join(json.dumps(row, sort_keys=True) + "\n" for row in ordered))

    print("[smoke] querying pinned Hugging Face commit trees (no large downloads) ...", flush=True)
    _build_hf_manifests(root)
    write_cleanroom_lpips_bundle(root / "lpips/lpips_cleanroom.pt", root / "lpips/lpips_cleanroom.manifest.json")

    config = {
        "source_manifest": "sources.jsonl",
        "teacher_config": "manifests/teacher_config.json",
        "dinov2_bundle": "models/dinov2-small",
        "dinov2_manifest": "manifests/dinov2_small.manifest.json",
        "lpips_bundle": "lpips/lpips_cleanroom.pt",
        "lpips_manifest": "lpips/lpips_cleanroom.manifest.json",
        "min_pairs": 30,
        "max_pairs": 50,
        "max_attempts": 75,
        "max_seconds": 1500,
        "identity_floor": 0.72,
        "epochs": 5,
        "batch_size": 8,
        "seed": seed,
        "dataset": "pairs.tar",
        "checkpoint_dir": "checkpoints",
        "onnx_output": "student_fp16.onnx",
        "report": "report.json",
        "samples_dir": "samples",
        "export_height": 256,
        "export_width": 256,
        "opset": 18,
    }
    config_text = json.dumps(config, indent=2, sort_keys=True) + "\n"
    (root / "smoke_config.json").write_text(config_text)
    summary = validate_smoke_bundle(root, seed=seed)

    tar_path = root / "sources.tar"
    tmp_tar = root / "sources.tar.tmp"
    with tarfile.open(tmp_tar, "w") as archive:
        info = tarfile.TarInfo("config.json")
        payload = config_text.encode("utf-8")
        info.size = len(payload)
        archive.addfile(info, io.BytesIO(payload))
        archive.add(root / "sources.jsonl", arcname="sources.jsonl")
        for row in ordered:
            for key in ("image", "control_image"):
                item = root / row[key]
                archive.add(item, arcname=row[key])
        for subdir in ("manifests", "lpips"):
            for item in sorted((root / subdir).rglob("*")):
                if item.is_file():
                    archive.add(item, arcname=item.relative_to(root).as_posix())
        unet_sidecar = root / "models" / f"{LIGHTNING_UNET_PATH}.license.json"
        archive.add(unet_sidecar, arcname=unet_sidecar.relative_to(root).as_posix())
    tmp_tar.replace(tar_path)
    summary["tar_bytes"] = tar_path.stat().st_size
    return summary


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", default="work/smoke")
    parser.add_argument("--per-preset", type=int, default=22)
    parser.add_argument("--seed", type=int, default=2026)
    args = parser.parse_args()
    print(json.dumps(prepare_smoke_bundle(args.output_dir, per_preset=args.per_preset, seed=args.seed), sort_keys=True))


if __name__ == "__main__":
    main()
