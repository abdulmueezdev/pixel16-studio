"""Offline forge gate for sprites generated from approved Canny/LoRA plans."""

from __future__ import annotations

import argparse
import base64
import io
import json
import re
import subprocess
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

from engine.export import convert
from ml.c1_scope import figure_height
from ml.gen_pairs import PALETTES, DINOv2IdentityFloor
from ml.prepare_smoke_sources import canny_edges
from ml.teachers import load_teacher, sha256_file, verify_artifact_manifest
from ml.themes.bank import validate_sprite_record
from ml.themes.clearance import verify_pins
from ml.themes.exemplars import batch, face_counter
from ml.themes.exemplars import template as bundled_template
from ml.themes.hero import hero_source, two_pass
from ml.themes.train_lora import recipe

ROOT = Path(__file__).resolve().parent / "themes"


def allocate_session(session, hardware="L4"):
    """Host only. Retry the allocation once on T4 for an L4 availability error."""
    if hardware not in ("L4", "T4"):
        raise ValueError("GPU type must be L4 or T4")

    def allocate(kind):
        return subprocess.run(
            ["colab", "new", "--gpu", kind, "-s", session] + (["--high-mem"] if kind == "T4" else []),
            capture_output=True,
            text=True,
            check=False,
        )

    result = allocate(hardware)
    if (
        result.returncode
        and hardware == "L4"
        and re.search(r"\b503\b", result.stderr + result.stdout)
    ):
        hardware = "T4"
        result = allocate(hardware)
    result.check_returncode()
    return hardware


def device_config(hardware):
    return {
        "device": "cpu" if hardware == "cpu" else "cuda",
        "dtype": {"cpu": "float32", "L4": "bfloat16", "T4": "float16"}[hardware],
    }


def exemplar_batch(theme, teacher, identity, paths, output, seed):
    plan = validate_generation_plan(
        theme, bundled_template(theme), ROOT / "lora" / f"{theme}.json"
    )
    with face_counter(paths) as count:
        return batch(
            plan,
            mannequin(plan),
            teacher,
            identity,
            output,
            seed,
            count,
            bust=mannequin(plan, bust=True),
        )


def validate_generation_plan(theme_id: str, mannequin: str | Path, lora_config: str | Path) -> dict:
    """Validate original mannequin proportions and the approved GPU Canny LoRA plan."""
    if theme_id not in PALETTES:
        raise ValueError("forge theme must be medieval or darkfantasy")
    template = Path(mannequin)
    config = json.loads(Path(lora_config).read_text())
    expected_ratio = (1, 3) if theme_id == "medieval" else (1, 6)
    svg = template.read_text()
    width = re.search(r'\bwidth="(\d+)"', svg)
    height = re.search(r'\bheight="(\d+)"', svg)
    if not width or not height or int(width.group(1)) * expected_ratio[1] != int(height.group(1)) * expected_ratio[0]:
        raise ValueError("mannequin template has the wrong theme aspect ratio")
    if (
        config != recipe(theme_id)
        or config.get("theme_id") != theme_id
        or config.get("model") != "SDXL-Lightning"
        or config.get("model_license") != "CreativeML Open RAIL++-M"
        or config.get("base_exemplars") != "CC0-1.0"
        or config.get("adapter") != "canny-t2i-adapter"
        or config.get("device_policy") != "L4-first-T4-fallback"
    ):
        raise ValueError("LoRA plan must use licensed SDXL-Lightning, CC0 exemplars, and Canny")
    return {"theme_id": theme_id, "template": str(template), "lora_config": config}


