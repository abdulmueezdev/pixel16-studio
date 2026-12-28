# Graph Report - pixel16-studio  (2026-12-29)

## Corpus Check
- 86 files · ~77,047 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 18 file(s) not represented in the graph (top: (none) 16, .example 2)

## Summary
- 955 nodes · 2185 edges · 55 communities (49 shown, 6 thin omitted)
- Extraction: 99% EXTRACTED · 1% INFERRED · 0% AMBIGUOUS · INFERRED: 28 edges (avg confidence: 0.86)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `ba566149`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- test_api.py
- main.py
- _gabor_3x3
- TASK-01.json
- App.tsx
- TASK-03.json
- json
- main.rs
- train_student.py
- test_engine.py
- LayerNorm2d
- pixel16-decode
- compilerOptions
- neural.py
- numpy
- test_framing.py
- vite.config.ts
- devDependencies
- dependencies
- eslint.config.js
- package.json
- scripts
- vitest
- @tailwindcss/vite
- devDependencies
- prepare_smoke_sources.py
- vite.config.ts
- test_ml_pipeline.py
- export_onnx.py
- App
- vitest
- PixelStage
- stage_colab.py
- losses.py
- TarFile
- pixel16-decode
- PixelStage
- vitest
- App.tsx
- @reticlehq/react
- framing.py
- @testing-library/jest-dom
- tsconfig.json
- pixel16-decode
- test_smoke_prep.py
- hashlib
- gen_pairs.py
- PairTarDataset
- brand
- remote_weights.py
- colab_job.py
- TASK-C1.json
- TASK-C2.json
- TASK-C3.json
- test_generate_pairs_rejects_degenerate_output_and_honors_custom_floors

## God Nodes (most connected - your core abstractions)
1. `App()` - 27 edges
2. `convert()` - 22 edges
3. `PairTarDataset` - 21 edges
4. `generate_pairs()` - 21 edges
5. `fixture()` - 20 edges
6. `train()` - 19 edges
7. `compilerOptions` - 19 edges
8. `preflight()` - 18 edges
9. `NAFNetSmall` - 17 edges
10. `cn()` - 17 edges

## Surprising Connections (you probably didn't know these)
- `test_recovery()` --uses--> `CutoutUnavailable`  [INFERRED]
  tests/test_framing.py → engine/framing.py
- `process()` --indirect_call--> `adaptive()`  [INFERRED]
  api/main.py → engine/color.py
- `test_training_loop_reports_real_v1_baseline_and_parity()` --calls--> `NAFNetSmall`  [EXTRACTED]
  tests/test_ml_pipeline.py → ml/model.py
- `no_local_files()` --calls--> `Models`  [EXTRACTED]
  tests/test_neural_gate.py → engine/framing.py
- `test_icon_routes_v1_by_default_and_honors_override()` --calls--> `Models`  [EXTRACTED]
  tests/test_neural_gate.py → engine/framing.py

## Import Cycles
- None detected.

## Communities (55 total, 6 thin omitted)

### Community 0 - "test_api.py"
Cohesion: 0.11
Nodes (23): check(), chunk(), circle_models(), image(), post(), test_avatar_64_max_colors_24(), test_conversion(), test_convert_concurrency_limit() (+15 more)

### Community 1 - "main.py"
Cohesion: 0.09
Nodes (15): convert(), error(), gallery(), health(), palettes(), process(), Studio, bounded() (+7 more)

### Community 2 - "_gabor_3x3"
Cohesion: 0.29
Nodes (5): _gabor_3x3(), _mixing_weights(), MultiScalePerceptualNet, _normalize_kernel(), _stage1_weights()

### Community 3 - "TASK-01.json"
Cohesion: 0.13
Nodes (24): ConvertControls(), getLockedSwatches(), SwitchRow(), SwitchRowProps, formatBytes(), PhotoDropzone(), PhotoDropzoneProps, RegistrationReceipt() (+16 more)

