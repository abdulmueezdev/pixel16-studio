"""Install pinned YuNet and optionally IS-Net in the ignored models directory."""

import argparse
import sys
import tempfile
from pathlib import Path
from urllib.request import urlopen

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from engine.weights import ISNET, MODELS, RELEASES, YUNET, verified


def fetch(name: str) -> None:
    """Only replace a local model after a complete, verified download."""
    path = MODELS / name
    url, digest, size = RELEASES[name]
    if not url.startswith("https://"):
        raise ValueError(f"{name} release URL must use HTTPS")
    if not verified(path, name):
        MODELS.mkdir(exist_ok=True)
        with tempfile.TemporaryDirectory(dir=MODELS) as directory:
            temp = Path(directory) / name
            with urlopen(url, timeout=60) as response, temp.open("wb") as output:
                while chunk := response.read(1024 * 1024):
                    if output.tell() + len(chunk) > size:
                        raise ValueError(f"{name} exceeds release size")
                    output.write(chunk)
            if not verified(temp, name):
                raise ValueError(f"{name} failed size or SHA-256 verification")
            temp.replace(path)
    print(f"{name} verified SHA-256 {digest}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--with-cutout", action="store_true", help="also install IS-Net")
    args = parser.parse_args()
    fetch(YUNET)
    if args.with_cutout:
        fetch(ISNET)
