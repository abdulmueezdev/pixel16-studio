"""Local CPU audit and 20-row contact sheet renderer for Phase 3d SDEdit probe."""

from __future__ import annotations

import argparse
import json
import tarfile
import tempfile
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageOps

THEMES = ("medieval", "darkfantasy")
BG_NEUTRAL = (224, 224, 224)
SHEET_BG = (42, 39, 36)
PANEL = 256
COL_BANNER_H = 28
HEADER_H = 28
PAD = 8
MAX_ROWS_PER_THEME = 10


def _rgb_to_hsv_s(rgb: np.ndarray) -> np.ndarray:
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    mx = np.maximum(np.maximum(r, g), b)
    mn = np.minimum(np.minimum(r, g), b)
    return np.where(mx > 1e-8, (mx - mn) / np.where(mx > 1e-8, mx, 1.0), 0.0)


def _teacher_fg_s_mean(path: Path) -> float:
    with Image.open(path) as im:
        arr = np.asarray(im.convert("RGBA"))
    alpha = arr[..., 3] > 0
    if not alpha.any():
        return 0.0
    rgb = arr[alpha, :3].astype(np.float64) / 255.0
    return float(_rgb_to_hsv_s(rgb).mean())


def _bilinear_panel(path: Path, size: int) -> Image.Image:
    with Image.open(path) as im:
        rgb = im.convert("RGB")
    return ImageOps.pad(rgb, (size, size), method=Image.Resampling.BILINEAR, color=SHEET_BG)


