# Pixel16 Colab runbook

## C1 themed data and LoRAs

Run `python -m ml.preflight --config ml/c1_config.json` before allocation. The default source root is `work/prod`. Set `C1_INPUT_ROOT` to use a staged input archive elsewhere. The C1 job uses the complete base SDXL manifest in `ml/manifests/`, even with an older input archive. A metadata-only pass checks the download plan. Downloaded bytes, sizes and digests are checked before inference.

Use the approved host Colab CLI only, within the C1 budget of 14 included compute units. Check quota and active sessions first. For an authorized launch, `python -m ml.forge --allocate-session "$SESSION"` requests L4 and retries once with T4 only on a 503. Record the returned hardware. Use the session cleanup trap below and stop only that session. Upload the source including ml, engine and all three asset palettes, and the private production input tar. Stage and install as below. Run the following inside the allocated runtime from `/content/pixel16` with the returned hardware.

```bash
python -m ml.c1_job --hardware L4 --execute
```

Without `--execute` the command only runs preflight. Colab uses `/content/m6` for inputs. Download the private `c1/` output before cleanup. Keep source images, derived data and weights outside Git. A run requires a fresh output directory.

- Each original mannequin produces 130 keyed frames. The first 80 passing the backdrop, silhouette, multiple-face and DINOv2 similarity filters form a training-only bank. Bounding-box height/width targets are 3 and 6 with 35% tolerance for pose and clothing. Inspect each 10×8 `exemplar_contact_{theme}.png`. These checks are heuristic and never confer human export approval. A short bank stops training.
- Train each base SDXL UNet at rank 16 and alpha 8, saving 450/600/750 checkpoints. The final file also has the name `{theme}.safetensors`. Lightning is used only for generation.
- Each theme processes photo avatars, targeting 450 accepted pairs from up to 800 source attempts in 5400 seconds per theme. The time cap is checked between attempts and before each diffusion call. Each attempt uses up to three seeds per stage. Portrait is the default. A row with `"stage": "body"` adds hero-conditioned body generation. Audit thresholds are cosine ≥0.72/0.65 respectively, border ΔL ≤0.03, skin and hair median ΔL ≤0.08. Keep the existing production pair SSIM filters separate from runtime floors.

## Earlier M6 workflow

The code runs locally on CPU first. This runbook describes the later host-only training launch; it does not allocate Colab by itself. The account owner has Google AI Pro with 200 included Colab Compute Units per month. Confirm that L4 access is included in the account's available compute before proceeding.

## Gate before any VM

1. Run the repository's complete CPU suite and `python -m ml.preflight --config /path/to/m6/config.json`. The preflight is CPU-only. It checks at least 5,000 unique licensed source images, source controls, the four-step SDXL-Lightning and Apache-2.0 T2I-Adapter file hashes, DINOv2-S/14 Apache-2.0/LVD-142M provenance, and the external LPIPS bundle's source, license, training-data lineage, and digest. A failure means do not create a session.
2. The required LPIPS weights and factory are external reviewed inputs; no checkpoint is downloaded by this project. `lpips_manifest` must point at the implementation factory, source URL, approved license, approved training-data license, and exact bundle SHA-256. ImageNet-derived weights are rejected.
3. Keep all source images and model bundles outside Git. `sources.jsonl` rows require `image`, `control_image`, `control_kind` (`canny` or `depth`), `preset`, `license`, and `source_id`. Each Open Images V7 photo also requires `image_id`, `source_url`, `license_url`, and `attribution`; do not include its annotations or registration photos. Depth controls require `control_method` provenance.
4. Prepare two local archives before launch. The source archive contains the Python modules, v1 engine, and DuoKhata palette. The input archive contains `config.json` at its root, the JSONL source manifest and images, model folders with their complete digest manifests, the DINOv2 bundle, and the reviewed LPIPS bundle. Keep `config.json` paths relative to its own folder. In config, set `checkpoint_dir` to `/content/drive/MyDrive/Pixel16/M6/checkpoints`, `dataset` to `pairs.tar`, `onnx_output` to `student.onnx`, `min_pairs` to `5000`, and `epochs`/`batch_size` to the approved run values.
5. Verify the CLI and account before allocation: `colab --version`, `colab sessions`, and the account's Colab compute panel. Do not stop or reuse another session.

