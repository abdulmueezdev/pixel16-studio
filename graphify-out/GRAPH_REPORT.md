# Graph Report - pixel16-studio  (2026-12-29)

## Corpus Check
- 100 files · ~84,540 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 18 file(s) not represented in the graph (top: (none) 16, .example 2)

## Summary
- 1058 nodes · 2526 edges · 58 communities (52 shown, 6 thin omitted)
- Extraction: 99% EXTRACTED · 1% INFERRED · 0% AMBIGUOUS · INFERRED: 36 edges (avg confidence: 0.86)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `5d660bd7`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- test_neural_gate.py
- main.py
- vite.config.ts
- TASK-01.json
- App.tsx
- TASK-03.json
- json
- main.rs
- train_student.py
- test_engine.py
- NAFNetSmall
- pixel16-decode
- compilerOptions
- verified
- test_detect.py
- framing.py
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
- predefinedAvatarsStaticPlugin
- test_ml_pipeline.py
- NAFNetSmall
- App
- App
- PixelStage
- stage_colab.py
- losses.py
- collapse
- pixel16-decode
- App.tsx
- vitest
- color.py
- @reticlehq/react
- lpips_factory.py
- @testing-library/jest-dom
- tsconfig.json
- pixel16-decode
- test_smoke_prep.py
- load_teacher
- gen_pairs.py
- PairTarDataset
- brand
- remote_weights.py
- neural.py
- TASK-C1.json
- TASK-C2.json
- TASK-C3.json
- test_api.py
- TASK-08.json
- test_edge_cases.py
- stage_colab.py

## God Nodes (most connected - your core abstractions)
1. `check()` - 27 edges
2. `App()` - 27 edges
3. `convert()` - 25 edges
4. `fixture()` - 24 edges
5. `post()` - 22 edges
6. `PairTarDataset` - 21 edges
7. `generate_pairs()` - 21 edges
8. `NAFNetSmall` - 20 edges
9. `train()` - 20 edges
10. `preflight()` - 19 edges

## Surprising Connections (you probably didn't know these)
- `test_replicate_padding_prevents_pink_synthetic_portrait_border()` --uses--> `LayerNorm2d`  [INFERRED]
  tests/test_ml_pipeline.py → ml/model.py
- `test_tables()` --indirect_call--> `adaptive()`  [INFERRED]
  tests/test_engine.py → engine/color.py
- `process()` --calls--> `subject()`  [EXTRACTED]
  api/main.py → engine/detect.py
- `test_recovery()` --uses--> `CutoutUnavailable`  [INFERRED]
  tests/test_framing.py → engine/framing.py
- `test_orientation_before_detector()` --calls--> `Models`  [EXTRACTED]
  tests/test_edge_cases.py → engine/framing.py

## Import Cycles
- None detected.

## Communities (58 total, 6 thin omitted)

### Community 0 - "test_neural_gate.py"
Cohesion: 0.21
Nodes (13): load_student(), check(), assert_fallback(), post_gate(), student_graph(), test_exact_floor_and_next_float_below(), test_icon_routes_v1_by_default_and_honors_override(), test_invariant_rejection_and_failed_retry() (+5 more)

### Community 1 - "main.py"
Cohesion: 0.08
Nodes (17): convert(), error(), gallery(), health(), palettes(), process(), Studio, _animation_chunks() (+9 more)

### Community 2 - "vite.config.ts"
Cohesion: 0.13
Nodes (8): @playwright/test, @reticlehq/vite-plugin, @playwright/test@^1.50.0, @reticlehq/vite-plugin@4.3.0, CATALOG_PATH, TEST_PNG_PATH, AVATAR_DIR, __dirname

### Community 3 - "TASK-01.json"
Cohesion: 0.16
Nodes (19): @base-ui/react, AppProps, AvatarGallery(), AvatarGalleryProps, formatBytes(), PhotoDropzone(), PhotoDropzoneProps, RegistrationReceipt() (+11 more)

### Community 4 - "App.tsx"
Cohesion: 0.19
Nodes (19): ConvertControls(), ConvertControlsProps, getLockedSwatches(), SwitchRow(), SwitchRowProps, StudioHeaderProps, PresetSpec, ApiMode (+11 more)

### Community 5 - "TASK-03.json"
Cohesion: 0.15
Nodes (27): handleConvert(), ApiClientError, apiUrl(), convertImage(), DEFAULT_API_BASE_URL, differsFromSample(), displayApiTarget(), fetchHealth() (+19 more)

### Community 6 - "json"
Cohesion: 0.13
Nodes (16): forge_candidate(), generate(), main(), mannequin(), validate_generation_plan(), main(), sha256_file(), verify_artifact_manifest() (+8 more)

### Community 7 - "main.rs"
Cohesion: 0.11
Nodes (24): eslint, jsdom, tailwindcss, @testing-library/react, @testing-library/user-event, @types/node, @types/react, @types/react-dom (+16 more)

