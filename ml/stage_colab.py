"""Safely stage the two M6 source/input archives in Colab's local SSD."""

from __future__ import annotations

import shutil
import tarfile
from pathlib import Path


def extract_data(archive_path: str, destination: str) -> None:
    root = Path(destination).resolve()
    root.mkdir(parents=True, exist_ok=True)
    with tarfile.open(archive_path, "r:") as archive:
        for member in archive:
            target = (root / member.name).resolve()
            if target != root and root not in target.parents:
                raise ValueError(f"archive path escapes destination: {member.name}")
            if member.isdir():
                target.mkdir(parents=True, exist_ok=True)
            elif member.isfile():
                target.parent.mkdir(parents=True, exist_ok=True)
                stream = archive.extractfile(member)
                if stream is None:
                    raise ValueError(f"archive member has no body: {member.name}")
                with stream, target.open("wb") as output:
                    shutil.copyfileobj(stream, output)
            else:
                raise ValueError(f"links and special archive entries are not allowed: {member.name}")


def main() -> None:
    print("[stage] started extraction", flush=True)
    extract_data("/content/pixel16-source.tar", "/content/pixel16")
    extract_data("/content/m6-inputs.tar", "/content/m6")
    if not Path("/content/m6/config.json").is_file():
        raise SystemExit("input archive must contain config.json at its root")
    print("M6 archives staged on /content SSD")


if __name__ == "__main__":
    main()