### Community 4 - "App.tsx"
Cohesion: 0.17
Nodes (18): ConvertControlsProps, ACCEPTED_IMAGE_TYPES, ALL_PALETTE_IDS, MAX_IMAGE_PIXELS, PRESET_SPECS, PresetSpec, RESTRICTED_PALETTE_IDS, SCALE_FACTORS (+10 more)

### Community 5 - "TASK-03.json"
Cohesion: 0.14
Nodes (28): handleConvert(), ApiClientError, apiUrl(), convertImage(), DEFAULT_API_BASE_URL, differsFromSample(), displayApiTarget(), fetchHealth() (+20 more)

### Community 6 - "json"
Cohesion: 0.26
Nodes (7): validate_manifest_coverage(), validate_source_geometry(), main(), _path(), preflight(), _verify_dir_or_remote(), main()

### Community 7 - "main.rs"
Cohesion: 0.13
Nodes (15): eslint, jsdom, tailwindcss, @types/node, @types/react, @types/react-dom, typescript, devDependencies (+7 more)

### Community 8 - "train_student.py"
Cohesion: 0.16
Nodes (9): _as_rgb(), _augment(), _autocast(), evaluate(), main(), _palette_accuracy(), _palette_tensor(), _project_and_ssim() (+1 more)

### Community 9 - "test_engine.py"
Cohesion: 0.23
Nodes (16): convert(), encode(), hex_file(), verify(), decode(), fixture(), options(), test_adaptive() (+8 more)

### Community 10 - "LayerNorm2d"
Cohesion: 0.15
Nodes (3): LayerNorm2d, NAFBlock, PresetFiLM

### Community 11 - "pixel16-decode"
Cohesion: 0.10
Nodes (20): compilerOptions, allowImportingTsExtensions, isolatedModules, jsx, lib, module, moduleDetection, moduleResolution (+12 more)

### Community 13 - "neural.py"
Cohesion: 0.12
Nodes (12): _resize(), _adapter(), _bilinear_rgb(), _faces(), load_models(), load_student(), predict(), _mask() (+4 more)

### Community 14 - "numpy"
Cohesion: 0.15
Nodes (13): adaptive(), linear(), nearest(), oklab(), project(), srgb(), area(), _cel_smooth() (+5 more)

### Community 15 - "test_framing.py"
Cohesion: 0.18
Nodes (13): Models, render(), ssim(), face(), test_avatar_cutout_64_sel_out(), test_framed_calibration(), measure(), test_lite_and_contain() (+5 more)

### Community 16 - "vite.config.ts"
Cohesion: 0.11
Nodes (17): compilerOptions, allowImportingTsExtensions, isolatedModules, lib, module, moduleDetection, moduleResolution, noEmit (+9 more)

### Community 17 - "devDependencies"
Cohesion: 0.12
Nodes (15): acceptanceCriteria, category, dependencies, description, execution, flows, id, milestone (+7 more)

### Community 18 - "dependencies"
Cohesion: 0.12
Nodes (15): acceptanceCriteria, category, dependencies, description, execution, flows, id, milestone (+7 more)

### Community 19 - "eslint.config.js"
Cohesion: 0.12
Nodes (15): acceptanceCriteria, category, dependencies, description, execution, flows, id, milestone (+7 more)

### Community 20 - "package.json"
Cohesion: 0.12
Nodes (15): acceptanceCriteria, category, dependencies, description, execution, flows, id, milestone (+7 more)

### Community 21 - "scripts"
Cohesion: 0.12
Nodes (15): acceptanceCriteria, category, dependencies, description, execution, flows, id, milestone (+7 more)

### Community 22 - "vitest"
Cohesion: 0.12
Nodes (15): acceptanceCriteria, category, dependencies, description, execution, flows, id, milestone (+7 more)

### Community 23 - "@tailwindcss/vite"
Cohesion: 0.12
Nodes (15): acceptanceCriteria, category, dependencies, description, execution, flows, id, milestone (+7 more)

### Community 24 - "devDependencies"
Cohesion: 0.12
Nodes (15): acceptanceCriteria, category, dependencies, description, execution, flows, id, milestone (+7 more)