### Community 8 - "train_student.py"
Cohesion: 0.15
Nodes (9): _as_rgb(), _augment(), _autocast(), evaluate(), _palette_accuracy(), _palette_promotion_gate(), _palette_tensor(), _project_and_ssim() (+1 more)

### Community 9 - "test_engine.py"
Cohesion: 0.18
Nodes (21): convert(), encode(), hex_file(), verify(), ssim(), test_avatar_64_max_colors_24(), decode(), fixture() (+13 more)

### Community 10 - "NAFNetSmall"
Cohesion: 0.15
Nodes (3): LayerNorm2d, NAFBlock, PresetFiLM

### Community 11 - "pixel16-decode"
Cohesion: 0.10
Nodes (20): compilerOptions, allowImportingTsExtensions, isolatedModules, jsx, lib, module, moduleDetection, moduleResolution (+12 more)

### Community 13 - "verified"
Cohesion: 0.20
Nodes (3): verified(), verify_file(), fetch()

### Community 14 - "test_detect.py"
Cohesion: 0.13
Nodes (14): record(), subject(), Models, _portrait_with_face(), test_face_precedes_segmentation(), unexpected(), test_no_dominant_subject(), test_nonportrait_bytes_independent_of_models() (+6 more)

### Community 15 - "framing.py"
Cohesion: 0.13
Nodes (18): grid_dimensions(), _contain(), _cutout(), CutoutUnavailable, prepare(), prepare_with_roi(), render(), _rescue_dark_hair() (+10 more)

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
Cohesion: 0.15
Nodes (20): _portrait(), pixel_hash(), _render_v1(), _split_for(), validate_manifest_coverage(), _assign_and_interleave(), _assign_and_interleave_medium(), _build_hf_manifests() (+12 more)

### Community 27 - "test_ml_pipeline.py"
Cohesion: 0.27
Nodes (11): _dir_manifest(), _group_for_split(), _make_source_pair(), MismatchTeacher, SameIdentity, SameTeacher, _source_entry(), test_max_pairs_and_max_attempts_budget_caps() (+3 more)

### Community 28 - "NAFNetSmall"
Cohesion: 0.14
Nodes (9): export_model(), _fp16_convolution_weights(), main(), _prepare_canvas(), NAFNetSmall, parameter_count(), test_nafnet_small_parameters_and_preset_shapes(), test_replicate_padding_prevents_pink_synthetic_portrait_border() (+1 more)

### Community 29 - "App"
Cohesion: 0.15
Nodes (18): handlePaletteChange(), handlePresetChange(), handleSelectFile(), ACCEPTED_IMAGE_TYPES, ALL_PALETTE_IDS, clamp(), clampMaxColorsForPalette(), createDefaultParams() (+10 more)

### Community 30 - "App"
Cohesion: 0.15
Nodes (10): vitest, App(), emitRegistration(), handleConfirmCustom(), handleConfirmPredefined(), getBundledPalettes(), resolveInitialApiMode(), COPY (+2 more)

### Community 31 - "PixelStage"
Cohesion: 0.22
Nodes (9): clsx, react-dom, tailwind-merge, dependencies, @base-ui/react@^1.0.0, clsx@^2.1.1, react@^19.0.0, react-dom@^19.0.0 (+1 more)

### Community 32 - "stage_colab.py"
Cohesion: 0.22
Nodes (8): @eslint/js, eslint-plugin-react-hooks, eslint-plugin-react-refresh, typescript-eslint, @eslint/js@^9.22.0, eslint-plugin-react-hooks@^5.1.0, eslint-plugin-react-refresh@^0.4.19, typescript-eslint@^8.26.0

### Community 33 - "losses.py"
Cohesion: 0.26
Nodes (9): distillation_loss(), oklab_l1(), palette_ste_loss(), patchgan_discriminator_loss(), patchgan_generator_loss(), rgb_to_oklab(), sobel_l1(), _srgb_to_linear() (+1 more)

### Community 34 - "collapse"
Cohesion: 0.29
Nodes (5): predict(), area(), collapse(), _native_input(), test_coverage()

### Community 35 - "pixel16-decode"
Cohesion: 0.25
Nodes (8): scripts, build, dev, lint, preview, test, test:e2e, typecheck

### Community 36 - "App.tsx"
Cohesion: 0.19
Nodes (16): react, engineBadgeClass(), formatEngineLabel(), PixelStage(), handleDownload1x(), handleDownloadHex(), handleDownloadManifest(), handleDownloadNx() (+8 more)

### Community 37 - "vitest"
Cohesion: 0.40
Nodes (4): @tailwindcss/vite, @vitejs/plugin-react, @tailwindcss/vite@^4.1.0, @vitejs/plugin-react@^4.3.4

### Community 38 - "color.py"
Cohesion: 0.14
Nodes (15): adaptive(), brand(), linear(), nearest(), oklab(), project(), srgb(), _cel_smooth() (+7 more)

