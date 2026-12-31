"""Local CPU audit, C2-readiness check, and contact sheet renderer for C1 bulk Stage 2 pairs."""

from __future__ import annotations

import argparse
import io
import json
import random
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
from work.c1.c1_bulk_pairs_remote import (
    BORDER_DL_MAX,
    MIN_COMBINED_VAL_FLOOR,
    MIN_PAIRS_PER_THEME_FLOOR,
    _dist,
    summarize_tar,
)

THEMES = ("medieval", "darkfantasy")
BG_NEUTRAL = (224, 224, 224)
SHEET_BG = (42, 39, 36)
PANEL = 256
COL_BANNER_H = 28
HEADER_H = 28
PAD = 8
TOTAL_SHEET_SAMPLES = 20
PER_THEME_SHEET_SAMPLES = 10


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


def _render_random_sample_sheet(
    tar_by_theme: dict[str, Path],
    out_path: Path,
    *,
    sample_seed: int = 2026,
) -> tuple[int, list[dict]]:
    rng = random.Random(sample_seed)
    available: dict[str, list[tuple[int, int, dict]]] = {}
    for theme in THEMES:
        tp = tar_by_theme.get(theme)
        if tp is None or not tp.is_file():
            available[theme] = []
            continue
        with tarfile.open(tp, "r:") as tf:
            stream = tf.extractfile("pairs.jsonl")
            records = [json.loads(line) for line in stream if line.strip()] if stream is not None else []
            available[theme] = [(i, len(records), rec) for i, rec in enumerate(records)]

    chosen_by_theme: dict[str, list[tuple[int, int, dict]]] = {}
    picked_total = 0
    for theme in THEMES:
        pool = list(available[theme])
        k = min(PER_THEME_SHEET_SAMPLES, len(pool))
        chosen_by_theme[theme] = sorted(rng.sample(pool, k), key=lambda item: item[0])
        picked_total += k

    # Top up to TOTAL_SHEET_SAMPLES if one theme has fewer than 10 accepted pairs.
    if picked_total < TOTAL_SHEET_SAMPLES:
        for theme in THEMES:
            need = TOTAL_SHEET_SAMPLES - picked_total
            if need <= 0:
                break
            already = {idx for idx, _, _ in chosen_by_theme[theme]}
            remaining = [item for item in available[theme] if item[0] not in already]
            take = min(need, len(remaining))
            if take > 0:
                extra = rng.sample(remaining, take)
                chosen_by_theme[theme] = sorted(chosen_by_theme[theme] + extra, key=lambda item: item[0])
                picked_total += take

    rows_to_draw: list[tuple[str, tuple[Image.Image, Image.Image, Image.Image]]] = []
    manifest_rows: list[dict] = []
    for theme in THEMES:
        tp = tar_by_theme.get(theme)
        if tp is None or not tp.is_file() or not chosen_by_theme[theme]:
            continue
        with tarfile.open(tp, "r:") as tf:
            for idx, total, rec in chosen_by_theme[theme]:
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
                    f"{theme} [{idx + 1}/{total}] | seed={chosen_seed} | "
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
                manifest_rows.append({
                    "theme": theme,
                    "index": idx,
                    "id": rec.get("id"),
                    "seed": chosen_seed,
                    "split": rec.get("split"),
                    "identity_group": rec.get("identity_group"),
                })

    if not rows_to_draw:
        return 0, []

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
    return len(rows_to_draw), manifest_rows