def forge_candidate(
    candidate_path: str | Path,
    provenance_path: str | Path,
    *,
    theme_id: str,
    grid_size: str = "32x32",
    output_dir: str | Path | None = None,
) -> dict:
    """Run engine export invariants and optionally write a private sprite bundle."""
    provenance_file = Path(provenance_path).resolve()
    provenance = json.loads(provenance_file.read_text())
    validate_sprite_record(provenance, provenance_file.parent)
    if provenance["theme_id"] != theme_id:
        raise ValueError("candidate theme does not match exemplar provenance")
    if sha256_file(candidate_path) != provenance["sha256"]:
        raise ValueError("candidate digest differs from reviewed sprite")
    if grid_size not in ("32x32", "48x48", "64x64"):
        raise ValueError("unsupported sprite grid")
    with Image.open(candidate_path) as source:
        frame = source.convert("RGBA")
    palette_id = PALETTES[theme_id]
    result, score = convert(
        np.asarray(frame, dtype=np.uint8),
        preset="avatar",
        grid_size=grid_size,
        max_colors=24,
        scale_factor=4,
        palette_id=palette_id,
        theme_id=theme_id,
    )
    sprite_item = {
        "id": provenance["id"],
        "name": provenance["id"].replace("-", " ").title(),
        "grid_size": grid_size,
        "palette": palette_id,
        "file": f"{provenance['id']}.png",
    }
    report = {"status": "EXPORT_GATES_PASS", "sprite_item": sprite_item, "ssim": float(score)}
    if output_dir is not None:
        output = Path(output_dir)
        if output.exists() and any(output.iterdir()):
            raise FileExistsError("forge output directory must be empty")
        output.mkdir(parents=True, exist_ok=True)
        (output / f"{provenance['id']}.png").write_bytes(
            base64.b64decode(result["native_1x_png"], validate=True)
        )
        (output / "sprite-item.json").write_text(
            json.dumps(sprite_item, indent=2, sort_keys=True) + "\n"
        )
        (output / "provenance.json").write_text(
            json.dumps({**provenance, "export_sha256": sha256_file(output / f"{provenance['id']}.png")}, indent=2, sort_keys=True) + "\n"
        )
        report["output_dir"] = str(output.resolve())
    return report


def full_body(theme: str) -> Image.Image:
    return mannequin({"template": bundled_template(theme)})


