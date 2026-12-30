"""C2 report inventory shared by the worker and host. No arbitrary download paths."""

import argparse
import json
import re
from pathlib import Path

from ml.teachers import sha256_file


def artifacts(report):
    synthetic = report["synthetic"]
    names = (
        ["SYNTHETIC-ONLY.onnx"]
        if synthetic
        else [
            "student_fp16.onnx",
            "student_fp16.onnx.license.json",
        ]
    )
    for sample in report["samples"]:
        name = sample["file"]
        if not re.fullmatch(r"sample-\d+-avatar-[a-zA-Z0-9_-]+\.png", name):
            raise ValueError("invalid C2 review filename")
        names.append("review/" + name)
    names.append("checkpoints/student-best.pt")
    if not synthetic:
        names.extend(
            f"checkpoints/student-epoch-{epoch:03d}.pt" for epoch in range(5, 51, 5)
        )
    return names


def publish(output: Path, commit: str) -> None:
    path = output / "report.json"
    report = json.loads(path.read_text())
    report["source_commit"] = commit
    report["artifacts"] = {
        name: sha256_file(output / name) for name in artifacts(report)
    }
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(report, indent=2, allow_nan=False))
    tmp.replace(path)


def inventory(output, commit, pairs_sha, *, verify=False, synthetic=False):
    report = json.loads((output / "report.json").read_text())
    names = artifacts(report)
    hashes = report["artifacts"]
    if (
        report["phase"] != "C2"
        or report["synthetic"] is not synthetic
        or report["source_commit"] != commit
        or report["pairs_sha256"] != pairs_sha
        or set(hashes) != set(names)
        or report["onnx_sha256"] != hashes[names[0]]
    ):
        raise ValueError("invalid C2 report inventory")
    if verify:
        for name in names:
            if sha256_file(output / name) != hashes[name]:
                raise ValueError(f"C2 digest mismatch: {name}")
    return names


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("output", type=Path)
    parser.add_argument("commit")
    parser.add_argument("pairs_sha")
    parser.add_argument("--verify", action="store_true")
    args = parser.parse_args()
    for name in inventory(args.output, args.commit, args.pairs_sha, verify=args.verify):
        print(name)
