# C2 themed avatar student

## A28 verdict

**C2 closed at v1.5. Ship v1.** The B64 real overfit canary reached 0.821411 at step 300, below 0.95. No R4 allocation or further recipe iterations. The live procedure below is historical.

Regression remains the default. For the CPU classification rehearsal use `C2_VARIANT=classification bash work/c2/run_c2.sh --dry-run`. The runner records the variant in staged config. Classification predicts one of 32 theme colors per pixel and trains solely with visible cross-entropy. The output head, palette and unscaled skip path retain FP32 precision for exact ArgMax parity. The rehearsal uses palette-exact synthetic targets and cannot clear the real canary.

The pre-allocation check `OMP_NUM_THREADS=3 python -m ml.c2_canary work/c2/artifacts/task27-b56-intake/pairs.tar` verifies the B58 digest, checks every visible target and fits the first four training pairs per theme. Columns are step, cross-entropy, train palette accuracy and projected SSIM against the reference. Failure exits nonzero before any Colab call.

## CPU identity preflight

Install the CPU test dependencies in `ml/requirements-test.txt`. Run `python -m ml.pair_canary` to verify the CC0 portrait, cache the three pinned MediaPipe models under `work/mediapipe/` and exercise the real analyzer. The first run needs access to the pinned model URLs if the cache is empty. Run `python -m pytest -W error -m weights_required` on the host to check real inference and the dry-run launcher. Missing weights or an unavailable runtime fail these checks.

Before allocation the live launcher checks the first licensed production avatar. Rehearsal and the remote training runner use the [CC0 photograph by Flori95](https://commons.wikimedia.org/wiki/File:Hanna_Wasterlein.jpg) shipped with the code. The portrait never enters the training split. On `INFRA_ERROR`, inspect the chained traceback before retrying.

## CPU rehearsal

From the repository root run `bash work/c2/run_c2.sh --dry-run`. This is also the default. The command makes no Colab calls. It verifies a local synthetic checkpoint inventory. It disables CUDA and creates a temporary archive marked synthetic, with four training pairs and 12 independent held-out rows across two themes. Each source group stays in one split. The rehearsal uses 32×32 fixtures, a frozen pooling stand-in for the DINOv2 patch encoder, the actual NAFNet-Small student and the actual training, checkpoint, validation and export paths.

Two epochs exercise four optimizer steps. The runner checks that theme-FiLM weights changed, verifies ONNX edge padding and runs 12 ONNX Runtime comparisons on CPU. It calls `ml.recalibrate_palette` again on the saved report. Synthetic scores only exercise the checks. A failed synthetic SSIM floor can accompany a successful rehearsal. The launcher discards all synthetic pairs, checkpoints, samples, reports and weights on exit. Never use them for real training, calibration, or promotion.

## Separately approved live session

Use the committed runner only after approval and C1 handoff. Pass the two Stage-2 C1 pair archives approved for C2. A24 reserves Stage-1 tars for diagnostics only. The optional `RUN_CU_CAP` defaults to 3.00 CU and is limited by the remaining C2 and Phase C balances. Set `EXPECTED_CU` at launch to the current verified balance from `colab usage`. Do not substitute an earlier ledger balance.

```bash
EXPECTED_CU="$verified_balance" bash work/c2/run_c2.sh --execute "$medieval_tar" "$darkfantasy_tar"
```

The launcher checks committed code, CPU preflight, source licenses, adapter and identity evidence, pixel hashes, split isolation, both themes in both splits and at least 12 held-out rows. Input split assignments are preserved. Only native grids and metadata are staged for training. Keep the source archives for the license review.

- A21 limits C2 to 5.00 CUs total within A13's 40-CU grant. The launcher records the initial balance in `work/c2/artifacts/first-balance.txt`. Preserve this file across retries. Reconcile external spending or balance changes before retrying. Abort for an active assignment or balance drift over 0.25 CU.
- The default `SKIP_L4=1` requests T4 High-RAM directly. With `SKIP_L4=0` it tries L4 first and falls back to T4 High-RAM only on HTTP 503. It stages 25 MiB chunks on the runtime SSD. Checkpoints use the runtime SSD at `/content/c2/checkpoints`. After completion the launcher downloads the report first, then its model, license evidence, review strips and checkpoints. It verifies their SHA-256 digests. Unsaved files disappear on session cleanup. The real job uses verified DINOv2-S/14, trains for 50 epochs, checkpoints every five and restores the best epoch.
- Check liveness every 60 seconds. Require startup and heartbeat within 180 seconds. The remote heartbeat repeats every 180 seconds. Each exec stage can retry once on the same VM only for a confirmed CLI preamble disconnect before startup. Stop on any later disconnect, budget exhaustion, or 360 seconds without training or export progress. Heartbeats alone cannot reset the stall timer. The rate-based timeout includes staging and reserves cleanup time. Verify the named session stopped and check the final balance and assignments in the session log.
- Inspect `work/c2/artifacts/<session>/result/` for the report, model, license evidence and review strips. Keep `lineage.jsonl` and the usage log with the result. Recompute the palette decision with `python -m ml.recalibrate_palette <report.json>`. Any interrupted or incomplete run remains held.

## Promotion checklist

A separate review must confirm every item on real C2 evidence under A25. Report the absolute avatar SSIM floor (0.8901706384198982) and seam limit (0.03) as diagnostics. A24 still applies at pair generation.

- [ ] Held-out avatar SSIM ≥ deterministic v1 SSIM on the same C2 split.
- [ ] On every validation image, worst four-edge seam |dL| ≤ max(v1 seam, clean target seam) + 0.005 for that pair.
- [ ] Visual review confirms zero systematic padding or chroma artifacts.
- [ ] Palette accuracy ≥ fresh deterministic v1 baseline − 0.02 on C2's own validation split, using the matching theme palette.
- [ ] A27 review requires strict improvement over same-split v1 on SSIM or palette accuracy. Hold identity parity as no added value. Off-lattice fraction (visible pixels farther than 0.005 Oklab from the theme table) is diagnostic only.
- [ ] ONNX opset 18 passes the checker and CPU parity on 12 held-out samples covering both theme IDs. Confirm FP16 convolution weights, FP32 normalization and edge replication.
- [ ] Verify the model digest, both banks and LoRAs, encoder manifest, per-source rights and restrictions. The generated license sidecar is pending review and grants no publication approval.
- [ ] Verify the held candidate with the three-input serving loader. The existing request theme maps to the ONNX int64 FiLM input `theme_id` with neutral `none=0`, `medieval=1` and `darkfantasy=2`. The other inputs are `image` and `preset_id`.

`STUDENT_PIN` stays `None`. The runner never copies weights to serving, pins a digest or promotes a model. Pinning is a separate post-gate task.
