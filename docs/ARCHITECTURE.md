# Pixel16 Studio architecture · v2.1.0

The [system spec](SYSTEM_SPEC.md) defines visual gates. The frozen [OpenAPI contract](../contracts/api_contract.json) defines the three operations. A15 retires registration and the predefined gallery. The offline forge writes local review bundles only.

## Ownership and data flow

- The React client uses explicit mock or live mode. The development proxy sends same-origin multipart POST /api/v1/convert to FastAPI. GET /api/v1/health reports model availability and GET /api/v1/palettes returns the ordered locked palettes.
- Decode one still PNG/JPEG, enforce byte and decoded-pixel caps before full allocation, reject corrupt, animated or blank input, apply EXIF orientation, convert to sRGB RGBA and strip metadata. Never log bytes, local paths, portraits or base64. Release buffers after the response. No account, object store or training reuse of uploads.
- `ml/` imports the same framing, projection and verifier as serving. Training, teachers and model acquisition never run in the request path. V2 can move local inference to Tauri v2 + Rust `ort` or browser `onnxruntime-web` after fixture parity. Retain v1 wherever v2 runs.

## Stage A · v1 deterministic engine

| Step | Operation | Contract |
| --- | --- | --- |
| 1 | Source alpha | Preserve usable alpha (A14). Otherwise run CPU IS-Net once for a requested cutout on the source crop. Never run a model for telemetry alone. |
| 2 | Framing | Select a YuNet face or use a centered avatar crop. With cutout, limit the mask horizontally, retain the component overlapping the face, erode one pixel and fit around its bounds. Remap the face ROI to the new canvas. Target ≥85% visible height. Contain icons with margin. Contain or center-cover scenes. |
| 3 | Simplification | Edge-preserving smoothing then PixelOE contrast-aware outline expansion. Preserve eyes, mouth and silhouette. Work on visible RGB, extend edge color under the mask to avoid dark halos. This is the only stage the student replaces. |
| 4 | Native collapse | PixelOE LAB contrast-aware downsampling to exactly W×H at 1×. Reduce coverage on the same grid. Ignore tile padding. Use LAB here only for local contrast. |
| 5 | Hard projection | Apply the [five invariants](SYSTEM_SPEC.md#five-export-invariants). Threshold coverage, resolve fill, choose ≤K locked or adaptive colors, optionally perturb lightness with Bayer 4×4, snap by Euclidean ΔE_ok, then apply optional 1 px sel-out within budget. |
| 6 | Verify and export | Derive N× exclusively from native nearest-neighbor replication. Verify dimensions, every block against native, opaque palette membership/count and alpha on both images. Emit synchronized PNGs, .hex colors, JSON manifest and telemetry together. Failed deterministic invariants return an error without partial assets. |

Framing shares detection results with subject telemetry. Read the three locked tables from `assets/palettes/`. Projection, grading and validation are shared across modes. The API rejects invalid combinations before inference.

## Stage B · v2 local student

Use NAFNet-Small (MIT architecture, width 24, encoder depths [1,1,2,8], target 4.46M parameters and ~8.5 MB FP16 ONNX). Keep LayerNorm and the final RGB head FP32. Measure actual parameters, file size and latency on export. Preserve aspect ratio by fitting the framed input into a padded 256² or 512² working canvas and undo the pad before stage 4. Predict simplified RGB only. The mask, framing and projection remain deterministic.

### Four visual guardrails

1. **Structural anchoring.** Offline condition a compatible teacher with a T2I-Adapter edge map from the same source. At runtime a deterministic feed-forward student preserves spatial correspondence. No prompts, text RAG or sampling in serving.
2. **Visual Style-RAG.** Curate reviewed CC0-based theme exemplars tagged by category, shading and palette. Retrieve by preset and visual similarity offline. Transfer style cues without reusing identity or pose. Compress into AdaIN or FiLM preset conditioning. Keep the exemplar bank offline.
3. **Hard mathematical projection.** Both branches share stages 4–6. The network cannot select output geometry, generate alpha, add shades or bypass Oklab clamping.
4. **Runtime fidelity.** Compare the candidate to the same framed source using the [SSIM protocol](SYSTEM_SPEC.md#runtime-gate). Require finite SSIM at or above the preset floor, exact block uniformity, ≤K legal colors and binary alpha. On exception, invalid tensors, drift or any failed check discard the entire neural result and rerun v1 from stage 3 once. Recheck v1 and regenerate all artifacts and telemetry. No fallback recursion.

Report `v1_deterministic` for an ordinary v1 request, `v2_neural` for accepted student output and `v1_fallback` after an attempted v2 fails. Model selection is server-side. No client field or schema change is needed.

### Research adoption and release

| Research area | Adopted implementation | Verification boundary |
| --- | --- | --- |
| A16 ramps | Warm slate-indigo and muted dark ramps with selected accents, 32 entries each | Derived intermediates, minimum pair spacing 0.03 ΔE_ok. No schema changes. |
| Grading | Medieval toe 0.20 and cream ceiling around 0.95, smooth-region Bayer 0.075 excluding features and edges. Dark fantasy crushes shadows and suppresses low-chroma color. | Native 1× comparisons on fixed framing. |
| Student | Oklab Charbonnier ε=0.001, SSIM ×0.20, frozen DINOv2-S/14 patch L1 ×0.30 at blocks 4/8/11 after nearest resize to 224. Hinge GAN ×0.03 from epoch 10. Palette STE 0 before epoch 15, then 0.15 to 0.30 at epoch 50. | Zero-based schedules. Replicate pads and architecture unchanged. CPU regression and ONNX tests only. |
| Style | BASE SDXL 1.0 UNet LoRA 16/8. AdamW8bit, 1e-4 cosine, 5% warmup, min-SNR 5/7, offset 0.05, caption dropout 0.10. Disk latents. | `python -m ml.themes.train_lora` defaults to dry run. Checkpoints 450/600/750 require separate compute approval. |
| Forge | SDXL-Lightning, trailing Euler 4 steps, CFG 0, FP32 tiled VAE, SDPA. IP-Adapter Plus ViT-H inverse masking. Portrait then hero-conditioned body, Canny 0.75/0.85 and fractions 0.80/0.85. | L4 first, T4 offload after adapters. Offline MediaPipe color slots, keyed alpha and three seeds. Head cosine ≥0.72/0.65, seam ≤0.03, skin and hair lightness error ≤0.08. |

Set `recipe_root` relative to the smoke config to verify the local files listed in [pins](../ml/themes/pins.json). Without it preflight reports metadata only. The forge teacher config resolves recipe_root, dinov2_bundle and dinov2_manifest relative to its own directory. Use a reviewed portrait with a license sidecar. Keep generated images out of the exemplar bank until provenance and human review pass.

Deduplicate by decoded pixel hash, group by identity before splitting and record source rights, teacher, adapter, seed and artifact hashes. Never reuse uploaded photos. Verify ONNX with the checker and held-out PyTorch comparisons, including palette accuracy, border drift and SSIM. Keep `STUDENT_PIN=None` pending separate promotion review. No GPU allocation or publication is implied by a dry run.

## Commercial license firewall

The project allowlist is **MIT, Apache-2.0, BSD, CC0 and verified Open RAIL++-M**. For M6 source photos only, the CTO explicitly permits Open Images V7 images carrying an individually verified **CC-BY-2.0** license. Each such image must record its direct source URL, image ID, attribution and per-image license evidence; Open Images annotations are excluded. No other CC-BY-only data is allowed. Exclude unverified derivatives and bundled fonts outside this list. Original project assets require recorded rights and an allowed license before release.

The ImageNet-21K Swin backbone disqualifies BiRefNet. The forge also rejects plus-face, FaceID, PhotoMaker, PuLID, InstantID, OpenPose, LPC, ConsiStory and StoryDiffusion.

**Always banned** in training, examples, dependencies, weights and distribution, including derivatives: RMBG-1.4/2.0/3.0, AnimeGANv2/v3, WuZongWei6/Pixelization, FFHQ, CelebA, ImageNet and `nerijs/pixel-art-xl`.

Review code, pretrained weights, ONNX conversions, adapters, training data, palettes and art separately. Record upstream URL, exact revision and digest, license evidence, notices, use restrictions and provenance before use. Missing clearance blocks that component. Preserve required notices and Open RAIL++-M use restrictions. A repository license alone cannot clear a checkpoint. Model names and sizes here are targets from Data. Check each artifact before approval.

Review starting points include [YuNet](https://github.com/opencv/opencv_zoo/tree/main/models/face_detection_yunet), [IS-Net](https://github.com/xuebinqin/DIS), [PixelOE](https://github.com/KohakuBlueleaf/PixelOE) and [NAFNet](https://github.com/megvii-research/NAFNet/blob/main/LICENSE).
