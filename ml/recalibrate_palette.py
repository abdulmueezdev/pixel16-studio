"""Recompute the palette gate from a single Colab report's held-out scores."""

import argparse
import json
import math
from pathlib import Path

from ml.train_student import PRESETS, _palette_promotion_gate


def recalibrate(report: dict) -> dict[str, object]:
    """Validate preset means and apply the same margin as student training."""
    training = report["training"]
    presets = ("avatar",) if report.get("phase") == "C2" else tuple(PRESETS)
    for key in ("validation", "v1_reference"):
        metrics = training[key]
        if set(metrics["by_preset"]) != set(presets):
            raise ValueError("unexpected validation presets")
        scores = [metrics["by_preset"][p]["palette_accuracy"] for p in presets]
        if not all(0 <= score <= 1 for score in scores) or not math.isclose(
            sum(scores) / len(scores), metrics["palette_accuracy"]
        ):
            raise ValueError(f"invalid {key} palette accuracy")
    return _palette_promotion_gate(training["validation"], training["v1_reference"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("report", type=Path)
    print(json.dumps(recalibrate(json.loads(parser.parse_args().report.read_text()))))