## L4 command sequence

The commands below use the official `google-colab-cli` upload, exec, download, and stop syntax. Uploads are two tar files, avoiding thousands of small Drive operations.

```bash
set -Eeuo pipefail
SESSION="pixel16-m6-$(date -u +%Y%m%d-%H%M%S)"

cleanup() {
  result=$?
  trap - EXIT
  colab stop -s "$SESSION" || result=1
  if ! sessions=$(colab sessions); then
    printf 'Could not confirm session cleanup: %s\n' "$SESSION" >&2
    result=1
  elif grep -Fq "$SESSION" <<<"$sessions"; then
    printf 'Colab session remains after stop: %s\n' "$SESSION" >&2
    result=1
  fi
  exit "$result"
}
trap cleanup EXIT
trap 'exit 130' INT
trap 'exit 143' TERM

tar -cf /tmp/pixel16-m6-source.tar ml engine assets/palettes
tar -cf /tmp/pixel16-m6-inputs.tar -C /path/to/preflighted-m6-inputs .
colab new --gpu L4 -s "$SESSION"
colab upload -s "$SESSION" /tmp/pixel16-m6-source.tar /content/pixel16-source.tar
colab upload -s "$SESSION" /tmp/pixel16-m6-inputs.tar /content/m6-inputs.tar
colab exec -s "$SESSION" -f ml/stage_colab.py
colab install -s "$SESSION" -r ml/requirements-colab.txt
colab drivemount -s "$SESSION"
colab exec -s "$SESSION" -f ml/colab_job.py
colab download -s "$SESSION" /content/m6/student.onnx /tmp/pixel16-student.onnx
colab download -s "$SESSION" /content/m6/report.json /tmp/pixel16-m6-report.json
```

`ml/stage_colab.py` extracts `/content/pixel16-source.tar` to `/content/pixel16` and `/content/m6-inputs.tar` to `/content/m6`. Review the downloaded report for 5,000 accepted pairs, disjoint identity-group splits, teacher/data provenance, held-out LPIPS/SSIM/palette accuracy, PyTorch/ONNX parity, model byte count, and digest. The EXIT trap always issues `colab stop -s "$SESSION"` and checks `colab sessions`; treat a listed session as a failed cleanup.

Use the pinned `ml/requirements-colab.txt` through `colab install`. It deliberately leaves Colab's CUDA-enabled PyTorch build in place. Training selects bf16 on L4 and fp16 on T4. The pair generator creates one uncompressed `.tar` on `/content` SSD before training.

## Kaggle T4×2 fallback

Kaggle's current CLI maps `--accelerator NvidiaTeslaT4` to its two-T4 GPU pool. Attach the same reviewed input archive as a private Kaggle dataset, stage source code as a Python script kernel, then use `kaggle kernels push -p <private-kernel-dir> --accelerator NvidiaTeslaT4 --timeout 43200`. Download the output with `kaggle kernels output <owner/kernel-slug> -p /tmp/pixel16-m6-output`. Keep internet disabled after attaching inputs. Do not use Kaggle as a silent fallback if model or data licensing preflight fails.

## References

- [Google Colab CLI operator guide](https://github.com/googlecolab/google-colab-cli/blob/main/skills/colab-operator/SKILL.md)
- [Kaggle kernel accelerator and CLI reference](https://github.com/Kaggle/kaggle-cli/blob/main/docs/kernels.md)
- [Open Images V7 image-license notes](https://storage.googleapis.com/openimages/web/factsfigures_v7.html)
- [SDXL-Lightning license and model card](https://huggingface.co/ByteDance/SDXL-Lightning)
- [T2I-Adapter Canny](https://huggingface.co/TencentARC/t2i-adapter-canny-sdxl-1.0) and [Depth-Zoe](https://huggingface.co/TencentARC/t2i-adapter-depth-zoe-sdxl-1.0) model cards
- [DINOv2 code and model card](https://github.com/facebookresearch/dinov2)