### Community 25 - "prepare_smoke_sources.py"
Cohesion: 0.18
Nodes (17): pixel_hash(), _render_v1(), _assign_and_interleave(), _assign_and_interleave_medium(), _build_hf_manifests(), canny_edges(), _canny_single(), _crop_fit() (+9 more)

### Community 26 - "vite.config.ts"
Cohesion: 0.11
Nodes (10): @playwright/test, @reticlehq/vite-plugin, @playwright/test@^1.50.0, @reticlehq/vite-plugin@4.3.0, CATALOG_PATH, TEST_PNG_PATH, AVATAR_DIR, __dirname (+2 more)

### Community 27 - "test_ml_pipeline.py"
Cohesion: 0.23
Nodes (10): _dir_manifest(), _group_for_split(), _make_source_pair(), MismatchTeacher, SameIdentity, SameTeacher, _source_entry(), test_max_pairs_and_max_attempts_budget_caps() (+2 more)

### Community 28 - "export_onnx.py"
Cohesion: 0.16
Nodes (8): export_model(), _fp16_convolution_weights(), main(), _prepare_canvas(), NAFNetSmall, parameter_count(), test_cpu_one_step_and_fp16_onnx_runtime_parity(), test_nafnet_small_parameters_and_preset_shapes()

### Community 29 - "App"
Cohesion: 0.14
Nodes (15): App(), emitRegistration(), handleConfirmCustom(), handleConfirmPredefined(), handlePaletteChange(), handlePresetChange(), handleSelectFile(), resolveInitialApiMode() (+7 more)

### Community 30 - "vitest"
Cohesion: 0.29
Nodes (6): @testing-library/react, @testing-library/user-event, vitest, @testing-library/react@^16.2.0, @testing-library/user-event@^14.6.0, vitest@^3.0.8

### Community 31 - "PixelStage"
Cohesion: 0.18
Nodes (13): clsx, react-dom, tailwind-merge, dependencies, @base-ui/react@^1.0.0, clsx@^2.1.1, react@^19.0.0, react-dom@^19.0.0 (+5 more)

### Community 32 - "stage_colab.py"
Cohesion: 0.22
Nodes (8): @eslint/js, eslint-plugin-react-hooks, eslint-plugin-react-refresh, typescript-eslint, @eslint/js@^9.22.0, eslint-plugin-react-hooks@^5.1.0, eslint-plugin-react-refresh@^0.4.19, typescript-eslint@^8.26.0

### Community 33 - "losses.py"
Cohesion: 0.20
Nodes (10): distillation_loss(), LPIPSFeatureDistance, oklab_l1(), palette_ste_loss(), patchgan_discriminator_loss(), patchgan_generator_loss(), rgb_to_oklab(), sobel_l1() (+2 more)

### Community 35 - "pixel16-decode"
Cohesion: 0.25
Nodes (8): scripts, build, dev, lint, preview, test, test:e2e, typecheck

### Community 36 - "PixelStage"
Cohesion: 0.33
Nodes (9): engineBadgeClass(), formatEngineLabel(), PixelStage(), handleDownload1x(), handleDownloadHex(), handleDownloadManifest(), handleDownloadNx(), base64ToBlob() (+1 more)

### Community 37 - "vitest"
Cohesion: 0.40
Nodes (4): @tailwindcss/vite, @vitejs/plugin-react, @tailwindcss/vite@^4.1.0, @vitejs/plugin-react@^4.3.4

### Community 38 - "App.tsx"
Cohesion: 0.23
Nodes (14): @base-ui/react, react, AppProps, AvatarGallery(), AvatarGalleryProps, PixelStageProps, ZOOM_OPTIONS, parseGridSize() (+6 more)

### Community 39 - "@reticlehq/react"
Cohesion: 0.40
Nodes (4): @reticlehq/react, @reticlehq/react@4.3.0, ImportMeta, ImportMetaEnv

### Community 40 - "framing.py"
Cohesion: 0.17
Nodes (10): _contain(), _cutout(), CutoutUnavailable, _portrait(), _portrait_with_face(), prepare(), prepare_with_roi(), _rescue_dark_hair() (+2 more)