def mannequin(plan: dict, *, bust=False) -> Image.Image:
    """Center the actual foreground, independent of template whitespace."""
    import cairosvg

    path = Path(plan["template"]).resolve()
    if path not in [bundled_template(theme).resolve() for theme in PALETTES]:
        raise ValueError("only bundled mannequin templates are allowed")
    height = figure_height()
    if bust:
        sprite = Image.new("RGBA", (height, height))
        # One continuous head, neck and shoulder contour. A circular head over
        # a rectangular base encouraged medallions in the Lightning pilot.
        side = [
            (50, 0), (61, 2), (70, 9), (74, 20), (73, 36), (69, 47),
            (61, 56), (61, 63), (88, 73), (96, 80), (100, 92),
            (83, 96), (50, 100),
        ]
        outline = side + [(100 - x, y) for x, y in reversed(side[1:-1])]
        ImageDraw.Draw(sprite).polygon(
            [((height - 1) * x // 100, (height - 1) * y // 100) for x, y in outline],
            "#382e2b",
        )
    else:
        data = cairosvg.svg2png(bytestring=path.read_bytes(), output_height=1024)
        with Image.open(io.BytesIO(data)) as svg:
            sprite = svg.crop(svg.getbbox())
        ratio = 3 if path == bundled_template("medieval").resolve() else 6
        sprite = sprite.resize(
            (round(height / ratio), height), Image.Resampling.NEAREST
        )
    canvas = Image.new("RGBA", (1024, 1024))
    canvas.paste(sprite, ((1024 - sprite.width) // 2, (1024 - height) // 2))
    return canvas


def generate(plan: dict, teacher_path: Path, lora: Path, output: Path, seed: int, portrait: Path, hardware: str) -> None:
    """Write an unapproved sprite and its generation evidence for human review."""
    config = json.loads(teacher_path.read_text())
    if config["adapter_kind"] != "canny" or lora.suffix != ".safetensors":
        raise ValueError("expected Canny adapter and safetensors LoRA")
    evidence = verify_artifact_manifest(lora, plan["lora_config"]["model_license"])
    if evidence.get("theme_id") != plan["theme_id"]:
        raise ValueError("LoRA theme mismatch")
    from ml.themes.bank import validate_bank_manifest
    from ml.themes.exemplars import training_rows

    bank = lora.parent / evidence["theme_exemplar_manifest"]
    rows = (
        training_rows(bank)
        if bank.name == "training.json"
        else validate_bank_manifest(bank)
    )
    if any(row["theme_id"] != plan["theme_id"] for row in rows):
        raise ValueError("LoRA bank theme mismatch")
    source = hero_source(portrait)
    config.update(device_config(hardware))
    teacher = load_teacher(config, teacher_path.parent, defer_placement=True)
    results = two_pass(
        teacher, plan, config, teacher_path.parent, lora, source, mannequin(plan), seed
    )
    output.mkdir(parents=True, exist_ok=False)
    metadata: dict = dict(
        plan,
        teacher=teacher.provenance,
        lora=evidence,
        seed=seed,
        curation={},
        stages={},
    )
    for stage, (sprite, report) in results.items():
        file = output / f"{stage}.png"
        sprite.save(file)
        metadata["stages"][stage] = dict(
            report, file=file.name, sha256=sha256_file(file)
        )
    (output / "generation.json").write_text(json.dumps(metadata, indent=2))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--allocate-session", help="host only: allocate a named Colab session"
    )
    parser.add_argument("--teacher", type=Path)
    parser.add_argument(
        "--batch",
        action="store_true",
        help="generate a scoped batch and curate 80 training sprites",
    )
    parser.add_argument("--portrait", type=Path)
    parser.add_argument("--hardware", choices=("cpu", "L4", "T4"), default="L4")
    parser.add_argument("--lora", type=Path)
    parser.add_argument("--seed", default=2026, type=int)
    parser.add_argument(
        "--candidate", help="PNG from the licensed Canny/LoRA generation stage"
    )
    parser.add_argument("--provenance", help="per-sprite human-reviewed CC0 manifest")
    parser.add_argument("--theme", choices=tuple(PALETTES))
    parser.add_argument("--grid-size", default="32x32")
    parser.add_argument("--mannequin", type=Path)
    parser.add_argument("--lora-config", type=Path)
    parser.add_argument(
        "--write", type=Path, help="write a private sprite bundle; default only checks"
    )
    args = parser.parse_args()
    if args.allocate_session:
        if args.theme or args.teacher or args.candidate or args.write or args.batch:
            parser.error("allocation is a separate host operation")
        print(allocate_session(args.allocate_session, args.hardware))
        return
    if not args.theme:
        parser.error("--theme is required for forge operations")
    template = args.mannequin or bundled_template(args.theme)
    lora = args.lora_config or ROOT / "lora" / f"{args.theme}.json"
    plan = validate_generation_plan(args.theme, template, lora)
    if args.batch and (not args.teacher or args.lora):
        parser.error("--batch requires --teacher without --lora")
    if args.teacher and not args.lora:
        from ml.themes.identity import remove_key
        from ml.themes.style import prompt_for

        if not args.write or args.portrait:
            parser.error("exemplar generation requires --write and a bundled mannequin")
        config = json.loads(args.teacher.read_text())
        if config["adapter_kind"] != "canny":
            parser.error("exemplars require Canny")
        config.update(
            **device_config(args.hardware), strength=1.0, adapter_conditioning_scale=0.8
        )
        teacher = load_teacher(config, args.teacher.parent)
        if args.batch:
            root = args.teacher.parent
            identity = DINOv2IdentityFloor(
                root / config["dinov2_bundle"], root / config["dinov2_manifest"]
            )
            paths = verify_pins(root / config["recipe_root"])
            print(
                exemplar_batch(
                    args.theme, teacher, identity, paths, args.write, args.seed
                )
            )
            return
        src = mannequin(plan)
        prompt = prompt_for(args.theme,"scout","body")
        raw = teacher.generate(src, canny_edges(src), prompt=prompt, seed=args.seed)
        sprite = remove_key(raw, args.theme)
        args.write.mkdir(parents=True,exist_ok=False)
        sprite.save(args.write/"candidate.png")
        (args.write/"generation.json").write_text(json.dumps(dict(plan,teacher=teacher.provenance,
            seed=args.seed,prompt=prompt,sha256=sha256_file(args.write/"candidate.png"),curation={})))
        return
    if args.teacher:
        if not args.lora or not args.write or not args.portrait:
            parser.error("generation requires --portrait, --lora and --write")
        generate(plan, args.teacher, args.lora, args.write, args.seed,args.portrait,args.hardware)
        return
    if not args.candidate and not args.provenance:
        print(json.dumps({"canny_size": canny_edges(mannequin(plan)).size, "gpu_allocated": False}))
        return
    if not args.candidate or not args.provenance:
        parser.error("export requires --candidate and --provenance")
    report = forge_candidate(
        args.candidate, args.provenance, theme_id=args.theme,
        grid_size=args.grid_size, output_dir=args.write,
    )
    print(json.dumps({**report, "generation_plan": plan, "gpu_allocated": False}, sort_keys=True))


if __name__ == "__main__":
    main()
