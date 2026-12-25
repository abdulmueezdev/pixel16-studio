# Pixel16 Studio architecture

Pixel16 Studio is the standalone 16-bit image converter and avatar-registration subpart for DuoKhata (“Apna Daybook”). It does not implement the ledger application. DuoKhata needs a registration avatar even when a user has no photo. The gallery is a direct selection path. Conversion is local, request-scoped and independent of training. M0–M7 describe planned work. No application or model ships in Phase A.

[Data §§1–5](research/Data.md) sets the pipeline and training targets. [Content §6](research/Content.md) sets the interface constraints. The [system spec](SYSTEM_SPEC.md) resolves product choices and the [OpenAPI contract](../contracts/api_contract.json) fixes the wire format. Research and orchestration examples do not authorize execution.

## Ownership and data flow

- M4 React/Vite/Tailwind selects a predefined avatar by stable ID from GET /api/v1/avatars/predefined. The web host serves the listed local PNGs from `assets/predefined-avatars/`. Selection bypasses file input, conversion and ML entirely. DuoKhata consumes the selected ID or approved custom native PNG. Account persistence stays with DuoKhata.
- For custom art the same-origin UI posts multipart to FastAPI. A development proxy routes `/api/v1` to loopback. The API checks the request, runs the shared Python `engine/` and serializes a single result. M3 can test gallery metadata with fixtures until the M4 catalog exists. The live catalog is the single Antigravity-owned `assets/predefined-avatars/catalog.json`, shaped like the gallery response.
- Decode one still PNG/JPEG, enforce byte and decoded-pixel caps before full allocation, reject corrupt, animated or blank input, apply EXIF orientation, convert to sRGB RGBA and strip metadata. Never log bytes, local paths, portraits or base64. Release buffers after the response. No account, object store or training reuse of uploads.
- `ml/` imports the same framing, projection and verifier as serving. Training, teachers and model acquisition never run in the request path. V2 can move local inference to Tauri v2 + Rust `ort` or browser `onnxruntime-web` after fixture parity. Retain v1 wherever v2 runs.

## Stage A · v1 deterministic engine

