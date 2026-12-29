"""Bound the C1 host profile before staging or running a worker."""

import os

LIMITS = {
    "C1_RAW_PER_THEME": (130, 60, 160),
    "C1_PAIRS_PER_THEME": (450, 200, 500),
    "C1_LORA_STEPS": (750, 450, 900),
}


def scope():
    return {
        key: max(low, min(high, int(os.environ.get(key, str(default)))))
        for key, (default, low, high) in LIMITS.items()
    }


def checkpoints():
    steps = scope()["C1_LORA_STEPS"]
    return [round(steps * fraction / 5) for fraction in (3, 4, 5)]
