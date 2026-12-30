# C2 themed avatar student

## CPU identity preflight

Install the CPU test dependencies in `ml/requirements-test.txt`. Run `python -m ml.pair_canary` to verify the CC0 portrait, cache the three pinned MediaPipe models under `work/mediapipe/` and exercise the real analyzer. The first run needs access to the pinned model URLs if the cache is empty. Run `python -m pytest -W error -m weights_required` on the host to check real inference and the dry-run launcher. Missing weights or an unavailable runtime fail these checks.

Before allocation the live launcher checks the first licensed production avatar. Rehearsal and the remote training runner use the [CC0 photograph by Flori95](https://commons.wikimedia.org/wiki/File:Hanna_Wasterlein.jpg) shipped with the code. The portrait never enters the training split. On `INFRA_ERROR`, inspect the chained traceback before retrying.

## CPU rehearsal

From the repository root run `bash work/c2/run_c2.sh --dry-run`. This is also the default. The command makes no Colab calls. It disables CUDA and creates a temporary archive marked synthetic, with four training pairs and 12 independent held-out rows across two themes. Each source group stays in one split. The rehearsal uses 32×32 fixtures, a frozen pooling stand-in for the DINOv2 patch encoder, the actual NAFNet-Small student and the actual training, checkpoint, validation and export paths.

Two epochs exercise four optimizer steps. The runner checks that theme-FiLM weights changed, verifies ONNX edge padding and runs 12 ONNX Runtime comparisons on CPU. It calls `ml.recalibrate_palette` again on the saved report. Synthetic scores only exercise the checks. A failed synthetic SSIM floor can accompany a successful rehearsal. The launcher discards all synthetic pairs, checkpoints, samples, reports and weights on exit. Never use them for real training, calibration, or promotion.

## Separately approved live session

Use the committed runner only after approval and C1 handoff. Pass two real C1 pair archives. Set `EXPECTED_CU` at launch to the current verified balance from `colab usage`. Do not substitute an earlier ledger balance.

```bash
EXPECTED_CU="$verified_balance" bash work/c2/run_c2.sh --execute "$medieval_tar" "$darkfantasy_tar"
```

The launcher checks committed code, CPU preflight, source licenses, adapter and identity evidence, pixel hashes, split isolation, both themes in both splits and at least 12 held-out rows. Input split assignments are preserved. Only native grids and metadata are staged for training. Keep the source archives for the license review.

- A21 limits C2 to 5.00 CUs total within A13's 40-CU grant. The launcher records the initial balance in `work/c2/artifacts/first-balance.txt`. Preserve this file across retries. Reconcile external spending or balance changes before retrying. Abort for an active assignment or balance drift over 0.25 CU.
- The launcher requests L4 and falls back to T4 High-RAM on HTTP 503. It stages 25 MiB chunks on the runtime SSD. Drive authorization is required for the session-specific checkpoint directory. The real job uses verified DINOv2-S/14, trains for 50 epochs, checkpoints every five and restores the best epoch.
- Check liveness every 60 seconds. Require startup and heartbeat within 180 seconds. The remote heartbeat repeats every 180 seconds. Stop on connection loss, budget exhaustion, or 360 seconds without training or export progress. Heartbeats alone cannot reset the stall timer. The rate-based timeout includes staging and reserves cleanup time. Verify the named session stopped and check the final balance and assignments in the session log.
- Inspect `work/c2/artifacts/<session>/result/` for the report, model, license evidence and review strips. Keep `lineage.jsonl` and the usage log with the result. Recompute the palette decision with `python -m ml.recalibrate_palette <report.json>`. Any interrupted or incomplete run remains held.

## Promotion checklist

A separate review must confirm every item on real C2 evidence.

- [ ] Held-out avatar SSIM ≥ 0.8901706384198982.
- [ ] Worst four-edge seam |dL| ≤ 0.03 on every validation image. Inspect the review strips for border artifacts.
- [ ] Palette accuracy ≥ fresh deterministic v1 baseline − 0.02 on C2's own validation split, using the matching theme palette.
- [ ] ONNX opset 18 passes the checker and CPU parity on 12 held-out samples covering both theme IDs. Confirm FP16 convolution weights, FP32 normalization and edge replication.
- [ ] Verify the model digest, both banks and LoRAs, encoder manifest, per-source rights and restrictions. The generated license sidecar is pending review and grants no publication approval.
- [ ] Verify serving support for the extra `theme_id` input. The current serving loader accepts only image and preset inputs.

`STUDENT_PIN` stays `None`. The runner never copies weights to serving, pins a digest or promotes a model. Pinning is a separate post-gate task.
