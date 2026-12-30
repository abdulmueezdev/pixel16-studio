"""Analyze Phase 3c-DIAGNOSTIC artifacts: per-theme sheets, histograms, structural failures, R3 parity."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageOps

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from work.c1.candidate_sheet import render as render_candidate_sheet

THEMES = ("medieval", "darkfantasy")
BG_TILE = "#b1bac3"
BG_DARK = "#111a24"
PANEL_BG = "#202d3a"
GOOD = "#62dfaa"
BAD = "#ff9086"
MUTED = "#adc0d0"
HIST_SPECS = (
    ("cosine", "cos (DINOv2 head)", (0.0, 1.0), 10, 0.72),
    ("skin_dL", "skin_dL (|ΔL|)", (0.0, 0.35), 14, 0.08),
    ("hair_dL", "hair_dL (|ΔL|)", (0.0, 0.65), 13, 0.08),
)


def _stats(values: list[float]) -> dict:
    if not values:
        return {"n": 0, "min": None, "p25": None, "median": None, "p75": None, "max": None}
    arr = np.asarray(values, dtype=np.float64)
    return {
        "n": int(arr.size),
        "min": round(float(arr.min()), 4),
        "p25": round(float(np.percentile(arr, 25)), 4),
        "median": round(float(np.median(arr)), 4),
        "p75": round(float(np.percentile(arr, 75)), 4),
        "max": round(float(arr.max()), 4),
    }


def _histogram_bins(values: list[float], rng: tuple[float, float], bins: int) -> tuple[list[int], list[float], list[str]]:
    arr = np.asarray(values, dtype=np.float64)
    counts, edges = np.histogram(arr, bins=bins, range=rng)
    max_c = int(counts.max()) if counts.size else 1
    ascii_lines: list[str] = []
    for count, lo, hi in zip(counts.tolist(), edges[:-1].tolist(), edges[1:].tolist(), strict=True):
        bar = "#" * round((count / max_c) * 16) if (max_c > 0 and count > 0) else ""
        ascii_lines.append(f"  [{lo:.2f}, {hi:.2f}): {count:2d} {bar}")
    return counts.tolist(), [round(float(e), 4) for e in edges], ascii_lines


def _render_theme_sheets(debug_root: Path, artifacts: Path) -> dict[str, str]:
    paths: dict[str, str] = {}
    for theme in THEMES:
        theme_dir = debug_root / theme
        if not theme_dir.is_dir():
            continue
        shim = artifacts / f"_tmp_sheet_{theme}"
        shim.mkdir(parents=True, exist_ok=True)
        link = shim / theme
        if link.exists() or link.is_symlink():
            link.unlink()
        link.symlink_to(theme_dir.resolve())
        out_path = artifacts / f"CANDIDATE_{theme}_NOT_FOR_TRAINING.png"
        try:
            count = render_candidate_sheet(shim, out_path)
            print(f"[sheet] {theme}: {count} attempts -> {out_path}")
            paths[theme] = str(out_path)
        finally:
            if link.is_symlink():
                link.unlink()
            shim.rmdir()
    return paths


def _render_histograms(theme_metrics: dict[str, dict[str, list[float]]], out_path: Path) -> dict:
    fig, axes = plt.subplots(2, 3, figsize=(15, 8.2), facecolor="#111a24")
    hist_data: dict[str, dict] = {}
    for row_idx, theme in enumerate(THEMES):
        hist_data[theme] = {}
        for col_idx, (key, xlabel, rng, bins, ref_val) in enumerate(HIST_SPECS):
            ax = axes[row_idx, col_idx]
            vals = theme_metrics[theme][key]
            counts, edges, ascii_lines = _histogram_bins(vals, rng, bins)
            st = _stats(vals)
            hist_data[theme][key] = {
                "stats": st,
                "range": list(rng),
                "bins": bins,
                "counts": counts,
                "edges": edges,
                "current_gate_ref": ref_val,
                "ascii": ascii_lines,
            }
            ax.set_facecolor("#202d3a")
            ax.hist(
                vals,
                bins=edges,
                color="#5aa9e6" if theme == "medieval" else "#b388eb",
                edgecolor="#111a24",
                linewidth=0.8,
                alpha=0.92,
            )
            ax.axvline(ref_val, color="#ff9086", linestyle="--", linewidth=1.6, label=f"current gate ({ref_val:.2f})")
            for edge_left, edge_right, cnt in zip(edges[:-1], edges[1:], counts, strict=True):
                if cnt > 0:
                    ax.text(
                        (edge_left + edge_right) / 2,
                        cnt + 0.08,
                        str(cnt),
                        ha="center",
                        va="bottom",
                        color="white",
                        fontsize=8,
                    )
            ax.set_title(f"{theme} — {key} (n={st['n']})", color="white", fontsize=11, pad=8)
            ax.set_xlabel(xlabel, color="#adc0d0", fontsize=9)
            ax.set_ylabel("attempts", color="#adc0d0", fontsize=9)
            ax.set_xlim(rng)
            ymax = max(counts, default=1) + 1.2
            ax.set_ylim(0, ymax)
            ax.tick_params(colors="#adc0d0", labelsize=8)
            for spine in ax.spines.values():
                spine.set_color("#3d5166")
            if st["n"] > 0:
                summary_txt = (
                    f"min={st['min']:.3f} p25={st['p25']:.3f}\n"
                    f"med={st['median']:.3f} p75={st['p75']:.3f} max={st['max']:.3f}"
                )
                ax.text(
                    0.97,
                    0.82,
                    summary_txt,
                    transform=ax.transAxes,
                    ha="right",
                    va="top",
                    color="#eef3f8",
                    fontsize=7.5,
                    family="monospace",
                    bbox={"boxstyle": "round,pad=0.3", "facecolor": "#111a24", "edgecolor": "#3d5166", "alpha": 0.85},
                )
            ax.legend(loc="upper right", fontsize=7.5, facecolor="#111a24", edgecolor="#3d5166", labelcolor="#ff9086")
            ax.grid(axis="y", color="#314458", linewidth=0.5, alpha=0.6)

    fig.suptitle(
        "Phase 3c-DIAGNOSTIC — Candidate Metric Distributions (NOT_FOR_TRAINING, 15 attempts/theme)",
        color="white",
        fontsize=13,
        y=0.98,
    )
    fig.tight_layout(rect=(0, 0, 1, 0.94))
    fig.savefig(out_path, dpi=140, facecolor=fig.get_facecolor())
    plt.close(fig)
    print(f"[hist] saved {out_path}")
    return hist_data


def _paste_fit(canvas: Image.Image, path: Path | None, x: int, y: int, size: int, missing_label: str) -> None:
    canvas.paste(BG_TILE if (path and path.is_file()) else "#2b3947", (x, y, x + size, y + size))
    if path is not None and path.is_file():
        with Image.open(path) as im:
            rgba = im.convert("RGBA")
        tile = ImageOps.pad(rgba, (size, size), method=Image.Resampling.NEAREST)
        canvas.paste(tile, (x, y), tile)
    else:
        draw = ImageDraw.Draw(canvas)
        draw.font = ImageFont.load_default(size=14)
        draw.text((x + 14, y + size // 2 - 8), missing_label, fill=MUTED)


def _img_size(path: Path | None) -> list[int] | None:
    if path is None or not path.is_file():
        return None
    with Image.open(path) as im:
        return [im.width, im.height]


def _render_structural_failures(failures: list[dict], out_path: Path) -> None:
    size = 240
    header_h = 54
    row_h = 34 + size + 14
    width = 24 + (size + 16) * 3 + 280
    height = header_h + max(1, len(failures)) * row_h + 16
    canvas = Image.new("RGB", (width, height), BG_DARK)
    draw = ImageDraw.Draw(canvas)
    title_font = ImageFont.load_default(size=16)
    body_font = ImageFont.load_default(size=14)
    draw.font = title_font
    draw.text(
        (20, 16),
        f"STRUCTURAL FAILURES / NOT_FOR_TRAINING ({len(failures)} attempts)  |  source  /  raw render (.raw.png)  /  cutout (.png)",
        fill="white",
    )
    if not failures:
        draw.font = body_font
        draw.text((20, header_h + 24), "No structural failures recorded.", fill=GOOD)
        canvas.save(out_path)
        return

    for idx, item in enumerate(failures):
        y0 = header_h + idx * row_h
        canvas.paste(PANEL_BG, (0, y0, width, y0 + row_h - 6))
        canvas.paste(BAD, (0, y0, 6, y0 + row_h - 6))
        draw.font = body_font
        head_txt = (
            f"{item['theme']}  attempt {item['attempt']}  |  seed={item['seed']}  |  "
            f"stage={item['stage']}  |  error={item['error']}"
        )
        draw.text((20, y0 + 8), head_txt, fill=BAD)
        src_p = Path(item["source_path"]) if item["source_path"] else None
        raw_p = Path(item["raw_path"]) if item["raw_path"] else None
        cut_p = Path(item["cutout_path"]) if item["cutout_path"] else None
        _paste_fit(canvas, src_p, 20, y0 + 32, size, "no source.png")
        _paste_fit(canvas, raw_p, 20 + size + 16, y0 + 32, size, "no .raw.png")
        _paste_fit(canvas, cut_p, 20 + (size + 16) * 2, y0 + 32, size, "no cutout .png")
        info_x = 20 + (size + 16) * 3 + 8
        info_lines = [
            f"source: {item['source_size']}",
            f"raw:    {item['raw_size']}",
            f"cutout: {item['cutout_size']}",
            f"pair_reason: {item['pair_reason']}",
        ]
        draw.text((info_x, y0 + 54), "\n".join(info_lines), fill="white", spacing=8)

    canvas.save(out_path)
    print(f"[structural] {len(failures)} failures -> {out_path}")


def _check_r3_parity(diag_report: dict, r3_report: dict) -> dict:
    parity: dict[str, dict] = {}
    for theme in THEMES:
        d_log = diag_report.get(theme, {}).get("attempt_log", [])
        r_log = r3_report.get(theme, {}).get("attempt_log", [])[: len(d_log)]
        seed_match = [a.get("seed") for a in d_log] == [a.get("seed") for a in r_log]
        err_match = [a.get("error") for a in d_log] == [a.get("error") for a in r_log]
        max_dcos = 0.0
        max_dskin = 0.0
        max_dhair = 0.0
        mismatches = []
        for da, ra in zip(d_log, r_log, strict=True):
            if da.get("seed") != ra.get("seed") or da.get("error") != ra.get("error"):
                mismatches.append(
                    {
                        "attempt": da.get("attempt"),
                        "diag_seed": da.get("seed"),
                        "r3_seed": ra.get("seed"),
                        "diag_err": da.get("error"),
                        "r3_err": ra.get("error"),
                    }
                )
            if da.get("cosine") is not None and ra.get("cosine") is not None:
                max_dcos = max(max_dcos, abs(float(da["cosine"]) - float(ra["cosine"])))
            if da.get("median_dL") and ra.get("median_dL"):
                max_dskin = max(max_dskin, abs(float(da["median_dL"]["skin"]) - float(ra["median_dL"]["skin"])))
                max_dhair = max(max_dhair, abs(float(da["median_dL"]["hair"]) - float(ra["median_dL"]["hair"])))
        parity[theme] = {
            "compared_attempts": len(d_log),
            "r3_total_attempts": len(r3_report.get(theme, {}).get("attempt_log", [])),
            "seed_sequence_exact_match": seed_match,
            "error_sequence_exact_match": err_match,
            "max_abs_delta_cos": max_dcos,
            "max_abs_delta_skin_dL": max_dskin,
            "max_abs_delta_hair_dL": max_dhair,
            "mismatches": mismatches,
        }
    return parity


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("artifacts_dir", type=Path)
    parser.add_argument("r3_report", type=Path)
    args = parser.parse_args()

    artifacts = args.artifacts_dir
    debug_root = artifacts / "NOT_FOR_TRAINING"
    diag_report = json.loads((artifacts / "report.json").read_text())
    r3_report = json.loads(args.r3_report.read_text())

    sheet_paths = _render_theme_sheets(debug_root, artifacts)

    theme_metrics: dict[str, dict[str, list[float]]] = {
        t: {"cosine": [], "skin_dL": [], "hair_dL": [], "border_dL": [], "purge_fraction": []} for t in THEMES
    }
    structural_failures: list[dict] = []
    attempt_counts: dict[str, int] = {}

    for theme in THEMES:
        theme_dir = debug_root / theme
        folders = sorted(p for p in theme_dir.iterdir() if p.is_dir())
        attempt_counts[theme] = len(folders)
        for folder in folders:
            decision_p = folder / "decision.json"
            decision = json.loads(decision_p.read_text()) if decision_p.is_file() else {}
            records = [
                (p, json.loads(p.read_text()))
                for p in sorted(folder.iterdir())
                if p.name.endswith(".json") and p.name != "decision.json"
            ]
            for path, rec in records:
                if "error" in rec:
                    stem = path.name[:-5]
                    src_p = folder / "source.png"
                    raw_p = folder / f"{stem}.raw.png"
                    cut_p = folder / f"{stem}.png"
                    structural_failures.append(
                        {
                            "theme": theme,
                            "attempt": folder.name,
                            "seed": rec.get("seed"),
                            "stage": rec.get("stage"),
                            "error": rec.get("error"),
                            "pair_reason": decision.get("reason"),
                            "source_path": str(src_p) if src_p.is_file() else None,
                            "raw_path": str(raw_p) if raw_p.is_file() else None,
                            "cutout_path": str(cut_p) if cut_p.is_file() else None,
                            "source_size": _img_size(src_p),
                            "raw_size": _img_size(raw_p),
                            "cutout_size": _img_size(cut_p),
                        }
                    )
                elif "cosine" in rec:
                    theme_metrics[theme]["cosine"].append(float(rec["cosine"]))
                    theme_metrics[theme]["skin_dL"].append(float(rec["median_dL"]["skin"]))
                    theme_metrics[theme]["hair_dL"].append(float(rec["median_dL"]["hair"]))
                    theme_metrics[theme]["border_dL"].append(float(rec["border_dL"]))
                    theme_metrics[theme]["purge_fraction"].append(float(rec["purge_fraction"]))

    hist_path = artifacts / "HISTOGRAMS_NOT_FOR_TRAINING.png"
    hist_data = _render_histograms(theme_metrics, hist_path)

    struct_path = artifacts / "STRUCTURAL_FAILURES_NOT_FOR_TRAINING.png"
    _render_structural_failures(structural_failures, struct_path)

    parity = _check_r3_parity(diag_report, r3_report)

    extra_stats = {
        theme: {
            "border_dL": _stats(theme_metrics[theme]["border_dL"]),
            "purge_fraction": _stats(theme_metrics[theme]["purge_fraction"]),
        }
        for theme in THEMES
    }

    summary = {
        "artifacts_dir": str(artifacts),
        "r3_report": str(args.r3_report),
        "attempt_counts": attempt_counts,
        "outputs": {
            "combined_sheet": str(artifacts / "CANDIDATE_NOT_FOR_TRAINING.png"),
            "theme_sheets": sheet_paths,
            "histograms_png": str(hist_path),
            "structural_failures_png": str(struct_path),
        },
        "r3_parity": parity,
        "histograms": hist_data,
        "extra_stats": extra_stats,
        "structural_failures": structural_failures,
    }
    summary_path = artifacts / "diagnostic_summary.json"
    summary_path.write_text(json.dumps(summary, indent=2))
    print(f"[summary] wrote {summary_path}")

    print("\n=== R3 PARITY ===")
    print(json.dumps(parity, indent=2))
    print("\n=== HISTOGRAMS ===")
    for theme in THEMES:
        print(f"\n[{theme}]")
        for key, _, _, _, ref in HIST_SPECS:
            item = hist_data[theme][key]
            print(f" {key} (n={item['stats']['n']}, current gate={ref:.2f}): {item['stats']}")
            print("\n".join(item["ascii"]))
    print("\n=== EXTRA STATS ===")
    print(json.dumps(extra_stats, indent=2))
    print(f"\n=== STRUCTURAL FAILURES ({len(structural_failures)}) ===")
    for item in structural_failures:
        print(
            f"  {item['theme']} att={item['attempt']} seed={item['seed']} stage={item['stage']} "
            f"err={item['error']} raw={item['raw_path']} raw_size={item['raw_size']} "
            f"cutout={item['cutout_path']} cutout_size={item['cutout_size']}"
        )


if __name__ == "__main__":
    main()
