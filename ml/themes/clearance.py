"""Offline verification for optional style, vision and landmark inputs."""

import hashlib
import json
import re
from pathlib import Path

PINS = json.loads(Path(__file__).with_name("pins.json").read_text())
BANNED = (
    "plusface",
    "faceid",
    "photomaker",
    "pulid",
    "instantid",
    "openpose",
    "lpc",
    "consistory",
    "storydiffusion",
    "birefnet",
    "imagenet",
    "insightface",
)


def screen(value):
    """Reject prohibited names and known artifact digests, even under aliases."""
    if isinstance(value, dict):
        for key, item in value.items():
            screen(key)
            screen(item)
    elif isinstance(value, (list, tuple)):
        for item in value:
            screen(item)
    elif isinstance(value, str):
        text = re.sub(
            "[^a-z0-9]", "", re.sub(r"\bface identity\b", "portrait", value.lower())
        )
        if any(name in text for name in BANNED) or any(
            h in PINS["denied"] for h in re.findall("[a-f0-9]{64}", value.lower())
        ):
            raise ValueError("prohibited model name or digest")


def verify_pins(root=None):
    """Validate committed pins, and check every file when local staging is requested."""
    approved = PINS["approved"]
    if set(approved) != {
        "mediapipe_face",
        "mediapipe_hair",
        "mediapipe_selfie",
        "openclip",
        "ip_adapter",
    }:
        raise ValueError("missing recipe pin")
    screen(approved)
    paths = {}
    for name, item in approved.items():
        if (
            not re.fullmatch("[0-9a-f]{64}", item["sha256"])
            or item["bytes"] <= 0
            or item["license"] not in {"Apache-2.0", "MIT"}
            or not item["url"].startswith(
                "https://storage.googleapis.com/mediapipe-models/"
                if name.startswith("mediapipe_")
                else "https://huggingface.co/"
            )
            or Path(item["path"]).is_absolute()
            or ".." in Path(item["path"]).parts
        ):
            raise ValueError("invalid recipe pin")
        if root is None:
            continue
        path = (Path(root) / item["path"]).resolve()
        if (
            Path(root).resolve() not in path.parents
            or not path.is_file()
            or path.stat().st_size != item["bytes"]
        ):
            raise ValueError(f"missing or wrong byte count: {name}")
        with path.open("rb") as stream:
            digest = hashlib.file_digest(stream, "sha256").hexdigest()
        if digest != item["sha256"]:
            raise ValueError(f"unapproved model digest: {name}")
        paths[name] = path
    return paths
