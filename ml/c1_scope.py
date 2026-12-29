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


STAGES = ("exemplars", "lora", "pairs")


def selected_stages():
    names = tuple(
        part.strip() for part in os.getenv("C1_STAGES", ",".join(STAGES)).split(",")
    )
    if names not in (STAGES, STAGES[:2], STAGES[1:], *((name,) for name in STAGES)):
        raise ValueError("C1_STAGES must list consecutive stages in pipeline order")
    return names


def figure_height():
    return round(
        1024 * max(0.70, min(0.85, float(os.getenv("C1_FIGURE_HEIGHT_FRAC", ".78"))))
    )


def min_component_fraction():
    return max(0.10, min(0.20, float(os.getenv("C1_MIN_COMPONENT_FRAC", ".15"))))


def profile():
    return {
        **scope(),
        "C1_STAGES": ",".join(selected_stages()),
        "C1_FIGURE_HEIGHT_FRAC": figure_height() / 1024,
        "C1_MIN_COMPONENT_FRAC": min_component_fraction(),
        "C1_CHROMA_DE": 0.12,
    }