def _overlap_report(groups_by_split: dict[str, set[str]]) -> dict:
    tr = groups_by_split.get("train", set())
    va = groups_by_split.get("validation", set())
    te = groups_by_split.get("test", set())
    tr_va = sorted(tr & va)
    tr_te = sorted(tr & te)
    va_te = sorted(va & te)
    return {
        "counts_by_split": {"train": len(tr), "validation": len(va), "test": len(te)},
        "train_val_overlap_count": len(tr_va),
        "train_test_overlap_count": len(tr_te),
        "val_test_overlap_count": len(va_te),
        "train_val_overlap_sample": tr_va[:10],
        "disjoint": not (tr_va or tr_te or va_te),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("artifacts_dir", type=Path)
    parser.add_argument("--sample-seed", type=int, default=2026)
    args = parser.parse_args()

    artifacts = args.artifacts_dir
    report_path = artifacts / "report.json"
    if not report_path.is_file():
        raise SystemExit(f"missing {report_path}")
    report = json.loads(report_path.read_text())
    status = report.get("status", "unknown")

    tar_by_theme = {t: artifacts / f"{t}.tar" for t in THEMES}
    sha_checks: dict[str, dict] = {}
    remote_shas = report.get("tar_sha256", {})
    for tp in tar_by_theme.values():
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

    metric_keys = (
        "palette_acc",
        "exact_palette_membership",
        "v1_spatial_vs_clean_acc",
        "cos",
        "border_dL",
        "clean_border_dL",
        "v1_ssim",
        "teacher_hsv_s_mean",
    )
    combined_raw: dict[str, list[float]] = {k: [] for k in metric_keys}
    combined_splits: dict[str, int] = {"train": 0, "validation": 0, "test": 0}
    combined_groups: dict[str, set[str]] = {"train": set(), "validation": set(), "test": set()}
    combined_sources: dict[str, set[str]] = {"train": set(), "validation": set(), "test": set()}
    overlap_per_theme: dict[str, dict] = {}
    source_overlap_per_theme: dict[str, dict] = {}
    themes_audit: dict[str, dict] = {}

    for theme, tp in tar_by_theme.items():
        s = summarize_tar(tp, theme, border_dl_max=BORDER_DL_MAX)
        raw = s.pop("_raw")
        for k in metric_keys:
            combined_raw[k].extend(raw[k])
        for sp, cnt in s["split_counts"].items():
            combined_splits[sp] = combined_splits.get(sp, 0) + cnt
        g_by_s = raw["groups_by_split"]
        src_by_s = raw["sources_by_split"]
        overlap_per_theme[theme] = _overlap_report(g_by_s)
        source_overlap_per_theme[theme] = _overlap_report(src_by_s)
        for sp, gset in g_by_s.items():
            combined_groups.setdefault(sp, set()).update(gset)
        for sp, sset in src_by_s.items():
            combined_sources.setdefault(sp, set()).update(sset)

        tdata = report.get(theme, {})
        pinfo = tdata.get("pairs", {})
        attempts = int(pinfo.get("attempts", 0))
        s["attempts"] = attempts
        s["acceptance_rate"] = round(s["accepted"] / attempts, 4) if attempts else 0.0
        s["stop_reason"] = pinfo.get("stop_reason")
        s["rejected"] = pinfo.get("rejected", {})
        s["teacher_rejections"] = tdata.get("teacher_rejections", {})
        s["total_generation_seconds"] = tdata.get("total_generation_seconds")
        s["mean_attempt_seconds"] = tdata.get("mean_attempt_seconds")
        s["effective_s_per_pair"] = tdata.get("effective_s_per_pair")
        themes_audit[theme] = s

    combined_distributions = {k: _dist(combined_raw[k]) for k in metric_keys}
    combined_ig_overlap = _overlap_report(combined_groups)
    combined_src_overlap = _overlap_report(combined_sources)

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

    total_bdl_over = sum(themes_audit[t]["border_dl_over_003"] for t in THEMES)
    total_bl_viol = sum(themes_audit[t]["blacklist_violations"] for t in THEMES)
    total_c2_err = sum(themes_audit[t]["c2_validation_errors"] for t in THEMES)
    all_binary_ok = all(themes_audit[t]["binary_alpha_all_pass"] for t in THEMES)
    med_acc = themes_audit["medieval"]["accepted"]
    df_acc = themes_audit["darkfantasy"]["accepted"]
    combined_val = combined_splits.get("validation", 0)

    floor_failures: list[str] = []
    if med_acc < MIN_PAIRS_PER_THEME_FLOOR:
        floor_failures.append(f"medieval_accepted={med_acc} < {MIN_PAIRS_PER_THEME_FLOOR}")
    if df_acc < MIN_PAIRS_PER_THEME_FLOOR:
        floor_failures.append(f"darkfantasy_accepted={df_acc} < {MIN_PAIRS_PER_THEME_FLOOR}")
    if combined_val < MIN_COMBINED_VAL_FLOOR:
        floor_failures.append(f"combined_validation={combined_val} < {MIN_COMBINED_VAL_FLOOR}")
    for theme in THEMES:
        sc = themes_audit[theme]["split_counts"]
        if sc.get("train", 0) < 1:
            floor_failures.append(f"{theme}_train=0")
        if sc.get("validation", 0) < 1:
            floor_failures.append(f"{theme}_validation=0")
    if not combined_ig_overlap["disjoint"]:
        floor_failures.append(
            f"identity_group_overlap_train_val={combined_ig_overlap['train_val_overlap_count']}"
        )
    if not combined_src_overlap["disjoint"]:
        floor_failures.append(
            f"source_overlap_train_val={combined_src_overlap['train_val_overlap_count']}"
        )
    if total_bdl_over > 0:
        floor_failures.append(f"border_dl_over_003={total_bdl_over}")
    if total_bl_viol > 0:
        floor_failures.append(f"blacklist_violations={total_bl_viol}")
    if total_c2_err > 0:
        floor_failures.append(f"c2_validation_errors={total_c2_err}")
    if not all_binary_ok:
        floor_failures.append("binary_alpha_failed")
    if not c2_check["pass"]:
        floor_failures.append(f"c2_readiness_failed: {c2_check.get('error', 'not run')}")

    floors = {
        "verdict": "PASS" if not floor_failures else "FAIL",
        "min_pairs_per_theme": MIN_PAIRS_PER_THEME_FLOOR,
        "min_combined_validation": MIN_COMBINED_VAL_FLOOR,
        "medieval_accepted": med_acc,
        "darkfantasy_accepted": df_acc,
        "combined_splits": combined_splits,
        "combined_validation": combined_val,
        "total_border_dl_over_003": total_bdl_over,
        "total_blacklist_violations": total_bl_viol,
        "total_c2_validation_errors": total_c2_err,
        "binary_alpha_all_pass": all_binary_ok,
        "fail_reasons": floor_failures,
    }

    sheet_path = artifacts / "bulk_sample_contact_sheet.png"
    drawn, sheet_manifest = _render_random_sample_sheet(
        tar_by_theme, sheet_path, sample_seed=args.sample_seed
    )

    audit = {
        "artifacts_dir": str(artifacts),
        "report_status": status,
        "sample_seed": args.sample_seed,
        "sha_checks": sha_checks,
        "themes": themes_audit,
        "combined_splits": combined_splits,
        "combined_distributions": combined_distributions,
        "identity_group_overlap": {
            "per_theme": overlap_per_theme,
            "combined": combined_ig_overlap,
        },
        "source_overlap": {
            "per_theme": source_overlap_per_theme,
            "combined": combined_src_overlap,
        },
        "c2_readiness": c2_check,
        "floors": floors,
        "sample_contact_sheet": str(sheet_path) if drawn else None,
        "sample_rows": drawn,
        "sample_manifest": sheet_manifest,
    }
    out_json = artifacts / "bulk_audit.json"
    out_json.write_text(json.dumps(audit, indent=2))

    print(f"STATUS: {status}")
    print(f"FLOORS_VERDICT: {floors['verdict']} (fails={floor_failures})")
    print(f"COMBINED_SPLITS: {combined_splits}")
    print(
        f"IDENTITY_OVERLAP_COMBINED: train_val={combined_ig_overlap['train_val_overlap_count']} "
        f"disjoint={combined_ig_overlap['disjoint']} counts={combined_ig_overlap['counts_by_split']}"
    )
    print(
        f"SOURCE_OVERLAP_COMBINED: train_val={combined_src_overlap['train_val_overlap_count']} "
        f"disjoint={combined_src_overlap['disjoint']}"
    )
    for theme in THEMES:
        s = themes_audit[theme]
        print(
            f"  {theme}: accepted={s['accepted']} attempts={s['attempts']} "
            f"rate={s['acceptance_rate'] * 100:.1f}% stop={s['stop_reason']} "
            f"s/pair={s['effective_s_per_pair']} splits={s['split_counts']} "
            f"rej={s['rejected']} teacher_rej={s['teacher_rejections']} "
            f"pal_min={s['palette_acc']['min']} cos_med={s['cos']['median']} "
            f"bdL_max={s['border_dL']['max']} bdl_over={s['border_dl_over_003']} "
            f"ssim_mean={s['v1_ssim']['mean']} bl_viol={s['blacklist_violations']} "
            f"c2_err={s['c2_validation_errors']}"
        )
    print(f"C2_READINESS: {c2_check}")
    print(f"CONTACT_SHEET: {sheet_path} ({drawn} random rows, seed={args.sample_seed})")
    print(f"AUDIT_JSON: {out_json}")

    if any(not v.get("match") for v in sha_checks.values()):
        raise SystemExit("SHA-256 verification failed")
    if not combined_ig_overlap["disjoint"] or not combined_src_overlap["disjoint"]:
        raise SystemExit("identity_group or source split overlap detected")
    if total_bdl_over > 0:
        raise SystemExit(f"A24 violation: {total_bdl_over} accepted pairs with border_dL > {BORDER_DL_MAX}")
    if total_bl_viol > 0:
        raise SystemExit(f"A23 violation: {total_bl_viol} blacklisted accepted pairs")
    if c2_check["ran"] and not c2_check["pass"]:
        raise SystemExit(f"C2 readiness failed: {c2_check.get('error')}")
    if status == "INFRA_ERROR":
        raise SystemExit(2)


if __name__ == "__main__":
    main()