### Community 39 - "@reticlehq/react"
Cohesion: 0.40
Nodes (4): @reticlehq/react, @reticlehq/react@4.3.0, ImportMeta, ImportMetaEnv

### Community 40 - "lpips_factory.py"
Cohesion: 0.29
Nodes (5): _gabor_3x3(), _mixing_weights(), MultiScalePerceptualNet, _normalize_kernel(), _stage1_weights()

### Community 44 - "test_smoke_prep.py"
Cohesion: 0.12
Nodes (15): build_multiscale_perceptual_features(), write_cleanroom_lpips_bundle(), canny_edges(), load_lpips(), verify_lpips_bundle(), test_lpips_manifest_validation_and_factory_allowlist(), _group_for_split(), test_canny_edges_deterministic_opaque_and_transparent() (+7 more)

### Community 45 - "load_teacher"
Cohesion: 0.24
Nodes (3): load_teacher(), SDXLLightningAdapterTeacher, verify_directory_manifest()

### Community 46 - "gen_pairs.py"
Cohesion: 0.13
Nodes (15): DINOv2IdentityFloor, generate_pairs(), _load_rgba(), main(), _native_identity_ssim(), _nonempty_str(), _resolve_asset(), validate_source_geometry() (+7 more)

### Community 47 - "PairTarDataset"
Cohesion: 0.14
Nodes (3): _render_samples(), Pair, PairTarDataset

### Community 48 - "brand"
Cohesion: 0.13
Nodes (11): LPIPSFeatureDistance, PatchDiscriminator, main(), test_all_five_loss_terms_backpropagate_finite_gradients(), test_cpu_one_step_and_fp16_onnx_runtime_parity(), test_pair_tar_dataset_indexes_once_and_reuses_handle(), test_sparse_ssim_and_nonfinite_rejection(), test_training_loop_reports_real_v1_baseline_and_parity() (+3 more)

### Community 49 - "remote_weights.py"
Cohesion: 0.18
Nodes (7): main(), ensure_job_weights(), ensure_remote_artifact(), ensure_remote_directory(), _safe_rel_path(), _stream_verified(), validate_remote_manifest()

### Community 50 - "neural.py"
Cohesion: 0.18
Nodes (6): _adapter(), _bilinear_rgb(), _faces(), load_models(), _mask(), _session()

### Community 51 - "TASK-C1.json"
Cohesion: 0.12
Nodes (15): acceptanceCriteria, category, dependencies, description, execution, flows, id, milestone (+7 more)

### Community 52 - "TASK-C2.json"
Cohesion: 0.12
Nodes (15): acceptanceCriteria, category, dependencies, description, execution, flows, id, milestone (+7 more)

### Community 53 - "TASK-C3.json"
Cohesion: 0.12
Nodes (15): acceptanceCriteria, category, dependencies, description, execution, flows, id, milestone (+7 more)

### Community 54 - "test_api.py"
Cohesion: 0.13
Nodes (13): chunk(), circle_models(), image(), post(), test_conversion(), test_convert_concurrency_limit(), test_inputs(), test_invalid_requests() (+5 more)

### Community 55 - "TASK-08.json"
Cohesion: 0.12
Nodes (15): acceptanceCriteria, category, dependencies, description, execution, flows, id, milestone (+7 more)

### Community 56 - "test_edge_cases.py"
Cohesion: 0.32
Nodes (11): decode(), encoded(), marked(), test_color_inputs(), test_grid(), test_invalid_inputs(), test_nearest(), test_orientation_before_detector() (+3 more)

## Knowledge Gaps
- **1 isolated node(s):** `pixel16-decode`
  These have ≤1 connection - possible missing edges. (Counts symbols only; 453 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **6 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `@base-ui/react` connect `TASK-01.json` to `PixelStage`, `App.tsx`, `App.tsx`, `main.rs`?**
  _High betweenness centrality (0.011) - this node is a cross-community bridge._
- **What connects `pixel16-decode` to the rest of the system?**
  _1 weakly-connected nodes found - possible missing edges._
- **Should `main.py` be split into smaller, more focused modules?**
  _Cohesion score 0.07751937984496124 - nodes in this community are weakly interconnected._
- **Why does `PairTarDataset` connect `PairTarDataset` to `train_student.py`, `brand`, `remote_weights.py`, `test_ml_pipeline.py`, `NAFNetSmall`?**
  _High betweenness centrality (0.010) - this node is a cross-community bridge._
- **Should `vite.config.ts` be split into smaller, more focused modules?**
  _Cohesion score 0.13333333333333333 - nodes in this community are weakly interconnected._
- **Why does `vitest` connect `App` to `App`, `vitest`, `TASK-03.json`, `main.rs`?**
  _High betweenness centrality (0.008) - this node is a cross-community bridge._
- **Should `TASK-03.json` be split into smaller, more focused modules?**
  _Cohesion score 0.14583333333333334 - nodes in this community are weakly interconnected._