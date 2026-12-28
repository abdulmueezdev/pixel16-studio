from __future__ import annotations

import hashlib
import json
from pathlib import Path

import numpy as np
import pytest
import torch
from PIL import Image, ImageDraw

from ml.gen_pairs import _split_for, generate_pairs
from ml.lpips_factory import (
    FACTORY_SPEC,
    build_multiscale_perceptual_features,
    write_cleanroom_lpips_bundle,
)
from ml.preflight import preflight
from ml.prepare_smoke_sources import _nms_faces, canny_edges, validate_smoke_bundle
from ml.remote_weights import validate_remote_manifest
from ml.themes.bank import CURATION_CHECKS
from ml.train_student import load_lpips, verify_lpips_bundle


def _group_for_split(target_split: str, prefix: str, seed: int = 2026) -> str:
    for i in range(500):
        candidate = f"{prefix}-{i}"
        if _split_for(candidate, seed) == target_split:
            return candidate
    raise AssertionError(f"Could not find group for {target_split}")


def _write_remote_dir_manifest(path: Path, repo_id: str, license_id: str, **extra) -> None:
    data = {
        "remote_fetch": True,
        "artifact": repo_id.split("/")[-1],
        "repo_id": repo_id,
        "revision": "a" * 40,
        "source_url": f"https://huggingface.co/{repo_id}",
        "license": license_id,
        "files": [{"path": "weights.safetensors", "sha256": "b" * 64}],
        **extra,
    }
    path.write_text(json.dumps(data))


def test_canny_edges_deterministic_opaque_and_transparent():
    opaque = Image.new("RGBA", (64, 64), (240, 220, 180, 255))
    ImageDraw.Draw(opaque).rectangle((16, 16, 48, 48), fill=(28, 36, 71, 255))
    e1 = canny_edges(opaque)
    e2 = canny_edges(opaque)
    assert e1.mode == "RGB" and e1.size == opaque.size
    assert np.array_equal(np.asarray(e1), np.asarray(e2))
    assert np.asarray(e1).max() == 255 and np.asarray(e1).min() == 0

    trans = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
    ImageDraw.Draw(trans).ellipse((14, 14, 50, 50), fill=(200, 90, 40, 255))
    et = canny_edges(trans)
    assert et.mode == "RGB" and et.size == trans.size
    assert np.asarray(et).max() == 255


def test_cleanroom_lpips_bundle_loads_and_backprops_all_preset_sizes(tmp_path):
    torch.set_num_threads(1)
    bundle = tmp_path / "lpips.pt"
    manifest_path = tmp_path / "lpips.json"
    manifest = write_cleanroom_lpips_bundle(bundle, manifest_path)
    assert manifest["factory"] == FACTORY_SPEC
    verify_lpips_bundle(bundle, manifest_path)
    net = build_multiscale_perceptual_features()
    assert len(net(torch.rand(1, 3, 16, 16))) == 3
    lpips = load_lpips(bundle, manifest_path, torch.device("cpu"))
    for h, w in ((16, 16), (32, 32), (144, 256)):
        pred = torch.rand(1, 3, h, w, requires_grad=True)
        target = torch.rand(1, 3, h, w)
        loss = lpips(pred, target)
        assert torch.isfinite(loss) and float(loss.item()) >= 0.0
        loss.backward()
        assert pred.grad is not None and torch.isfinite(pred.grad).all()
        assert float(pred.grad.abs().sum().item()) > 0.0


def test_validate_remote_manifest_enforces_pinning_and_license():
    valid = {
        "remote_fetch": True,
        "repo_id": "owner/model",
        "revision": "0" * 40,
        "source_url": "https://huggingface.co/owner/model",
        "license": "CreativeML Open RAIL++-M",
        "use_restrictions_included": True,
        "files": [{"path": "sub/model.safetensors", "sha256": "f" * 64}],
    }
    assert validate_remote_manifest(valid, "CreativeML Open RAIL++-M")["repo_id"] == "owner/model"

    bad_cases = [
        ({**valid, "source_url": "http://huggingface.co/owner/model"}, "huggingface.co"),
        ({**valid, "revision": "main"}, "40-char"),
        ({**valid, "use_restrictions_included": False}, "Open RAIL"),
        ({**valid, "files": [{"path": "../escape.bin", "sha256": "f" * 64}]}, "unsafe relative path"),
        ({**valid, "files": [{"path": "ok.bin", "sha256": "bad"}]}, "invalid sha256"),
    ]
    for payload, msg in bad_cases:
        with pytest.raises(ValueError, match=msg):
            validate_remote_manifest(payload, "CreativeML Open RAIL++-M")