| Step | Operation | Contract |
| --- | --- | --- |
| 1 | Optional foreground cutout | Preserve valid input alpha. When requested, try BiRefNet lite (512×512 FP16 ONNX, MIT), then IS-Net general-use (CPU, Apache-2.0 candidate) on missing GPU, invalid, constant or non-finite mask. Intersect with source coverage. If both fail, use valid existing transparency or return a recoverable cutout error. Never invent an icon background. |
| 2 | Smart framing | OpenCV YuNet on CPU (`face_detection_yunet_2023mar.onnx`, ~340 KB target, MIT). For enabled avatars, choose the largest face, then the one nearest center, then top-left. Frame head and shoulders inside the square and clamp at edges. Missing weights or no face gives centered cover crop. Apply the same transform to the mask. Contain icons with margin. Center-cover scenes. |
| 3 | Simplification | Edge-preserving smoothing then PixelOE contrast-aware outline expansion. Preserve eyes, mouth and silhouette. Work on visible RGB, extend edge color under the mask to avoid dark halos. This is the only stage the student replaces. |
| 4 | Native collapse | PixelOE LAB contrast-aware downsampling to exactly W×H at 1×. Reduce coverage on the same grid. Ignore tile padding. Use LAB here only for local contrast. |
| 5 | Hard projection | Apply the [five invariants](SYSTEM_SPEC.md#five-export-invariants). Threshold coverage, resolve fill, choose ≤K locked or adaptive colors, optionally perturb lightness with Bayer 4×4, snap by Euclidean ΔE_ok, then apply optional 1 px sel-out within budget. |
| 6 | Verify and export | Derive N× exclusively from native nearest-neighbor replication. Verify dimensions, every block against native, opaque palette membership/count and alpha on both images. Emit synchronized PNGs, .hex colors, JSON manifest and telemetry together. Failed deterministic invariants return an error without partial assets. |

Keep preset routing in the engine. Load the approved DuoKhata-32 table from `assets/palettes/duokhata-32.json` so brand color revisions require only a data-file change. The API rejects invalid combinations before inference. GET /api/v1/health reports loaded capability, including missing optional models. Absence of a student is normal in v1.

## Stage B · v2 local student

Use NAFNet-Small (MIT architecture, width 24, encoder depths [1,1,2,8], target 4.46M parameters and ~8.5 MB FP16 ONNX). Keep LayerNorm and the final RGB head FP32. Measure actual parameters, file size and latency on export. Preserve aspect ratio by fitting the framed input into a padded 256² or 512² working canvas and undo the pad before stage 4. Predict simplified RGB only. The mask, framing and projection remain deterministic.

### Four visual guardrails

1. **Structural anchoring.** Offline condition a compatible teacher with a T2I-Adapter edge map from the same source. At runtime a deterministic feed-forward student preserves spatial correspondence. No prompts, text RAG or sampling in serving.
2. **Visual Style-RAG.** Curate 20–100 cleared DuoKhata examples tagged by category, shading and palette. Retrieve by preset and visual similarity offline. Transfer style cues without reusing identity or pose. Compress into AdaIN or FiLM preset conditioning. Keep the exemplar bank offline.
3. **Hard mathematical projection.** Both branches share stages 4–6. The network cannot select output geometry, generate alpha, add shades or bypass Oklab clamping.
4. **Runtime fidelity.** Compare the candidate to the same framed source using the [SSIM protocol](SYSTEM_SPEC.md#runtime-gate). Require finite SSIM at or above the preset floor, exact block uniformity, ≤K legal colors and binary alpha. On exception, invalid tensors, drift or any failed check discard the entire neural result and rerun v1 from stage 3 once. Recheck v1 and regenerate all artifacts and telemetry. No fallback recursion.

Report `v1_deterministic` for an ordinary v1 request, `v2_neural` for accepted student output and `v1_fallback` after an attempted v2 fails. Model selection is server-side. No client field or schema change is needed.

### M6 training and release

Use host [google-colab-cli](https://github.com/googlecolab/google-colab-cli) and the user’s Google AI Pro included 200 Colab Compute Units/month for multi-file upload and L4/T4 execution. Always run `colab stop` in cleanup, even after failure, then confirm the session is absent. Never allocate before TASK-06. This avoids depending on dynamic MCP tool refresh ([openai/codex#10105](https://github.com/openai/codex/issues/10105)). Check CLI version, authorized compute and quota first. The sandbox cannot spend credits. Stop only the session created for this job, even on failure, and verify it disappears from `colab sessions`.

- Deduplicate by exact decoded pixel hashes and group by source identity before train, validation and test splits. Target 5,000 filtered pairs across portraits, objects and scenes. Track per-image source, rights, split, teacher, adapter, seed and hashes. Never train on registration photos. Pair `Y_clean` is produced by the existing deterministic v1 framing, native-grid collapse, Oklab palette projection and export gates.
- Use [SDXL-Lightning](https://huggingface.co/ByteDance/SDXL-Lightning) (verified Open RAIL++-M required) with compatible T2I-Adapter, or [FLUX.1-schnell](https://huggingface.co/black-forest-labs/FLUX.1-schnell) (Apache-2.0) with separately verified compatible conditioning. Do not assume adapters interchange. Clean teacher output through native collapse and projection. Reject duplicates, structural drift and invariant failures. Use integer crops, flips and palette-safe shifts.
- Optimize `10 Oklab-L1 + 2 LPIPS + 0.5 PatchGAN + 1.5 Sobel + 0.5 STE-Palette` with AdamW, initial LR 2e-4, cosine decay, batch 16, 50–100 epochs as starting targets (Data §4). No ImageNet-derived perceptual backbone. Require cleared LPIPS weights and training lineage or block M6.
- Export opset ≥14, check with `onnx.checker.check_model`, compare held-out tensors against PyTorch and report size, drift, per-preset SSIM calibration and portrait LPIPS against v1. Require improvement on paired held-out portrait targets and all hard gates. No trained student is promoted on size alone.

## Commercial license firewall

The project allowlist is **MIT, Apache-2.0, BSD, CC0 and verified Open RAIL++-M**. For M6 source photos only, the CTO explicitly permits Open Images V7 images carrying an individually verified **CC-BY-2.0** license. Each such image must record its direct source URL, image ID, attribution and per-image license evidence; Open Images annotations are excluded. No other CC-BY-only data is allowed. Exclude unverified derivatives and bundled fonts outside this list. Original project assets require recorded rights and an allowed license before release.

**Always banned** in training, examples, dependencies, weights and distribution, including derivatives: RMBG-1.4/2.0/3.0, AnimeGANv2/v3, WuZongWei6/Pixelization, FFHQ, CelebA, ImageNet and `nerijs/pixel-art-xl`.

Review code, pretrained weights, ONNX conversions, adapters, training data, palettes and art separately. Record upstream URL, exact revision and digest, license evidence, notices, use restrictions and provenance before use. Missing clearance blocks that component. Preserve required notices and Open RAIL++-M use restrictions. A repository license alone cannot clear a checkpoint. Model names and sizes here are targets from Data. Check each artifact before approval.

Review starting points include [YuNet](https://github.com/opencv/opencv_zoo/tree/main/models/face_detection_yunet), [BiRefNet](https://github.com/ZhengPeng7/BiRefNet), [IS-Net](https://github.com/xuebinqin/DIS), [PixelOE](https://github.com/KohakuBlueleaf/PixelOE) and [NAFNet](https://github.com/megvii-research/NAFNet/blob/main/LICENSE).
