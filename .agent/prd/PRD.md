# Pixel16 Studio v2

Pixel16 is a personal English-only converter. People can keep a whole photo in frame, choose an original Medieval Era or Dark Fantasy treatment, or keep the existing ungraded rendering. Verified exports remain available without a trained student. This extends the loopback FastAPI service, Rust decoder and NumPy engine at 694d802. See [prerequisites](PREREQUISITES.md).

## User flows

### FLOW-1 · Portrait

1. Choose a PNG or JPEG, a grid and optional face crop or cutout. Orient before any detection. Empty input keeps the picker available.
2. Submit one multipart request to POST /api/v1/convert. Preserve settings on failure, announce progress and block duplicate submissions.
3. Inspect the verified native and integer zoom previews, subject and engine mode. Confirm the portrait or retry with a different image. Missing requested cutout offers retry or gallery. Never display stale downloads.

```mermaid
flowchart LR
  Pick --> Orient --> Portrait --> Verify --> Confirm
  Portrait -->|error| Pick
```

### FLOW-2 · Gallery

1. GET /api/v1/avatars/predefined. Select a local card by keyboard or pointer without uploading.
2. Check preview and confirm ID with zero conversions. Empty, broken or unavailable cards offer retry or custom portrait.
3. Keep IDs until Wave 2. Antigravity renames gallery assets and IDs together. Codex updates mock parity at that merge.

```mermaid
flowchart LR
  Catalog --> Select --> Confirm
  Catalog -->|empty| Portrait
```

### FLOW-3 · Icons and scenes

1. Read GET /api/v1/palettes and pick a preset, theme, palette, grid and integer scale. Preserve preset quick picks. Explain explicit cover cropping before submission.
2. Convert with the same endpoint. Contain shows the entire scene on parchment. Icons require usable transparency or cutout. Link field errors to the offending control.
3. Compare native and scaled output. Download both PNGs, LF hex and manifest only after verification. Keep controls available when input is invalid or the server fails.

```mermaid
flowchart LR
  Settings --> Convert --> Check --> Downloads
  Convert -->|error| Settings
```

### App map

```mermaid
flowchart LR
  Studio --> FLOW-1
  Studio --> FLOW-3
  FLOW-1 <--> FLOW-2
  FLOW-1 --> Exports
  FLOW-3 --> Exports
```

## Interface and quality

Freeze OpenAPI 2.0.0 and response fixtures together. Keep /api/v1 paths and existing errors. TASK-02 specifies all wire fields. Check shape only with `^\d{1,3}x\d{1,3}$`. Parse decimal W and H, then enforce 8 <= W,H <= 512 and W*H <= 262144 numerically. Test 512x512 passes and 513 or 519 on either axis fails. Locked palettes use at most 32 swatches. Treat theme and palette as independent choices. Compare ungraded native and scaled bytes under equivalent framing, using explicit cover for legacy cropped scenes. Compare manifest fields after the required ID migration.

Follow [SYSTEM_SPEC](../../docs/SYSTEM_SPEC.md) for all five export gates and shared SSIM calibration. Neural gate failure retries v1 once. Preserve validation, privacy, keyboard access, focus, contrast, announcements, reduced motion, live smoke and end-to-end coverage. No persistent uploads, private fixtures or training on user images. Every external input needs recorded rights and lineage.

## Milestones and exits

| Milestone | Work | Proof |
| --- | --- | --- |
| M0–M1 | Baseline and audit attribution | Live health, 125 tests, clean scan, accurate board |
| M2 | Contract freeze | Schema, fixtures, rejection tests and validator agree |
| M3 | Themes and framing | Three data tables, exact legacy rendering and contain proof |
| M4 | Input matrix | Decoder and API boundaries tested and documented |
| M5 | Subject telemetry | Three injected outcomes, unchanged art |
| M6 | CPU ML preparation | Replicated borders, themed conditioning, preflight and forge smoke |
| M7 | Integrated backend | Live walkthrough, all suites, B17 and verified master push |
| C1–C3 | Host only | Audited banks and pairs, held-out promotion decision, forge outputs and B18 |

## GPU operating contract

PHASE C (HOST GPU — authorized A13, hard cap 40 CUs total; google-colab-cli on host, never colab-mcp in Codex):
Before EVERY session: colab usage (log balance), colab sessions (must be 0 active; if external VM exists STOP and ask), python -m ml.preflight PASS, bash trap 'colab stop || true; colab sessions' EXIT INT TERM. L4 preferred, T4 fallback on 503. Upload in 25MB chunks; stage tars to /content SSD; checkpoint to Drive every 5 epochs.
C1 (<=14 CUs): generate exemplar banks (60–80 sprites/theme), train 2 theme LoRAs, generate themed pairs from B13 prod sources (reuse cached sources; per-preset DINOv2 floors from B13). Download pairs.tar + LoRA weights to work/ (gitignored).
C2 (<=14 CUs): train themed student (theme-FiLM, replicate-pad model), 50+ epochs best-checkpoint, export ONNX opset 18 FP16-conv/FP32-norm, onnx.checker + 12-sample held-out parity allclose, render review strips to work/theme_review/. Promotion ONLY if: SSIM floors pass all presets, border-row clean, palette gate >= recalibrated threshold, parity green — then pin STUDENT_PIN (sha256+bytes) in engine/weights.py, copy to models/, update tests. Else HELD with evidence.
C3 (<=10 CUs): forge full-body runs both themes (portrait + full-body per subject), clean through export gates, save gallery-importable PNGs + provenance to work/forge/ for Antigravity Wave 2 import.
After EVERY session: colab stop, verify sessions=0, log CU delta. ABORT remaining sessions if cumulative spend hits 40. Final: AI_MEMORY B18 handoff with all metrics + hashes, merge, push. Report: commit list, gate verdicts, CU ledger, promotion decision.

## Backlog and handoff

Wave 2 owns English-only UI, accessibility and live Reticle proof, complete legacy brand and gallery ID removal, and reviewed sprite import. Keep the old audit as historical evidence. No paid service, credential storage or public inference endpoint.
