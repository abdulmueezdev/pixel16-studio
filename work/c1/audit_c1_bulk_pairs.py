"""Local CPU audit, C2-readiness check, and contact sheet renderer for C1 bulk pairs."""

from __future__ import annotations

import argparse
import io
import json
import sys
import tarfile
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw, ImageOps

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from ml.c2_pairs import prepare as prepare_c2_pairs
from ml.teachers import sha256_file
from work.c1.c1_bulk_pairs_remote import summarize_tar

THEMES = ("medieval", "darkfantasy")
BG_NEUTRAL = (224, 224, 224)
SHEET_BG = (42, 39, 36)
PANEL = 256
COL_BANNER_H = 28
HEADER_H = 28
PAD = 8
SAMPLES_PER_THEME = 10


def _bilinear_panel(blob: bytes, size: int) -> Image.Image:
    with Image.open(io.BytesIO(blob)) as im:
        rgb = im.convert("RGB")
    return ImageOps.pad(rgb, (size, size), method=Image.Resampling.BILINEAR, color=SHEET_BG)


def _nearest_target_panel(blob: bytes, size: int) -> Image.Image:
    with Image.open(io.BytesIO(blob)) as im:
        rgba = im.convert("RGBA")
    bg = Image.new("RGBA", rgba.size, (*BG_NEUTRAL, 255))
    comp = Image.alpha_composite(bg, rgba).convert("RGB")
    if comp.width <= size and comp.height <= size and size % comp.width == 0 and size % comp.height == 0:
        scale = min(size // comp.width, size // comp.height)
        comp = comp.resize((comp.width * scale, comp.height * scale), Image.Resampling.NEAREST)
        return ImageOps.pad(comp, (size, size), method=Image.Resampling.NEAREST, color=BG_NEUTRAL)
    return ImageOps.contain(comp, (size, size), method=Image.Resampling.NEAREST)


def _even_indices(total: int, count: int) -> list[int]:
    if total <= count:
        return list(range(total))
    return sorted({round(i * (total - 1) / (count - 1)) for i in range(count)})


def _render_sample_sheet(tar_by_theme: dict[str, Path], out_path: Path) -> int:
    rows_to_draw: list[tuple[str, tuple[Image.Image, Image.Image, Image.Image]]] = []
    for theme in THEMES:
        tp = tar_by_theme.get(theme)
        if tp is None or not tp.is_file():
            continue
        with tarfile.open(tp, "r:") as tf:
            stream = tf.extractfile("pairs.jsonl")
            records = [json.loads(line) for line in stream if line.strip()] if stream is not None else []
            for idx in _even_indices(len(records), SAMPLES_PER_THEME):
                rec = records[idx]
                src_b = tf.extractfile(rec["files"]["source"]).read()
                tch_b = tf.extractfile(rec["files"]["teacher"]).read()
                cln_b = tf.extractfile(rec["files"]["clean"]).read()
                audit = rec.get("identity_audit") or {}
                chosen_seed = rec.get("seed")
                att = next((a for a in audit.get("attempts", []) if a.get("seed") == chosen_seed), {})
                cos = att.get("cosine")
                bdl = att.get("border_dL")
                ssim_v = rec.get("v1_ssim")
                label = (
                    f"{theme} [{idx + 1}/{len(records)}] | seed={chosen_seed} | "
                    f"cos={f'{cos:.3f}' if cos is not None else 'n/a'} | "
                    f"bdL={f'{bdl:.4f}' if bdl is not None else 'n/a'} | "
                    f"ssim={f'{ssim_v:.3f}' if ssim_v is not None else 'n/a'} | {rec.get('split')}"
                )
                rows_to_draw.append((
                    label,
                    (
                        _bilinear_panel(src_b, PANEL),
                        _bilinear_panel(tch_b, PANEL),
                        _nearest_target_panel(cln_b, PANEL),
                    ),
                ))

    if not rows_to_draw:
        return 0

    row_w = PANEL * 3 + PAD * 4
    row_h = HEADER_H + PANEL + PAD
    sheet = Image.new("RGB", (row_w, COL_BANNER_H + len(rows_to_draw) * row_h + PAD), SHEET_BG)
    draw = ImageDraw.Draw(sheet)
    draw.text((PAD, 8), "Source (photo)", fill="#e8dfd1")
    draw.text((PAD * 2 + PANEL, 8), "Teacher (SDEdit 0.40 + LoRA 0.45)", fill="#e8dfd1")
    draw.text((PAD * 3 + PANEL * 2, 8), "Target (projected_theme 32x32, 8x)", fill="#e8dfd1")
    for i, (label, (src_p, tch_p, tgt_p)) in enumerate(rows_to_draw):
        y0 = COL_BANNER_H + PAD + i * row_h
        draw.text((PAD, y0 + 6), label, fill="#f0ece4")
        sheet.paste(src_p, (PAD, y0 + HEADER_H))
        sheet.paste(tch_p, (PAD * 2 + PANEL, y0 + HEADER_H))
        sheet.paste(tgt_p, (PAD * 3 + PANEL * 2, y0 + HEADER_H))
    sheet.save(out_path)
    return len(rows_to_draw)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("artifacts_dir", type=Path)
    args = parser.parse_args()

    artifacts = args.artifacts_dir
    report_path = artifacts / "report.json"
    if not report_path.is_file():
        raise SystemExit(f"missing {report_path}")
    report = json.loads(report_path.read_text())
    status = report.get("status", "unknown")

    is_stage1_only = status == "STAGE1_GATE_FAILED"
    tar_names = (
        {t: f"{t}_stage1.tar" for t in THEMES}
        if is_stage1_only
        else {t: f"{t}.tar" for t in THEMES}
    )
    tar_by_theme = {t: artifacts / name for t, name in tar_names.items()}

    sha_checks: dict[str, dict] = {}
    remote_shas = report.get("tar_sha256", {})
    for theme, tp in tar_by_theme.items():
        if not tp.is_file():
            sha_checks[tp.name] = {"exists": False, "match": False}
            continue
        actual = sha256_file(tp)
        expected = remote_shas.get(tp.name)
        sha_checks[tp.name] = {
            "exists": True,
            "bytes": tp.stat().st_size,
            "sha256": actual,
            "expected_sha256": expected,
            "match": (expected is None or actual == expected),
        }

    themes_audit: dict[str, dict] = {}
    for theme, tp in tar_by_theme.items():
        s = summarize_tar(tp, theme)
        s.pop("_raw", None)
        if not is_stage1_only:
            tdata = report.get(theme, {})
            pinfo = tdata.get("pairs", {})
            attempts = int(pinfo.get("attempts", 0))
            s["attempts"] = attempts
            s["acceptance_rate"] = round(s["accepted"] / attempts, 4) if attempts else 0.0
            s["stop_reason"] = pinfo.get("stop_reason")
            s["rejected"] = pinfo.get("rejected", {})
            s["total_generation_seconds"] = tdata.get("total_generation_seconds")
            s["effective_s_per_pair"] = tdata.get("effective_s_per_pair")
        else:
            tdata = report.get("stage1", {}).get(theme, {})
            pinfo = tdata.get("pairs", {})
            attempts = int(pinfo.get("attempts", 0))
            s["attempts"] = attempts
            s["acceptance_rate"] = round(s["accepted"] / attempts, 4) if attempts else 0.0
            s["stop_reason"] = pinfo.get("stop_reason")
            s["rejected"] = pinfo.get("rejected", {})
            s["elapsed_seconds"] = pinfo.get("elapsed_seconds")
        themes_audit[theme] = s

    c2_check: dict = {"ran": False, "pass": False}
    if all(tp.is_file() for tp in tar_by_theme.values()):
        with tempfile.TemporaryDirectory(prefix="c1-bulk-c2check-") as tmp:
            try:
                counts = prepare_c2_pairs(
                    [tar_by_theme["medieval"], tar_by_theme["darkfantasy"]],
                    Path(tmp) / "c2_check.tar",
                )
                c2_check = {"ran": True, "pass": True, "split_counts": counts}
            except (ValueError, KeyError, TypeError, OSError, tarfile.TarError) as exc:
                c2_check = {"ran": True, "pass": False, "error": f"{type(exc).__name__}: {exc}"}

    sheet_path = artifacts / "bulk_sample_contact_sheet.png"
    drawn = _render_sample_sheet(tar_by_theme, sheet_path)

    audit = {
        "artifacts_dir": str(artifacts),
        "report_status": status,
        "stage1_gate": report.get("stage1_gate"),
        "sha_checks": sha_checks,
        "themes": themes_audit,
        "c2_readiness": c2_check,
        "sample_contact_sheet": str(sheet_path) if drawn else None,
        "sample_rows": drawn,
    }
    out_json = artifacts / "bulk_audit.json"
    out_json.write_text(json.dumps(audit, indent=2))

    print(f"STATUS: {status}")
    if report.get("stage1_gate"):
        g = report["stage1_gate"]
        print(
            f"STAGE1_GATE: {g.get('verdict')} total={g.get('total_accepted')}/{g.get('expected_total')} "
            f"pal_min={g.get('combined', {}).get('palette_acc', {}).get('min')} "
            f"cos_med={g.get('combined', {}).get('cos', {}).get('median')} "
            f"bdL_max={g.get('combined', {}).get('border_dL', {}).get('max')} "
            f"fails={g.get('fail_reasons')}"
        )
    for theme in THEMES:
        s = themes_audit[theme]
        print(
            f"  {theme}: accepted={s['accepted']} attempts={s.get('attempts')} "
            f"rate={s.get('acceptance_rate', 0) * 100:.1f}% stop={s.get('stop_reason')} "
            f"s/pair={s.get('effective_s_per_pair')} splits={s['split_counts']} "
            f"pal_min={s['palette_acc']['min']} cos_med={s['cos']['median']} "
            f"bdL_max={s['border_dL']['max']} ssim_mean={s['v1_ssim']['mean']} "
            f"bl_viol={s['blacklist_violations']} c2_err={s['c2_validation_errors']}"
        )
    print(f"C2_READINESS: {c2_check}")
    print(f"CONTACT_SHEET: {sheet_path} ({drawn} rows)")
    print(f"AUDIT_JSON: {out_json}")

    if any(not v.get("match") for v in sha_checks.values()):
        raise SystemExit("SHA-256 verification failed")
    if c2_check["ran"] and not c2_check["pass"]:
        raise SystemExit(f"C2 readiness failed: {c2_check.get('error')}")
    if status == "INFRA_ERROR":
        raise SystemExit(2)


if __name__ == "__main__":
    main()