def test_preflight_accepts_remote_manifests_and_blocks_oversized_pixel_art(tmp_path):
    manifests = tmp_path / "manifests"
    models = tmp_path / "models"
    manifests.mkdir()
    models.mkdir()
    _write_remote_dir_manifest(
        manifests / "base.json", "stabilityai/base", "CreativeML Open RAIL++-M", use_restrictions_included=True
    )
    _write_remote_dir_manifest(manifests / "adapter.json", "TencentARC/adapter", "Apache-2.0")
    _write_remote_dir_manifest(
        manifests / "dino.json", "facebook/dinov2-small", "Apache-2.0", model="DINOv2-S/14", training_data="LVD-142M"
    )
    (models / "unet.safetensors.license.json").write_text(json.dumps({
        "remote_fetch": True,
        "artifact": "unet.safetensors",
        "repo_id": "ByteDance/SDXL-Lightning",
        "revision": "c" * 40,
        "remote_path": "unet.safetensors",
        "source_url": "https://huggingface.co/ByteDance/SDXL-Lightning",
        "license": "CreativeML Open RAIL++-M",
        "use_restrictions_included": True,
        "sha256": "d" * 64,
    }))
    (manifests / "teacher.json").write_text(json.dumps({
        "kind": "sdxl-lightning-4step-t2i-adapter",
        "base_dir": "../models/base",
        "base_license_manifest": "base.json",
        "unet_checkpoint": "../models/unet.safetensors",
        "adapter_dir": "../models/adapter",
        "adapter_license_manifest": "adapter.json",
        "adapter_kind": "canny",
    }))
    write_cleanroom_lpips_bundle(tmp_path / "lpips.pt", tmp_path / "lpips.json")
    exemplar_path = tmp_path / "exemplar.png"
    Image.new("RGBA", (32, 32), (140, 110, 80, 255)).save(exemplar_path)
    exemplar = {
        "id": "smoke-exemplar",
        "file": exemplar_path.name,
        "theme_id": "medieval",
        "source_id": "cc0-smoke-base",
        "source_url": "https://example.org/cc0-smoke.png",
        "license_url": "https://creativecommons.org/publicdomain/zero/1.0/",
        "attribution": "CC0 smoke fixture",
        "license": "CC0-1.0",
        "sha256": hashlib.sha256(exemplar_path.read_bytes()).hexdigest(),
        "model": "SDXL-Lightning",
        "model_source_url": "https://example.org/sdxl-lightning",
        "model_revision": "c" * 40,
        "model_license": "CreativeML Open RAIL++-M",
        "use_restrictions_included": True,
        "curation": {check: True for check in CURATION_CHECKS},
    }
    (tmp_path / "theme-bank.json").write_text(json.dumps({"version": 1, "sprites": [exemplar]}))

    (tmp_path / "images").mkdir()
    (tmp_path / "controls").mkdir()
    rows = []
    for preset in ("avatar", "icon", "scene"):
        for split_idx, split_name in enumerate(("train", "validation")):
            img = Image.new("RGBA", (64, 64), (30 + split_idx * 90, 80 + len(preset) * 15, 140, 255))
            rel_img = f"images/{preset}-{split_name}.png"
            rel_ctrl = f"controls/{preset}-{split_name}.png"
            img.save(tmp_path / rel_img)
            canny_edges(img).save(tmp_path / rel_ctrl)
            rows.append({
                "image": rel_img,
                "control_image": rel_ctrl,
                "preset": preset,
                "source_kind": "photo",
                "control_kind": "canny",
                "control_method": "pixel16-numpy-canny-v1",
                "license": "CC0-1.0",
                "license_url": "https://creativecommons.org/publicdomain/zero/1.0/",
                "source_id": "test-cc0",
                "source_url": f"https://example.org/{preset}/{split_name}.png",
                "attribution": "Test CC0",
                "identity_group": _group_for_split(split_name, f"rem-{preset}"),
            })
    (tmp_path / "sources.jsonl").write_text("\n".join(json.dumps(r) for r in rows))
    cfg = tmp_path / "smoke_config.json"
    cfg.write_text(json.dumps({
        "source_manifest": "sources.jsonl",
        "teacher_config": "manifests/teacher.json",
        "dinov2_bundle": "models/dino",
        "dinov2_manifest": "manifests/dino.json",
        "lpips_bundle": "lpips.pt",
        "lpips_manifest": "lpips.json",
        "min_pairs": 4,
        "max_pairs": 6,
        "max_attempts": 6,
        "max_seconds": 60,
        "seed": 2026,
        "theme_exemplar_manifest": "theme-bank.json",
    }))
    summary = validate_smoke_bundle(tmp_path)
    assert summary["total"] == 6
    res = preflight(cfg)
    assert res["status"] == "PREFLIGHT_PASS"
    assert res["gpu_allocated"] is False
    assert res["theme_exemplars"] == 1
    assert sorted(res["remote_fetch_artifacts"]) == ["dinov2_small", "sdxl_base", "sdxl_lightning_unet", "t2i_adapter"]

    original = cfg.read_text()
    cfg.write_text(json.dumps({**json.loads(original), "theme_id": "medieval", "theme_exemplar_manifest": None}))
    with pytest.raises(ValueError, match="exemplar provenance"):
        preflight(cfg)
    cfg.write_text(original)
    rows[0]["source_kind"] = "pixel_art"
    (tmp_path / "sources.jsonl").write_text("\n".join(json.dumps(r) for r in rows))
    with pytest.raises(ValueError, match="1.5x downscale ceiling"):
        preflight(cfg)


