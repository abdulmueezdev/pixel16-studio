"""Local CPU audit helper for Phase 3a C1 full exemplar banks.

Read-only against bank.tar/training.json. Writes labeled inspection sheets
and JSON summaries only under <artifacts_dir>/_inspect/.
"""

import argparse
import json
import tempfile
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageOps
from scipy import ndimage

from engine.color import oklab
from ml.stage_colab import extract_data
from ml.themes.exemplars import training_rows

RUN7_DIR = Path("../pixel16-gpu/work/c1/artifacts/pixel16-c1-20261229-180921")
R2_DIR = Path("work/c1/retrain_pilot_r2")
THEMES = ("medieval", "darkfantasy")
BG = (224, 224, 224)


def _rgb_to_hsv(rgb: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    mx = np.maximum(np.maximum(r, g), b)
    mn = np.minimum(np.minimum(r, g), b)
    df = mx - mn
    h = np.zeros_like(mx)
    nz = df > 1e-8
    mr = nz & (mx == r)
    mg = nz & (mx == g) & ~mr
    mb = nz & ~mr & ~mg
    h[mr] = 60.0 * (((g[mr] - b[mr]) / df[mr]) % 6.0)
    h[mg] = 60.0 * (((b[mg] - r[mg]) / df[mg]) + 2.0)
    h[mb] = 60.0 * (((r[mb] - g[mb]) / df[mb]) + 4.0)
    s = np.where(mx > 1e-8, df / np.where(mx > 1e-8, mx, 1.0), 0.0)
    return h, s, mx


def _tile_metrics(canvas_path: Path) -> dict:
    arr = np.asarray(Image.open(canvas_path).convert("RGB"))
    fg_mask = ~((arr[..., 0] == BG[0]) & (arr[..., 1] == BG[1]) & (arr[..., 2] == BG[2]))
    if not fg_mask.any():
        return {
            "s_mean": 0.0,
            "s25": 0.0,
            "s40": 0.0,
            "c_mean": 0.0,
            "neutral": 1.0,
            "plum": 0.0,
            "olive": 0.0,
            "olive_strict": 0.0,
            "holes": 0,
            "specks": 0,
            "tiny_px": 0,
            "border_touch": 0,
            "upper_w_ratio": 0.0,
            "fullness": 0.0,
        }
    fg = arr[fg_mask].astype(np.float64) / 255.0
    h, s, v = _rgb_to_hsv(fg)
    lab = oklab(fg)
    c = np.hypot(lab[:, 1], lab[:, 2])
    olive = (h >= 35.0) & (h <= 100.0) & (s >= 0.25)
    olive_strict = (h >= 55.0) & (h <= 100.0) & (s >= 0.25) & (v <= 0.75)
    plum = (h >= 270.0) & (h <= 340.0) & (s >= 0.25)

    # Heuristic defect cues for visual triage (never replace visual inspection).
    filled = ndimage.binary_fill_holes(fg_mask)
    holes = int((filled & ~fg_mask).sum())
    labels, count = ndimage.label(fg_mask, np.ones((3, 3)))
    sizes = np.bincount(labels.ravel())[1:] if count else np.array([], dtype=int)
    total_px = int(sizes.sum())
    specks = max(0, count - 1)
    tiny_px = int(sizes[sizes < 0.01 * total_px].sum()) if count > 1 else 0

    ys, xs = np.nonzero(fg_mask)
    y0, y1, x0, x1 = int(ys.min()), int(ys.max()), int(xs.min()), int(xs.max())
    bh = max(1, y1 - y0 + 1)
    upper = fg_mask[y0 : y0 + max(1, int(0.35 * bh)), x0 : x1 + 1]
    upper_cols = np.nonzero(upper.any(axis=0))[0]
    upper_w_ratio = float((upper_cols[-1] - upper_cols[0] + 1) / bh) if upper_cols.size else 0.0
    fullness = float(fg_mask[y0 : y1 + 1, x0 : x1 + 1].mean())
    border_touch = int(
        fg_mask[0].sum() + fg_mask[-1].sum() + fg_mask[:, 0].sum() + fg_mask[:, -1].sum()
    )

    return {
        "s_mean": float(s.mean()),
        "s25": float((s >= 0.25).mean()),
        "s40": float((s >= 0.40).mean()),
        "c_mean": float(c.mean()),
        "neutral": float((s < 0.25).mean()),
        "plum": float(plum.mean()),
        "olive": float(olive.mean()),
        "olive_strict": float(olive_strict.mean()),
        "holes": holes,
        "specks": specks,
        "tiny_px": tiny_px,
        "border_touch": border_touch,
        "upper_w_ratio": upper_w_ratio,
        "fullness": fullness,
    }


def _aggregate(per_tile: list[dict]) -> dict:
    keys = ("s_mean", "s25", "s40", "c_mean", "neutral", "plum", "olive", "olive_strict")
    return {k: float(np.mean([row[k] for row in per_tile])) for k in keys}


def _load_source_tiles(path: Path, is_tar: bool, manifest_name: str, temp_dir: Path) -> tuple[dict, Path]:
    if is_tar:
        extract_data(str(path), str(temp_dir))
        data = json.loads((temp_dir / manifest_name).read_text())
        return data, temp_dir
    data = json.loads((path / manifest_name).read_text())
    return data, path


def _render_grid(
    entries: list[tuple[str, Path, dict, str]],
    out_path: Path,
    cols: int = 5,
    tile_size: int = 320,
) -> None:
    if not entries:
        return
    rows = (len(entries) + cols - 1) // cols
    pad = 8
    header_h = 28
    cell_w = tile_size + pad
    cell_h = tile_size + header_h + pad
    sheet = Image.new("RGB", (cols * cell_w + pad, rows * cell_h + pad), "#2a2724")
    draw = ImageDraw.Draw(sheet)
    for i, (label, img_path, metrics, cues) in enumerate(entries):
        r, c = divmod(i, cols)
        x = pad + c * cell_w
        y = pad + r * cell_h
        color = "#d6e8b8" if metrics["olive"] >= 0.05 else "#f0ece4"
        if cues:
            color = "#ffd099"
        draw.text((x + 2, y + 4), f"{label} {cues}".strip(), fill=color)
        with Image.open(img_path) as im:
            tile = ImageOps.pad(im.convert("RGB"), (tile_size, tile_size), method=Image.Resampling.NEAREST)
        sheet.paste(tile, (x, y + header_h))
    sheet.save(out_path)


def _cues(m: dict, kind: str) -> str:
    tags = []
    if m["holes"] >= 150:
        tags.append(f"H{m['holes']}")
    if m["specks"] > 0:
        tags.append(f"S{m['specks']}")
    if kind == "body" and m["upper_w_ratio"] >= 0.50:
        tags.append("W")
    if m["fullness"] >= 0.72:
        tags.append("F")
    if m["border_touch"] > 0:
        tags.append("E")
    return f"[{' '.join(tags)}]" if tags else ""


def _fmt_pct(val: float) -> str:
    return f"{val * 100:.1f}%"


def _print_table(theme: str, col_r7: dict, col_r2: dict, col_p3a: dict) -> None:
    print(f"\n### {theme} (B37 3-column per-sprite fg mean excl #E0E0E0)")
    print("| Metric | Run 7 | R2 Pilot | Phase 3a |")
    print("| --- | ---: | ---: | ---: |")
    print(f"| HSV S mean | {col_r7['s_mean']:.3f} | {col_r2['s_mean']:.3f} | {col_p3a['s_mean']:.3f} |")
    print(f"| S >= 0.25 | {_fmt_pct(col_r7['s25'])} | {_fmt_pct(col_r2['s25'])} | {_fmt_pct(col_p3a['s25'])} |")
    print(f"| S >= 0.40 | {_fmt_pct(col_r7['s40'])} | {_fmt_pct(col_r2['s40'])} | {_fmt_pct(col_p3a['s40'])} |")
    print(f"| Oklab C mean | {col_r7['c_mean']:.3f} | {col_r2['c_mean']:.3f} | {col_p3a['c_mean']:.3f} |")
    print(f"| Neutral (S<0.25) | {_fmt_pct(col_r7['neutral'])} | {_fmt_pct(col_r2['neutral'])} | {_fmt_pct(col_p3a['neutral'])} |")
    print(f"| Plum (270-340, S>=0.25) | {_fmt_pct(col_r7['plum'])} | {_fmt_pct(col_r2['plum'])} | {_fmt_pct(col_p3a['plum'])} |")
    print(f"| Olive A20 (35-100, S>=0.25) | {_fmt_pct(col_r7['olive'])} | {_fmt_pct(col_r2['olive'])} | {_fmt_pct(col_p3a['olive'])} |")
    print(f"| Olive strict (55-100, V<=0.75) | {_fmt_pct(col_r7['olive_strict'])} | {_fmt_pct(col_r2['olive_strict'])} | {_fmt_pct(col_p3a['olive_strict'])} |")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("artifacts_dir", type=Path)
    parser.add_argument("--post-swap", action="store_true")
    args = parser.parse_args()

    artifacts = args.artifacts_dir
    inspect_dir = artifacts / "_inspect"
    inspect_dir.mkdir(parents=True, exist_ok=True)
    summary_name = "audit_summary_post_swap.json" if args.post_swap else "audit_summary.json"
    pre_swap_path = inspect_dir / "audit_summary.json"
    pre_swap = json.loads(pre_swap_path.read_text()) if args.post_swap and pre_swap_path.is_file() else {}

    summary: dict = {"artifacts_dir": str(artifacts), "post_swap": args.post_swap, "themes": {}}

    for theme in THEMES:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            r7_data, r7_root = _load_source_tiles(
                RUN7_DIR / theme / "bank.tar", True, "training.json", tmp_path / "r7"
            )
            r2_data, r2_root = _load_source_tiles(
                R2_DIR / theme, False, "manifest.json", tmp_path / "r2"
            )
            p3a_data, p3a_root = _load_source_tiles(
                artifacts / theme / "bank.tar", True, "training.json", tmp_path / "p3a"
            )
            # Fail closed on bank integrity.
            training_rows(p3a_root / "training.json")

            r7_metrics = [_tile_metrics(r7_root / r["file"]) for r in r7_data["sprites"]]
            r2_metrics = [_tile_metrics(r2_root / r["file"]) for r in r2_data["sprites"]]
            p3a_rows = p3a_data["sprites"]
            p3a_reserves = p3a_data.get("reserves", [])
            p3a_metrics = [_tile_metrics(p3a_root / r["file"]) for r in p3a_rows]
            res_metrics = [_tile_metrics(p3a_root / r["file"]) for r in p3a_reserves]

            agg_r7 = _aggregate(r7_metrics)
            agg_r2 = _aggregate(r2_metrics)
            agg_p3a = _aggregate(p3a_metrics)
            _print_table(theme, agg_r7, agg_r2, agg_p3a)

            if theme == "medieval":
                idx_mod5 = []
                idx_other = []
                for row, m in zip(p3a_rows, p3a_metrics, strict=True):
                    raw_idx = int(row["id"].split("-")[-1])
                    (idx_mod5 if raw_idx % 5 == 0 else idx_other).append(m["olive"])
                target_ok = agg_p3a["olive"] >= 0.05
                print(
                    f"  Medieval olive breakdown (A20 H[35-100]): overall={_fmt_pct(agg_p3a['olive'])} "
                    f"(target >=5.0%: {'PASS' if target_ok else 'FAIL'}) | "
                    f"idx%5==0 (n={len(idx_mod5)}) mean={_fmt_pct(float(np.mean(idx_mod5)) if idx_mod5 else 0.0)} | "
                    f"other (n={len(idx_other)}) mean={_fmt_pct(float(np.mean(idx_other)) if idx_other else 0.0)} | "
                    f"tiles>=1%={sum(m['olive'] >= 0.01 for m in p3a_metrics)}/80 "
                    f"tiles>=5%={sum(m['olive'] >= 0.05 for m in p3a_metrics)}/80 "
                    f"tiles>=10%={sum(m['olive'] >= 0.10 for m in p3a_metrics)}/80"
                )

            tile_records = []
            grid_entries = []
            for slot, (row, m) in enumerate(zip(p3a_rows, p3a_metrics, strict=True)):
                r_num, c_num = divmod(slot, 10)
                coord = f"r{r_num + 1}c{c_num + 1}"
                kind = row.get("kind", "?")
                cues = _cues(m, kind)
                label = f"{coord} | {row['id']} | {kind} | o{m['olive']*100:.0f}%"
                grid_entries.append((label, p3a_root / row["file"], m, cues))
                tile_records.append(
                    {
                        "coord": coord,
                        "id": row["id"],
                        "seed": row["seed"],
                        "kind": kind,
                        "olive_pct": round(m["olive"] * 100, 2),
                        "olive_strict_pct": round(m["olive_strict"] * 100, 2),
                        "holes": m["holes"],
                        "specks": m["specks"],
                        "tiny_px": m["tiny_px"],
                        "border_touch": m["border_touch"],
                        "upper_w_ratio": round(m["upper_w_ratio"], 3),
                        "fullness": round(m["fullness"], 3),
                        "cues": cues,
                    }
                )

            for page in range(4):
                chunk = grid_entries[page * 20 : (page + 1) * 20]
                suffix = "_post" if args.post_swap else ""
                _render_grid(chunk, inspect_dir / f"{theme}_grid_{page + 1}{suffix}.png")

            res_entries = []
            for i, (row, m) in enumerate(zip(p3a_reserves, res_metrics, strict=True)):
                kind = row.get("kind", "?")
                cues = _cues(m, kind)
                label = f"res{i + 1:02d} | {row['id']} | {kind} | o{m['olive']*100:.0f}%"
                res_entries.append((label, p3a_root / row["file"], m, cues))
            for page in range((len(res_entries) + 19) // 20):
                chunk = res_entries[page * 20 : (page + 1) * 20]
                suffix = "_post" if args.post_swap else ""
                _render_grid(chunk, inspect_dir / f"{theme}_reserves_{page + 1}{suffix}.png")

            if args.post_swap and theme in pre_swap.get("themes", {}):
                old_tiles = pre_swap["themes"][theme]["tiles"]
                swapped_entries = []
                for old, new, m, row in zip(old_tiles, tile_records, p3a_metrics, p3a_rows, strict=True):
                    if old["id"] != new["id"]:
                        cues = _cues(m, new["kind"])
                        label = f"{new['coord']} | {old['id']}->{new['id']} | {new['kind']} | o{m['olive']*100:.0f}%"
                        swapped_entries.append((label, p3a_root / row["file"], m, cues))
                if swapped_entries:
                    _render_grid(swapped_entries, inspect_dir / f"{theme}_swapped.png")
                    print(f"  Rendered {len(swapped_entries)} swapped tiles -> {inspect_dir / f'{theme}_swapped.png'}")

            flagged_cues = [t for t in tile_records if t["cues"]]
            print(
                f"  Heuristic cue hits: {len(flagged_cues)}/80 "
                f"(reserves={len(p3a_reserves)}, census={p3a_data.get('census', {})})"
            )
            summary["themes"][theme] = {
                "run7": agg_r7,
                "r2": agg_r2,
                "phase3a": agg_p3a,
                "census": p3a_data.get("census", {}),
                "reserves_count": len(p3a_reserves),
                "tiles": tile_records,
                "reserves": [
                    {
                        "id": r["id"],
                        "seed": r["seed"],
                        "kind": r.get("kind", "?"),
                        "olive_pct": round(m["olive"] * 100, 2),
                        "holes": m["holes"],
                        "specks": m["specks"],
                        "cues": _cues(m, r.get("kind", "?")),
                    }
                    for r, m in zip(p3a_reserves, res_metrics, strict=True)
                ],
            }

    out_json = inspect_dir / summary_name
    out_json.write_text(json.dumps(summary, indent=2))
    print(f"\nSaved audit summary -> {out_json}")


if __name__ == "__main__":
    main()
