"""Private C1 training candidates. Automatic screening never grants human review."""

import json
from collections import Counter
from contextlib import contextmanager
from pathlib import Path

import numpy as np
from PIL import Image, ImageOps
from scipy import ndimage

from ml.c1_scope import scope
from ml.prepare_smoke_sources import LIGHTNING_REV, canny_edges
from ml.teachers import sha256_file
from ml.themes.clearance import screen
from ml.themes.identity import remove_key
from ml.themes.style import GRIDS, ROLES, prompt_for, snap, training_canvas

TEMPLATES = {"medieval": "medieval-chibi.svg", "darkfantasy": "darkfantasy-tall.svg"}


def template(theme):
    return Path(__file__).parent / "templates" / TEMPLATES[theme]


def silhouette(sprite, theme, kind="body"):
    """Reject broken backdrops, implausible bounds and excess head/limb branches."""
    alpha = np.asarray(sprite.getchannel("A")) > 0
    if (
        alpha.mean() > 0.65
        or np.concatenate([alpha[0], alpha[-1], alpha[:, 0], alpha[:, -1]]).mean()
        > 0.02
    ):
        raise ValueError("backdrop")
    labels, _ = ndimage.label(alpha, np.ones((3, 3)))
    sizes = np.bincount(labels.ravel())[1:]
    if not sizes.size or sizes.max() < 0.97 * alpha.sum():
        raise ValueError("fragmented")
    mask = labels == sizes.argmax() + 1
    y, x = ndimage.find_objects(mask.astype(np.uint8))[0]
    mask = mask[y, x]
    h, w = mask.shape
    if kind == "bust":
        if h < 0.55 * sprite.height or not 0.7 <= h / w <= 1.7:
            raise ValueError("bust proportion")
        return h / w
    ratio = 3 if theme == "medieval" else 6
    if h < 0.55 * sprite.height or abs(h / w / ratio - 1) > 0.35:
        raise ValueError("proportion")
    # Suppress tiny outline breaks before counting horizontal silhouette runs.
    mask = ndimage.binary_closing(mask, np.ones((1, max(1, w // 24))), border_value=0)
    runs = np.diff(np.pad(mask.astype(int), ((0, 0), (1, 0))), axis=1)
    counts = (runs == 1).sum(1)
    for band, maximum in [
        (counts[int(0.09 * h) : int(0.65 * h / ratio)], 1),
        (counts[int(0.3 * h) : int(0.65 * h)], 3),
        (counts[int(0.75 * h) : int(0.94 * h)], 2),
    ]:
        if np.count_nonzero(band > maximum) > 0.03 * h:
            raise ValueError("extra head or limb")
    return h / w


@contextmanager
def face_counter(paths):
    """Reuse the CPU landmarker for all frames in a batch."""
    import mediapipe as mp

    vision = mp.tasks.vision
    options = vision.FaceLandmarkerOptions(
        base_options=mp.tasks.BaseOptions(
            model_asset_path=str(paths["mediapipe_face"]),
            delegate=mp.tasks.BaseOptions.Delegate.CPU,
        ),
        num_faces=3,
    )
    with vision.FaceLandmarker.create_from_options(options) as detector:

        def count(image):
            rgb = np.ascontiguousarray(image.convert("RGB"))
            return len(
                detector.detect(
                    mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb)
                ).face_landmarks
            )

        yield count


def curate(frame, theme, kind, stats, *, segment=None):
    """Keep shape heuristics for review without vetoing a valid cleaned matte."""
    sprite = remove_key(frame, theme, segment=segment, stats=stats, bust=kind == "bust")
    x, y, right, bottom = sprite.getbbox()
    stats["ratio"] = (bottom - y) / (right - x)
    try:
        silhouette(sprite, theme, kind)
    except ValueError as exc:
        stats["shape_warning"] = str(exc)
    return sprite


def paste_tile(sheet, canvas, index):
    tile = ImageOps.pad(canvas, (160, 160), method=Image.Resampling.NEAREST)
    sheet.paste(tile, (index % 10 * 160, index // 10 * 160))


def bank_census(generated, rows, rejected, reserves):
    return {
        "generated": generated,
        "curated": len(rows),
        "reserves": len(reserves),
        "rejected": dict(Counter(rejected.values())),
    }


def batch(plan, source, teacher, identity, output, seed, face_count, *, bust=None):
    """Keep the first 80 passes and screen remaining raw frames for audit swaps."""
    theme = plan["theme_id"]
    if Path(plan["template"]).resolve() != template(theme).resolve():
        raise ValueError("only original C1 mannequins allowed")
    output.mkdir(parents=True, exist_ok=False)
    raw = output / "raw"
    raw.mkdir()
    controls = [(source, canny_edges(source), "body")]
    if bust is not None:
        controls.append((bust, canny_edges(bust), "bust"))
    rows: list[dict] = []
    reserves: list[dict] = []
    rejected: dict[str, str] = {}
    features: list[np.ndarray] = []
    sheet = Image.new("RGB", (1600, 1280), "#ded8cc")
    limit = scope()["C1_RAW_PER_THEME"]
    generated = 0
    try:
        for index in range(limit):
            if limit - index + len(rows) < 80:
                break
            if index % 10 == 0 or index == limit - 1:
                print(
                    f"[c1] {theme} generating {index + 1}/{limit} curated={len(rows)}/80 rejected={len(rejected)}",
                    flush=True,
                )
            n = seed + index
            role = ROLES[index % len(ROLES)]
            pose, edges, kind = controls[index % len(controls)]
            prompt = prompt_for(theme, role, kind, index=index)
            frame = teacher.generate(pose, edges, prompt=prompt, seed=n)
            frame.save(raw / f"{n}.png")
            generated += 1
            try:
                stats: dict = {}
                sprite = curate(frame, theme, kind, stats)
                if face_count(sprite) > 1:
                    raise ValueError("multi_figure_only_if_uncleanable")
                crop = sprite.crop(sprite.getbbox())
                feature = identity.embedding(crop).detach().cpu().numpy().ravel()
                if not np.isfinite(feature).all() or not np.isclose(
                    np.linalg.norm(feature), 1.0, atol=0.001
                ):
                    raise ValueError("invalid embedding")
                similarity = max((float(f @ feature) for f in features), default=0.0)
                if similarity > 0.92:
                    raise ValueError("duplicate")
                native = snap(sprite, kind)
                canvas = training_canvas(native, theme)
            except ValueError as exc:
                rejected[str(n)] = str(exc)
                continue
            features.append(feature)
            name = f"{theme}-{index:03d}"
            path = output / f"{name}.png"
            canvas.save(path)
            if len(rows) < 80:
                paste_tile(sheet, canvas, len(rows))
                destination = rows
            else:
                destination = reserves
            destination.append(
                {
                    "id": name,
                    "file": path.name,
                    "sha256": sha256_file(path),
                    "theme_id": theme,
                    "seed": n,
                    "caption": prompt,
                    "kind": kind,
                    "native_grid": list(GRIDS[kind]),
                    **stats,
                    "max_cosine": similarity,
                }
            )
    finally:
        census = bank_census(generated, rows, rejected, reserves)
        (output / "rejects.json").write_text(json.dumps(census, indent=2))
        sheet.save(output / f"exemplar_contact_{theme}.png")
    evidence = {
        "training_only": True,
        "theme": theme,
        "template_sha256": sha256_file(template(theme)),
        "teacher": teacher.provenance,
        "raw": generated,
        "sprites": rows,
        "reserves": reserves,
        "census": census,
        "rejected": rejected,
    }
    bank = output / "training.json"
    bank.write_text(json.dumps(evidence, indent=2))
    if len(rows) != 80:
        raise ValueError(
            f"{theme}: only {len(rows)}/80 valid exemplars, inspect {bank}"
        )
    return bank


def training_rows(bank):
    """Verify C1 lineage and content without approving candidates for public export."""
    data = json.loads(bank.read_text())
    screen(data)
    theme = data["theme"]
    rows = data["sprites"]
    candidates = rows + data.get("reserves", [])
    model = data["teacher"]["lightning_unet"]
    if (
        data["training_only"] is not True
        or not 80 <= data["raw"] <= 160
        or len(rows) != 80
        or len(candidates) > data["raw"]
        or any(len({r[key] for r in candidates}) != len(candidates) for key in ("sha256", "id", "seed"))
        or data["template_sha256"] != sha256_file(template(theme))
        or model["revision"] != LIGHTNING_REV
        or model["license"] != "CreativeML Open RAIL++-M"
    ):
        raise ValueError("invalid training bank")
    for row in candidates:
        path = (bank.parent / row["file"]).resolve()
        if (
            path.parent != bank.parent.resolve()
            or path.name != row["id"] + ".png"
            or row["theme_id"] != theme
            or not -1 <= row["max_cosine"] <= 0.92
            or row["sha256"] != sha256_file(path)
        ):
            raise ValueError("invalid training sprite")
    return rows