### Community 44 - "test_smoke_prep.py"
Cohesion: 0.13
Nodes (12): _split_for(), build_multiscale_perceptual_features(), write_cleanroom_lpips_bundle(), _nms_faces(), _group_for_split(), test_canny_edges_deterministic_opaque_and_transparent(), test_cleanroom_lpips_bundle_loads_and_backprops_all_preset_sizes(), test_nms_faces_merges_overlapping_detections() (+4 more)

### Community 45 - "hashlib"
Cohesion: 0.21
Nodes (5): load_teacher(), SDXLLightningAdapterTeacher, sha256_file(), verify_artifact_manifest(), verify_directory_manifest()

### Community 46 - "gen_pairs.py"
Cohesion: 0.15
Nodes (12): DINOv2IdentityFloor, generate_pairs(), _load_rgba(), main(), _native_identity_ssim(), _native_input(), _nonempty_str(), _resolve_asset() (+4 more)

### Community 47 - "PairTarDataset"
Cohesion: 0.14
Nodes (3): _render_samples(), Pair, PairTarDataset

### Community 48 - "brand"
Cohesion: 0.15
Nodes (9): brand(), PatchDiscriminator, test_all_five_loss_terms_backpropagate_finite_gradients(), test_pair_tar_dataset_indexes_once_and_reuses_handle(), test_sparse_ssim_and_nonfinite_rejection(), test_training_loop_reports_real_v1_baseline_and_parity(), __init__(), TinyLPIPSFeatures (+1 more)

### Community 49 - "remote_weights.py"
Cohesion: 0.27
Nodes (6): ensure_job_weights(), ensure_remote_artifact(), ensure_remote_directory(), _safe_rel_path(), _stream_verified(), validate_remote_manifest()

### Community 50 - "colab_job.py"
Cohesion: 0.15
Nodes (5): main(), load_lpips(), verify_lpips_bundle(), fetch(), test_lpips_manifest_validation_and_factory_allowlist()

### Community 51 - "TASK-C1.json"
Cohesion: 0.12
Nodes (15): acceptanceCriteria, category, dependencies, description, execution, flows, id, milestone (+7 more)

### Community 52 - "TASK-C2.json"
Cohesion: 0.12
Nodes (15): acceptanceCriteria, category, dependencies, description, execution, flows, id, milestone (+7 more)

### Community 53 - "TASK-C3.json"
Cohesion: 0.12
Nodes (15): acceptanceCriteria, category, dependencies, description, execution, flows, id, milestone (+7 more)

## Knowledge Gaps
- **1 isolated node(s):** `pixel16-decode`
  These have ≤1 connection - possible missing edges. (Counts symbols only; 415 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **6 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `PairTarDataset` connect `PairTarDataset` to `train_student.py`, `brand`, `colab_job.py`, `test_ml_pipeline.py`, `export_onnx.py`?**
  _High betweenness centrality (0.012) - this node is a cross-community bridge._
- **What connects `pixel16-decode` to the rest of the system?**
  _1 weakly-connected nodes found - possible missing edges._
- **Should `test_api.py` be split into smaller, more focused modules?**
  _Cohesion score 0.11153846153846154 - nodes in this community are weakly interconnected._
- **Why does `NAFNetSmall` connect `export_onnx.py` to `train_student.py`, `LayerNorm2d`, `brand`, `colab_job.py`, `test_ml_pipeline.py`?**
  _High betweenness centrality (0.008) - this node is a cross-community bridge._
- **Should `main.py` be split into smaller, more focused modules?**
  _Cohesion score 0.08846153846153847 - nodes in this community are weakly interconnected._
- **Why does `@base-ui/react` connect `App.tsx` to `TASK-01.json`, `PixelStage`?**
  _High betweenness centrality (0.008) - this node is a cross-community bridge._
- **Should `TASK-01.json` be split into smaller, more focused modules?**
  _Cohesion score 0.12878787878787878 - nodes in this community are weakly interconnected._