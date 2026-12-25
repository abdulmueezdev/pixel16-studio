"""Pinned upstream releases shared by the downloader and local model loaders."""

import hashlib
from pathlib import Path

MODELS = Path(__file__).resolve().parents[1] / "models"
YUNET = "face_detection_yunet_2023mar.onnx"
ISNET = "isnet-general-use.onnx"
STUDENT = "student_fp16.onnx"
# Set to (sha256_hex, byte_size) when promoting a reviewed M6 student.
STUDENT_PIN: tuple[str, int] | None = None
# MIT, https://github.com/opencv/opencv_zoo/blob/48b10fa505aeb51fbd127fc60a5c660040e823b7/models/face_detection_yunet/LICENSE
# Apache-2.0, https://github.com/xuebinqin/DIS/blob/main/LICENSE.md
RELEASES = {
    YUNET: (
        "https://media.githubusercontent.com/media/opencv/opencv_zoo/"
        "48b10fa505aeb51fbd127fc60a5c660040e823b7/models/face_detection_yunet/" + YUNET,
        "8f2383e4dd3cfbb4553ea8718107fc0423210dc964f9f4280604804ed2552fa4",
        232589,
    ),
    ISNET: (
        "https://github.com/danielgatis/rembg/releases/download/v0.0.0/" + ISNET,
        "60920e99c45464f2ba57bee2ad08c919a52bbf852739e96947fbb4358c0d964a",
        178648008,
    ),
}


def verify_file(path: Path, digest: str, size: int) -> bool:
    """Check exact byte length and SHA-256 digest of a local model file."""
    if size <= 0 or not path.is_file() or path.stat().st_size != size:
        return False
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest() == digest.lower()


def verified(path: Path, name: str) -> bool:
    """Check both the release length and SHA-256 before installation or use."""
    if name == STUDENT:
        return STUDENT_PIN is not None and verify_file(path, STUDENT_PIN[0], STUDENT_PIN[1])
    _, digest, size = RELEASES[name]
    return verify_file(path, digest, size)
