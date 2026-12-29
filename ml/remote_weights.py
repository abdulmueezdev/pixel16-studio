"""Validate pinned model manifests and stream verified files to disk."""

from __future__ import annotations

import hashlib
import json
import re
import urllib.request
from pathlib import Path, PurePosixPath

from engine.weights import ISNET, MODELS, RELEASES, verified
from ml.teachers import sha256_file
from ml.themes.clearance import PINS, verify_pins

HF_PREFIX = "https://huggingface.co/"
_REPO_RE = re.compile(r"^[A-Za-z0-9._-]+/[A-Za-z0-9._-]+$")
_REV_RE = re.compile(r"^[0-9a-f]{40}$")
_SHA256_RE = re.compile(r"^[0-9a-f]{64}$")


def _safe_rel_path(raw: object) -> str:
    if not isinstance(raw, str) or not raw or "\\" in raw:
        raise ValueError(f"invalid relative path in remote manifest: {raw!r}")
    pure = PurePosixPath(raw)
    if pure.is_absolute() or ".." in pure.parts or any(part in ("", ".") for part in pure.parts):
        raise ValueError(f"unsafe relative path in remote manifest: {raw!r}")
    return pure.as_posix()


def validate_remote_manifest(
    manifest: dict,
    expected_license: str,
    *,
    require_files: bool = True,
    expected_model: str | None = None,
    expected_training_data: str | None = None,
) -> dict:
    """Validate pinned commit revision, HTTPS HF URL, license, and SHA-256 digests."""
    if manifest.get("remote_fetch") is not True:
        raise ValueError("remote manifest must set remote_fetch=true")
    repo_id = manifest.get("repo_id")
    if not isinstance(repo_id, str) or not _REPO_RE.fullmatch(repo_id):
        raise ValueError(f"invalid Hugging Face repo_id: {repo_id!r}")
    revision = manifest.get("revision")
    if not isinstance(revision, str) or not _REV_RE.fullmatch(revision):
        raise ValueError(f"remote manifest must pin a 40-char commit revision, got: {revision!r}")
    source_url = manifest.get("source_url")
    if not isinstance(source_url, str) or not source_url.startswith(HF_PREFIX):
        raise ValueError(f"remote manifest source_url must start with {HF_PREFIX}")
    if manifest.get("license") != expected_license:
        raise ValueError(f"unapproved license in remote manifest: {manifest.get('license')!r}")
    if expected_license == "CreativeML Open RAIL++-M" and manifest.get("use_restrictions_included") is not True:
        raise ValueError("Open RAIL++-M restrictions must travel with remote teacher manifest")
    if expected_model is not None and manifest.get("model") != expected_model:
        raise ValueError(f"remote manifest model must be {expected_model!r}")
    if expected_training_data is not None and manifest.get("training_data") != expected_training_data:
        raise ValueError(f"remote manifest training_data must be {expected_training_data!r}")
    if require_files:
        files = manifest.get("files")
        if not isinstance(files, list) or not files:
            raise ValueError("remote directory manifest must list non-empty files")
        seen: set[str] = set()
        for item in files:
            if not isinstance(item, dict):
                raise ValueError("remote manifest file entry must be an object")  # noqa: TRY004 - manifest contract error
            rel = _safe_rel_path(item.get("path"))
            digest = item.get("sha256")
            if not isinstance(digest, str) or not _SHA256_RE.fullmatch(digest):
                raise ValueError(f"invalid sha256 for remote file {rel!r}")
            if rel in seen:
                raise ValueError(f"duplicate remote file entry: {rel!r}")
            seen.add(rel)
    else:
        _safe_rel_path(manifest.get("remote_path"))
        artifact = manifest.get("artifact")
        if not isinstance(artifact, str) or not artifact.strip():
            raise ValueError("remote artifact manifest requires non-empty artifact name")
        digest = manifest.get("sha256")
        if not isinstance(digest, str) or not _SHA256_RE.fullmatch(digest):
            raise ValueError("invalid sha256 in remote artifact manifest")
    return manifest


def _stream_verified(
    url: str, dest: Path, expected_sha256: str, expected_bytes: int | None = None
) -> None:
    if (url, expected_sha256, expected_bytes) != RELEASES[ISNET] and not url.startswith(
        (HF_PREFIX, "https://storage.googleapis.com/mediapipe-models/")
    ):
        raise ValueError(f"refusing unapproved URL: {url!r}")
    dest.parent.mkdir(parents=True, exist_ok=True)
    if (
        dest.is_file()
        and (expected_bytes is None or dest.stat().st_size == expected_bytes)
        and sha256_file(dest) == expected_sha256
    ):
        return
    temp = dest.with_suffix(dest.suffix + ".tmp")
    hasher = hashlib.sha256()
    total = 0
    print(f"[weights] downloading {dest.name} ...", flush=True)
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Pixel16Studio/1.0"})
        with (
            urllib.request.urlopen(req, timeout=300) as response,
            temp.open("wb") as out,
        ):
            for chunk in iter(lambda: response.read(1024 * 1024), b""):
                if expected_bytes is not None and total + len(chunk) > expected_bytes:
                    raise ValueError("weight exceeds pinned byte count")
                hasher.update(chunk)
                out.write(chunk)
                total += len(chunk)
        if expected_bytes is not None and total != expected_bytes:
            raise ValueError("weight byte count mismatch")
        actual = hasher.hexdigest()
        if actual != expected_sha256:
            raise ValueError(f"SHA-256 mismatch for {dest.name}: expected {expected_sha256}, got {actual}")
        temp.replace(dest)
        print(f"[weights] verified {dest.name} ({total / (1024 * 1024):.1f} MiB)", flush=True)
    except Exception:
        temp.unlink(missing_ok=True)
        raise