def test_nms_faces_merges_overlapping_detections():
    raw = [
        [10.0, 10.0, 100.0, 100.0, *([0.0] * 10), 0.92],
        [14.0, 12.0, 98.0, 98.0, *([0.0] * 10), 0.96],
        [240.0, 40.0, 80.0, 90.0, *([0.0] * 10), 0.91],
    ]
    kept = _nms_faces(raw, iou_thresh=0.35)
    assert len(kept) == 2
    assert kept[0][14] == pytest.approx(0.96)
    assert kept[1][0] == pytest.approx(240.0)


def test_generate_pairs_rejects_degenerate_output_and_honors_custom_floors(tmp_path):
    class FlatTeacher:
        adapter_kind = "canny"

        def generate(self, source, control, *, prompt, seed):
            return Image.new("RGBA", source.size, (120, 120, 120, 255))

    class IdentityScorer:
        def similarity(self, source, teacher):
            return 1.0

    src = Image.new("RGBA", (64, 64), (240, 190, 80, 255))
    ImageDraw.Draw(src).ellipse((12, 12, 52, 52), fill=(30, 65, 95, 255))
    src.save(tmp_path / "s.png")
    canny_edges(src).save(tmp_path / "c.png")
    row = {
        "image": "s.png",
        "control_image": "c.png",
        "preset": "avatar",
        "source_kind": "photo",
        "control_kind": "canny",
        "license": "CC0-1.0",
        "source_id": "test-cc0",
        "source_url": "https://example.org/s.png",
        "license_url": "https://creativecommons.org/publicdomain/zero/1.0/",
        "attribution": "Test CC0",
        "identity_group": "g1",
    }
    manifest = tmp_path / "m.jsonl"
    manifest.write_text(json.dumps(row))
    with pytest.raises(ValueError, match="accepted 0 pairs"):
        generate_pairs(
            manifest,
            tmp_path / "out.tar",
            teacher=FlatTeacher(),
            identity_scorer=IdentityScorer(),
            ssim_floors={"avatar": 0.55, "icon": 0.65, "scene": 0.50},
            min_pairs=1,
        )

    class TintedTeacher:
        adapter_kind = "canny"

        def generate(self, source, control, *, prompt, seed):
            arr = np.asarray(source, dtype=np.float32)
            arr[..., :3] = np.clip(arr[..., :3] * 0.72 + 25.0, 0.0, 255.0)
            return Image.fromarray(arr.astype(np.uint8), mode="RGBA")

    res = generate_pairs(
        manifest,
        tmp_path / "ok.tar",
        teacher=TintedTeacher(),
        identity_scorer=IdentityScorer(),
        ssim_floors={"avatar": 0.55, "icon": 0.65, "scene": 0.50},
        min_pairs=1,
    )
    assert res["accepted"] == 1