def _nearest_target_panel(path: Path, size: int) -> Image.Image:
    with Image.open(path) as im:
        rgba = im.convert("RGBA")
    bg = Image.new("RGBA", rgba.size, (*BG_NEUTRAL, 255))
    comp = Image.alpha_composite(bg, rgba).convert("RGB")
    if comp.width <= size and comp.height <= size and size % comp.width == 0 and size % comp.height == 0:
        scale = min(size // comp.width, size // comp.height)
        comp = comp.resize((comp.width * scale, comp.height * scale), Image.Resampling.NEAREST)
        return ImageOps.pad(comp, (size, size), method=Image.Resampling.NEAREST, color=BG_NEUTRAL)
    return ImageOps.contain(comp, (size, size), method=Image.Resampling.NEAREST)


def _extract_tar(tar_path: Path, dest: Path) -> list[dict]:
    dest.mkdir(parents=True, exist_ok=True)
    with tarfile.open(tar_path, "r:") as archive:
        archive.extractall(dest, filter="data")
    jsonl = dest / "pairs.jsonl"
    if not jsonl.is_file():
        return []
    return [json.loads(line) for line in jsonl.read_text().splitlines() if line.strip()]


def _stats(values: list[float]) -> dict[str, float | None]:
    if not values:
        return {"min": None, "median": None, "mean": None, "max": None}
    arr = np.asarray(values, dtype=np.float64)
    return {
        "min": round(float(arr.min()), 4),
        "median": round(float(np.median(arr)), 4),
        "mean": round(float(arr.mean()), 4),
        "max": round(float(arr.max()), 4),
    }


def _new_sheet(num_rows: int) -> tuple[Image.Image, ImageDraw.ImageDraw, int]:
    row_w = PANEL * 3 + PAD * 4
    row_h = HEADER_H + PANEL + PAD
    sheet = Image.new("RGB", (row_w, COL_BANNER_H + num_rows * row_h + PAD), SHEET_BG)
    draw = ImageDraw.Draw(sheet)
    draw.text((PAD, 8), "Source (photo)", fill="#e8dfd1")
    draw.text((PAD * 2 + PANEL, 8), "Teacher (SDEdit 0.40 + LoRA 0.45)", fill="#e8dfd1")
    draw.text((PAD * 3 + PANEL * 2, 8), "v1 Target (32x32, 8x nearest)", fill="#e8dfd1")
    return sheet, draw, row_h


def _paste_row(
    sheet: Image.Image,
    draw: ImageDraw.ImageDraw,
    row_idx: int,
    row_h: int,
    label: str,
    fill: str,
    panels: tuple[Image.Image, Image.Image, Image.Image] | None = None,
) -> None:
    y0 = COL_BANNER_H + PAD + row_idx * row_h
    draw.text((PAD, y0 + 6), label, fill=fill)
    if panels is not None:
        src_p, tch_p, tgt_p = panels
        sheet.paste(src_p, (PAD, y0 + HEADER_H))
        sheet.paste(tch_p, (PAD * 2 + PANEL, y0 + HEADER_H))
        sheet.paste(tgt_p, (PAD * 3 + PANEL * 2, y0 + HEADER_H))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("artifacts_dir", type=Path)
    args = parser.parse_args()

    artifacts = args.artifacts_dir
    report_path = artifacts / "report.json"
    if not report_path.is_file():
        raise SystemExit(f"missing {report_path}")
    report = json.loads(report_path.read_text())

    combined_sheet, combined_draw, row_h = _new_sheet(MAX_ROWS_PER_THEME * len(THEMES))
    summary: dict = {
        "artifacts_dir": str(artifacts),
        "phase": report.get("phase"),
        "teacher_path": report.get("teacher_path"),
        "sdedit_strength": report.get("sdedit_strength"),
        "adapter_conditioning_scale": report.get("adapter_conditioning_scale"),
        "lora_adapter_weights": report.get("lora_adapter_weights"),
        "identity_floor": report.get("identity_floor"),
        "themes": {},
        "all_gates_pass": True,
    }

    with tempfile.TemporaryDirectory(prefix="p3d-sdedit-audit-") as tmp:
        tmp_root = Path(tmp)
        combined_row = 0
        for theme in THEMES:
            theme_sheet, theme_draw, _ = _new_sheet(MAX_ROWS_PER_THEME)
            tdata = report.get(theme, {})
            pairs_info = tdata.get("pairs", {})
            attempt_log = tdata.get("attempt_log", [])
            tar_path = artifacts / f"{theme}_probe.tar"
            records = _extract_tar(tar_path, tmp_root / theme) if tar_path.is_file() else []

            accepted_s: list[float] = []
            accepted_cos: list[float] = []
            accepted_ssim: list[float] = []
            pair_rows: list[dict] = []

            for i, rec in enumerate(records[:MAX_ROWS_PER_THEME], start=1):
                audit = rec.get("identity_audit") or {}
                chosen_seed = rec.get("seed")
                chosen_att = next(
                    (a for a in audit.get("attempts", []) if a.get("seed") == chosen_seed),
                    {},
                )
                cos = chosen_att.get("cosine")
                v1_ssim = rec.get("v1_ssim")
                teacher_p = tmp_root / theme / rec["files"]["teacher"]
                source_p = tmp_root / theme / rec["files"]["source"]
                clean_p = tmp_root / theme / rec["files"]["clean"]
                s_mean = _teacher_fg_s_mean(teacher_p)

                if cos is not None:
                    accepted_cos.append(float(cos))
                if v1_ssim is not None:
                    accepted_ssim.append(float(v1_ssim))
                accepted_s.append(s_mean)

                pair_rows.append(
                    {
                        "id": rec["id"],
                        "seed": chosen_seed,
                        "cosine": cos,
                        "teacher_s_mean": round(s_mean, 4),
                        "v1_ssim": v1_ssim,
                        "border_dL": chosen_att.get("border_dL"),
                    }
                )

                cos_str = f"{cos:.3f}" if cos is not None else "n/a"
                ssim_str = f"{v1_ssim:.3f}" if v1_ssim is not None else "n/a"
                label = (
                    f"{theme} #{i:02d} | seed={chosen_seed} | cos={cos_str} | "
                    f"S={s_mean:.3f} | ssim={ssim_str}"
                )
                panels = (
                    _bilinear_panel(source_p, PANEL),
                    _bilinear_panel(teacher_p, PANEL),
                    _nearest_target_panel(clean_p, PANEL),
                )
                _paste_row(theme_sheet, theme_draw, i - 1, row_h, label, "#f0ece4", panels)
                _paste_row(combined_sheet, combined_draw, combined_row, row_h, label, "#f0ece4", panels)
                combined_row += 1

            for missing_i in range(len(records[:MAX_ROWS_PER_THEME]) + 1, MAX_ROWS_PER_THEME + 1):
                label = f"{theme} #{missing_i:02d} | MISSING (NOT ACCEPTED)"
                _paste_row(theme_sheet, theme_draw, missing_i - 1, row_h, label, "#ff9999")
                _paste_row(combined_sheet, combined_draw, combined_row, row_h, label, "#ff9999")
                combined_row += 1

            theme_sheet_path = artifacts / f"probe_contact_sheet_{theme}.png"
            theme_sheet.save(theme_sheet_path)

            all_cos = [float(a["cosine"]) for a in attempt_log if a.get("cosine") is not None]
            all_s = [
                float(a["teacher_hsv_s_mean"])
                for a in attempt_log
                if a.get("teacher_hsv_s_mean") is not None
            ]
            attempts = int(pairs_info.get("attempts", len(attempt_log)))
            accepted = len(records)
            elapsed_s = pairs_info.get("elapsed_seconds")
            eff_s_per_pair = (float(elapsed_s) / accepted) if (elapsed_s is not None and accepted > 0) else None
            mean_s = float(np.mean(accepted_s)) if accepted_s else None

            gate_accept = accepted >= 5
            gate_sat = (mean_s is not None) and (mean_s >= 0.30)
            theme_pass = gate_accept and gate_sat
            summary["all_gates_pass"] = summary["all_gates_pass"] and theme_pass

            reject_breakdown: dict[str, int] = {}
            for a in attempt_log:
                if a.get("status") == "identity_rejected":
                    key = str(a.get("error") or "identity_rejected")
                    reject_breakdown[key] = reject_breakdown.get(key, 0) + 1

            theme_summary = {
                "accepted": accepted,
                "attempts": attempts,
                "acceptance_rate": round(accepted / attempts, 4) if attempts else 0.0,
                "stop_reason": pairs_info.get("stop_reason"),
                "elapsed_seconds": elapsed_s,
                "effective_s_per_accepted_pair": round(eff_s_per_pair, 2) if eff_s_per_pair is not None else None,
                "teacher_hsv_s_mean": round(mean_s, 4) if mean_s is not None else None,
                "teacher_hsv_s_all_attempts": _stats(all_s),
                "cosine_accepted": _stats(accepted_cos),
                "cosine_all_attempts": _stats(all_cos),
                "v1_ssim_mean": round(float(np.mean(accepted_ssim)), 4) if accepted_ssim else None,
                "rejected_census": pairs_info.get("rejected", {}),
                "attempt_reject_breakdown": reject_breakdown,
                "gates": {
                    "accepted_ge_5": gate_accept,
                    "teacher_s_mean_ge_0_30": gate_sat,
                },
                "theme_pass": theme_pass,
                "contact_sheet": str(theme_sheet_path),
                "pairs": pair_rows,
            }
            summary["themes"][theme] = theme_summary

            print(f"\n### {theme} [{'PASS' if theme_pass else 'FAIL'}]")
            print(
                f"  accepted={accepted}/{MAX_ROWS_PER_THEME} (attempts={attempts}, "
                f"rate={theme_summary['acceptance_rate'] * 100:.1f}%, stop={theme_summary['stop_reason']})"
                f" -> GATE >=5/10: {'PASS' if gate_accept else 'FAIL'}"
            )
            print(
                f"  teacher_hsv_s_mean={theme_summary['teacher_hsv_s_mean']} "
                f"(all_attempts={theme_summary['teacher_hsv_s_all_attempts']})"
                f" -> GATE >=0.30: {'PASS' if gate_sat else 'FAIL'}"
            )
            print(f"  cosine_accepted={theme_summary['cosine_accepted']}")
            print(f"  cosine_all_attempts={theme_summary['cosine_all_attempts']}")
            print(f"  v1_ssim_mean={theme_summary['v1_ssim_mean']}")
            print(
                f"  elapsed={elapsed_s}s | effective_s_per_accepted_pair={theme_summary['effective_s_per_accepted_pair']}s"
            )
            print(f"  rejected_census={theme_summary['rejected_census']}")
            print(f"  attempt_reject_breakdown={reject_breakdown}")

    sheet_path = artifacts / "probe_contact_sheet.png"
    combined_sheet.save(sheet_path)
    out_json = artifacts / "probe_audit.json"
    out_json.write_text(json.dumps(summary, indent=2))
    print(f"\nSaved 20-row contact sheet -> {sheet_path} ({combined_sheet.width}x{combined_sheet.height})")
    print(f"Saved probe audit          -> {out_json}")
    print(f"NUMERIC GATES: {'PASS' if summary['all_gates_pass'] else 'FAIL'} (visual inspection pending)")


if __name__ == "__main__":
    main()