def ensure_remote_directory(
    directory: Path,
    manifest_path: Path,
    expected_license: str,
    *,
    expected_model: str | None = None,
    expected_training_data: str | None = None,
) -> None:
    """Download every file in a remote directory manifest to local SSD and verify SHA-256."""
    manifest = json.loads(manifest_path.read_text())
    if manifest.get("remote_fetch") is not True:
        return
    validate_remote_manifest(
        manifest,
        expected_license,
        require_files=True,
        expected_model=expected_model,
        expected_training_data=expected_training_data,
    )
    repo_id = manifest["repo_id"]
    revision = manifest["revision"]
    for item in manifest["files"]:
        rel = _safe_rel_path(item["path"])
        url = f"{HF_PREFIX}{repo_id}/resolve/{revision}/{rel}"
        _stream_verified(url, directory / rel, item["sha256"], item.get("bytes"))


def ensure_remote_artifact(artifact_path: Path, expected_license: str) -> None:
    """Download a single artifact described by ``<path>.license.json`` and verify SHA-256."""
    manifest_path = Path(str(artifact_path) + ".license.json")
    manifest = json.loads(manifest_path.read_text())
    if manifest.get("remote_fetch") is not True:
        return
    validate_remote_manifest(manifest, expected_license, require_files=False)
    url = f"{HF_PREFIX}{manifest['repo_id']}/resolve/{manifest['revision']}/{_safe_rel_path(manifest['remote_path'])}"
    _stream_verified(url, artifact_path, manifest["sha256"])


BASE_MANIFEST = Path(__file__).parent / "manifests/sdxl_base.manifest.json"


def read_teacher(config, root):
    path = root / config["teacher_config"]
    teacher = json.loads(path.read_text())
    if config.get("phase") == "C1":
        teacher["base_license_manifest"] = str(BASE_MANIFEST.resolve())
    return teacher, path.parent


def ensure_recipe_weights(directory: Path) -> None:
    """Download only the five approved recipe artifacts, checking bytes before install."""
    verify_pins()
    for item in PINS["approved"].values():
        dest = (directory / _safe_rel_path(item["path"])).resolve()
        if directory.resolve() not in dest.parents:
            raise ValueError("recipe path escapes model directory")
        _stream_verified(item["url"], dest, item["sha256"], item["bytes"])


def isnet_pin(*, fetch=False):
    """Verify the engine release, staged under /content/pixel16/models in Colab."""
    url, digest, size = RELEASES[ISNET]
    path = MODELS / ISNET
    if fetch:
        _stream_verified(url, path, digest, size)
    if (fetch or path.exists()) and not verified(path, ISNET):
        raise ValueError("unverified IS-Net release")
    return {"file": ISNET, "sha256": digest, "bytes": size, "verified": path.is_file()}


def ensure_job_weights(config: dict, root: Path) -> None:
    """Ensure all pinned remote teacher and DINOv2 weights exist on local SSD."""

    def resolve(base: Path, raw: str) -> Path:
        path = Path(raw)
        return path if path.is_absolute() else base / path

    if config.get("phase") == "C1":
        isnet_pin(fetch=True)
    teacher_cfg, troot = read_teacher(config, root)
    if "recipe_root" in config:
        ensure_recipe_weights(root / config["recipe_root"])
    ensure_remote_directory(
        resolve(troot, teacher_cfg["base_dir"]),
        resolve(troot, teacher_cfg["base_license_manifest"]),
        "CreativeML Open RAIL++-M",
    )
    ensure_remote_artifact(resolve(troot, teacher_cfg["unet_checkpoint"]), "CreativeML Open RAIL++-M")
    ensure_remote_directory(
        resolve(troot, teacher_cfg["adapter_dir"]),
        resolve(troot, teacher_cfg["adapter_license_manifest"]),
        "Apache-2.0",
    )
    ensure_remote_directory(
        resolve(root, config["dinov2_bundle"]),
        resolve(root, config["dinov2_manifest"]),
        "Apache-2.0",
        expected_model="DINOv2-S/14",
        expected_training_data="LVD-142M",
    )