def test_per_preset_dinov2_min_cosine_validation_and_enforcement(tmp_path):
    class FixedScorer:
        def __init__(self, score: float):
            self.score = score

        def similarity(self, source, teacher):
            return self.score

    class CopyTeacher:
        adapter_kind = "canny"

        def generate(self, source, control, *, prompt, seed):
            return source.copy()

    src = Image.new("RGBA", (64, 64), (240, 190, 80, 255))
    ImageDraw.Draw(src).ellipse((12, 12, 52, 52), fill=(30, 65, 95, 255))
    src.save(tmp_path / "p.png")
    canny_edges(src).save(tmp_path / "pc.png")
    base_row = {
        "image": "p.png",
        "control_image": "pc.png",
        "source_kind": "photo",
        "control_kind": "canny",
        "license": "CC0-1.0",
        "source_id": "test-cc0",
        "source_url": "https://example.org/p.png",
        "license_url": "https://creativecommons.org/publicdomain/zero/1.0/",
        "attribution": "Test CC0",
        "identity_group": "g1",
    }
    floors = {"avatar": 0.78, "icon": 0.75, "scene": 0.65}
    manifest = tmp_path / "d.jsonl"

    manifest.write_text(json.dumps({**base_row, "preset": "avatar"}))
    with pytest.raises(ValueError, match="accepted 0 pairs"):
        generate_pairs(
            manifest, tmp_path / "a.tar", teacher=CopyTeacher(),
            identity_scorer=FixedScorer(0.70), identity_floor=floors, min_pairs=1,
        )

    manifest.write_text(json.dumps({**base_row, "preset": "scene"}))
    ok = generate_pairs(
        manifest, tmp_path / "s.tar", teacher=CopyTeacher(),
        identity_scorer=FixedScorer(0.70), identity_floor=floors, min_pairs=1,
    )
    assert ok["accepted"] == 1

    manifests = tmp_path / "manifests"
    models = tmp_path / "models"
    manifests.mkdir()
    models.mkdir()
    _write_remote_dir_manifest(
        manifests / "base.json", "stabilityai/base", "CreativeML Open RAIL++-M", use_restrictions_included=True
    )
    _write_remote_dir_manifest(manifests / "adapter.json", "TencentARC/adapter", "Apache-2.0")
    _write_remote_dir_manifest(
        manifests / "dino.json", "facebook/dinov2-small", "Apache-2.0", model="DINOv2-S/14", training_data="LVD-142M"
    )
    (models / "unet.safetensors.license.json").write_text(json.dumps({
        "remote_fetch": True,
        "artifact": "unet.safetensors",
        "repo_id": "ByteDance/SDXL-Lightning",
        "revision": "c" * 40,
        "remote_path": "unet.safetensors",
        "source_url": "https://huggingface.co/ByteDance/SDXL-Lightning",
        "license": "CreativeML Open RAIL++-M",
        "use_restrictions_included": True,
        "sha256": "d" * 64,
    }))
    (manifests / "teacher.json").write_text(json.dumps({
        "kind": "sdxl-lightning-4step-t2i-adapter",
        "base_dir": "../models/base",
        "base_license_manifest": "base.json",
        "unet_checkpoint": "../models/unet.safetensors",
        "adapter_dir": "../models/adapter",
        "adapter_license_manifest": "adapter.json",
        "adapter_kind": "canny",
    }))
    write_cleanroom_lpips_bundle(tmp_path / "lpips.pt", tmp_path / "lpips.json")
    cfg = tmp_path / "cfg.json"
    cfg.write_text(json.dumps({
        "source_manifest": "d.jsonl",
        "teacher_config": "manifests/teacher.json",
        "dinov2_bundle": "models/dino",
        "dinov2_manifest": "manifests/dino.json",
        "lpips_bundle": "lpips.pt",
        "lpips_manifest": "lpips.json",
        "min_pairs": 1,
        "dinov2_min_cosine": {"avatar": 0.78},
    }))
    with pytest.raises(ValueError, match="dinov2_min_cosine must define avatar, icon, and scene"):
        preflight(cfg)
