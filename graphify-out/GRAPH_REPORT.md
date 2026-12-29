# Graph Report - pixel16-studio  (2026-12-29)

## Corpus Check
- 118 files · ~99,219 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 17 file(s) not represented in the graph (top: (none) 15, .example 2)

## Summary
- 1202 nodes · 3071 edges · 60 communities (54 shown, 6 thin omitted)
- Extraction: 98% EXTRACTED · 2% INFERRED · 0% AMBIGUOUS · INFERRED: 48 edges (avg confidence: 0.85)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `91a0c16b`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- test_neural_gate.py
- main.py
- @playwright/test
- ConvertControls.tsx
- json
- TASK-03.json
- re
- main.rs
- train_student.py
- test_engine.py
- NAFNetSmall
- pixel16-decode
- compilerOptions
- spatial.py
- test_detect.py
- run_colab_c1.sh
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
- pathlib
- test_ml_pipeline.py
- NAFNetSmall
- presets.ts
- types.ts
- PixelStage
- stage_colab.py
- losses.py
- framing.py
- pixel16-decode
- PixelStage.tsx
- vitest
- color.py
- @reticlehq/react
- @testing-library/jest-dom
- tsconfig.json
- pixel16-decode
- load_lpips
- forge.py
- gen_pairs.py
- PairTarDataset
- DinoPatchDistance
- remote_weights.py
- neural.py
- TASK-C1.json
- TASK-C2.json
- TASK-C3.json
- test_api.py
- TASK-08.json
- json
- App.tsx
- analyze
- render_stages

## God Nodes (most connected - your core abstractions)
1. `check()` - 27 edges
2. `preflight()` - 27 edges
3. `convert()` - 27 edges
4. `fixture()` - 26 edges
5. `screen()` - 24 edges
6. `generate_pairs()` - 24 edges
7. `canny_edges()` - 22 edges
8. `post()` - 22 edges
9. `run()` - 21 edges
10. `PairTarDataset` - 21 edges

## Surprising Connections (you probably didn't know these)
- `allocate()` --indirect_call--> `error()`  [INFERRED]
  tests/test_c1.py → api/main.py
- `test_recovery()` --uses--> `CutoutUnavailable`  [INFERRED]
  tests/test_framing.py → engine/framing.py
- `test_tables()` --indirect_call--> `adaptive()`  [INFERRED]
  tests/test_engine.py → engine/color.py
- `test_c1_sequence_and_caps()` --calls--> `run()`  [EXTRACTED]
  tests/test_c1.py → ml/c1_job.py
- `forge_candidate()` --calls--> `convert()`  [EXTRACTED]
  ml/forge.py → engine/export.py

## Import Cycles
- None detected.

## Communities (60 total, 6 thin omitted)

### Community 0 - "test_neural_gate.py"
Cohesion: 0.10
Nodes (34): decode(), load_student(), check(), chunk(), image(), post(), test_convert_concurrency_limit(), test_inputs() (+26 more)

### Community 1 - "main.py"
Cohesion: 0.09
Nodes (16): convert(), error(), health(), palettes(), process(), Studio, _animation_chunks(), bounded() (+8 more)

### Community 2 - "@playwright/test"
Cohesion: 0.29
Nodes (3): @playwright/test, @playwright/test@^1.50.0, TEST_PNG_PATH

### Community 3 - "ConvertControls.tsx"
Cohesion: 0.14
Nodes (26): AppProps, ConvertControls(), ConvertControlsProps, framingLabel(), getLockedSwatches(), paletteTestId(), SwitchRow(), SwitchRowProps (+18 more)

### Community 4 - "json"
Cohesion: 0.27
Nodes (9): forge_candidate(), _asset(), build_exemplar_bank(), validate_bank_manifest(), validate_sprite_record(), _record(), test_exemplar_bank_and_sprite_export_are_provenance_gated(), test_exemplar_bank_rejects_game_asset_provenance() (+1 more)

### Community 5 - "TASK-03.json"
Cohesion: 0.17
Nodes (22): ApiClientError, apiUrl(), convertImage(), DEFAULT_API_BASE_URL, differsFromSample(), displayApiTarget(), fetchHealth(), fetchJson() (+14 more)

### Community 6 - "re"
Cohesion: 0.15
Nodes (8): allocate_session(), device_config(), generate(), main(), mannequin(), validate_generation_plan(), test_hardware_retry_only_on_503(), test_forge_generation_plan_is_original_and_l4_first()

### Community 7 - "main.rs"
Cohesion: 0.11
Nodes (19): eslint, jsdom, tailwindcss, @testing-library/user-event, @types/node, @types/react, @types/react-dom, typescript (+11 more)

### Community 8 - "train_student.py"
Cohesion: 0.14
Nodes (12): PatchDiscriminator, patchgan_discriminator_loss(), _as_rgb(), _augment(), _autocast(), evaluate(), main(), _palette_accuracy() (+4 more)

### Community 9 - "test_engine.py"
Cohesion: 0.18
Nodes (25): convert(), verify(), collapse(), ssim(), calibrate(), measure(), test_avatar_separation(), decode() (+17 more)

### Community 10 - "NAFNetSmall"
Cohesion: 0.15
Nodes (3): LayerNorm2d, NAFBlock, PresetFiLM

### Community 11 - "pixel16-decode"
Cohesion: 0.10
Nodes (20): compilerOptions, allowImportingTsExtensions, isolatedModules, jsx, lib, module, moduleDetection, moduleResolution (+12 more)

### Community 14 - "test_detect.py"
Cohesion: 0.09
Nodes (21): record(), subject(), Models, _portrait_with_face(), circle_models(), test_neighbor_and_detached_mask(), test_face_precedes_segmentation(), unexpected() (+13 more)

### Community 15 - "run_colab_c1.sh"
Cohesion: 0.52
Nodes (6): cleanup(), download_safe(), parse_balance(), parse_rate(), run_colab_c1.sh script, stop_watchdog()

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
Cohesion: 0.06
Nodes (38): _portrait(), _native_identity_ssim(), pixel_hash(), _render_v1(), _split_for(), validate_manifest_coverage(), build_multiscale_perceptual_features(), _gabor_3x3() (+30 more)

### Community 26 - "pathlib"
Cohesion: 0.16
Nodes (8): sha256_file(), verify_artifact_manifest(), verify_directory_manifest(), screen(), attach(), hero_source(), two_pass(), train()

### Community 27 - "test_ml_pipeline.py"
Cohesion: 0.19
Nodes (13): generate_pairs(), _dir_manifest(), _group_for_split(), _make_source_pair(), MismatchTeacher, SameIdentity, SameTeacher, _source_entry() (+5 more)

### Community 28 - "NAFNetSmall"
Cohesion: 0.13
Nodes (10): export_model(), _fp16_convolution_weights(), main(), _prepare_canvas(), NAFNetSmall, parameter_count(), test_cpu_one_step_and_fp16_onnx_runtime_parity(), test_nafnet_small_parameters_and_preset_shapes() (+2 more)

### Community 29 - "presets.ts"
Cohesion: 0.09
Nodes (33): handlePaletteChange(), handleSelectFile(), ASPECT_BOX, AVATAR_SUBTITLE, AxisStepper(), AxisStepperProps, GridTilePicker(), commitDimensions() (+25 more)

### Community 30 - "types.ts"
Cohesion: 0.16
Nodes (12): @testing-library/react, vitest, COPY, ApiErrorPayload, ConversionManifest, ConversionResponse, ConversionTelemetry, EngineMode (+4 more)

### Community 31 - "PixelStage"
Cohesion: 0.17
Nodes (14): @base-ui/react, clsx, react-dom, tailwind-merge, dependencies, @base-ui/react@^1.0.0, clsx@^2.1.1, react@^19.0.0 (+6 more)

### Community 32 - "stage_colab.py"
Cohesion: 0.22
Nodes (8): @eslint/js, eslint-plugin-react-hooks, eslint-plugin-react-refresh, typescript-eslint, @eslint/js@^9.22.0, eslint-plugin-react-hooks@^5.1.0, eslint-plugin-react-refresh@^0.4.19, typescript-eslint@^8.26.0

### Community 33 - "losses.py"
Cohesion: 0.17
Nodes (10): distillation_loss(), lab_ssim_loss(), LPIPSFeatureDistance, oklab_l1(), palette_ste_loss(), patchgan_generator_loss(), rgb_to_oklab(), _srgb_to_linear() (+2 more)

### Community 34 - "framing.py"
Cohesion: 0.12
Nodes (14): grid_dimensions(), _contain(), _cutout(), CutoutUnavailable, prepare(), prepare_with_roi(), render(), _rescue_dark_hair() (+6 more)

### Community 35 - "pixel16-decode"
Cohesion: 0.25
Nodes (8): scripts, build, dev, lint, preview, test, test:e2e, typecheck

### Community 36 - "PixelStage.tsx"
Cohesion: 0.20
Nodes (19): PixelStage(), PixelStageProps, ZOOM_OPTIONS, downloadArtifact(), engineBadgeClass(), formatEngineLabel(), StageOutputDetails(), StageOutputDetailsProps (+11 more)

### Community 37 - "vitest"
Cohesion: 0.25
Nodes (6): @reticlehq/vite-plugin, @tailwindcss/vite, @vitejs/plugin-react, @reticlehq/vite-plugin@4.3.0, @tailwindcss/vite@^4.1.0, @vitejs/plugin-react@^4.3.4

### Community 38 - "color.py"
Cohesion: 0.13
Nodes (18): adaptive(), brand(), linear(), nearest(), oklab(), project(), srgb(), fit() (+10 more)

### Community 39 - "@reticlehq/react"
Cohesion: 0.40
Nodes (4): @reticlehq/react, @reticlehq/react@4.3.0, ImportMeta, ImportMetaEnv

### Community 44 - "load_lpips"
Cohesion: 0.38
Nodes (3): load_lpips(), verify_lpips_bundle(), test_lpips_manifest_validation_and_factory_allowlist()

### Community 45 - "forge.py"
Cohesion: 0.12
Nodes (15): exemplar_batch(), batch(), face_counter(), count(), silhouette(), template(), training_rows(), remove_key() (+7 more)

### Community 46 - "gen_pairs.py"
Cohesion: 0.17
Nodes (9): main(), DINOv2IdentityFloor, main(), _nonempty_str(), _resolve_asset(), validate_source_row(), verify_dinov2_bundle(), _verify_source() (+1 more)

### Community 47 - "PairTarDataset"
Cohesion: 0.15
Nodes (3): _render_samples(), Pair, PairTarDataset

### Community 48 - "DinoPatchDistance"
Cohesion: 0.17
Nodes (9): DinoPatchDistance, test_all_five_loss_terms_backpropagate_finite_gradients(), test_frozen_patch_schedule(), test_pair_tar_dataset_indexes_once_and_reuses_handle(), test_sparse_ssim_and_nonfinite_rejection(), test_training_loop_reports_real_v1_baseline_and_parity(), __init__(), TinyEncoder (+1 more)

### Community 49 - "remote_weights.py"
Cohesion: 0.17
Nodes (11): ensure_job_weights(), ensure_recipe_weights(), ensure_remote_artifact(), ensure_remote_directory(), _safe_rel_path(), _stream_verified(), validate_remote_manifest(), verify_pins() (+3 more)

### Community 50 - "neural.py"
Cohesion: 0.07
Nodes (18): _adapter(), _bilinear_rgb(), _faces(), load_models(), _mask(), _session(), verified(), verify_file() (+10 more)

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
Cohesion: 0.20
Nodes (5): encode(), hex_file(), test_avatar_64_max_colors_24(), test_conversion(), test_legacy_bytes()

### Community 55 - "TASK-08.json"
Cohesion: 0.12
Nodes (15): acceptanceCriteria, category, dependencies, description, execution, flows, id, milestone (+7 more)

### Community 57 - "json"
Cohesion: 0.14
Nodes (14): main(), release(), run(), _save(), stage(), _load_rgba(), validate_source_geometry(), job_inputs() (+6 more)

### Community 58 - "App.tsx"
Cohesion: 0.22
Nodes (9): react, App(), handleConvert(), handlePresetChange(), getBundledPalettes(), resolveInitialApiMode(), createDefaultParams(), isValidGridSize() (+1 more)

### Community 59 - "analyze"
Cohesion: 0.40
Nodes (3): analyze(), base(), segment()

### Community 60 - "render_stages"
Cohesion: 0.11
Nodes (11): IdentityRejected, decode_latents(), SDXLLightningAdapterTeacher, best(), render_stages(), render(), audit(), border_delta() (+3 more)

## Knowledge Gaps
- **1 isolated node(s):** `pixel16-decode`
  These have ≤1 connection - possible missing edges. (Counts symbols only; 498 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **6 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `PairTarDataset` connect `PairTarDataset` to `train_student.py`, `load_lpips`, `gen_pairs.py`, `DinoPatchDistance`, `test_ml_pipeline.py`, `NAFNetSmall`?**
  _High betweenness centrality (0.018) - this node is a cross-community bridge._
- **What connects `pixel16-decode` to the rest of the system?**
  _1 weakly-connected nodes found - possible missing edges._
- **Should `test_neural_gate.py` be split into smaller, more focused modules?**
  _Cohesion score 0.09959183673469388 - nodes in this community are weakly interconnected._
- **Why does `brand()` connect `color.py` to `main.py`, `json`, `re`, `train_student.py`, `test_engine.py`, `forge.py`, `DinoPatchDistance`, `test_ml_pipeline.py`, `NAFNetSmall`?**
  _High betweenness centrality (0.012) - this node is a cross-community bridge._
- **Should `main.py` be split into smaller, more focused modules?**
  _Cohesion score 0.08502024291497975 - nodes in this community are weakly interconnected._
- **Why does `NAFNetSmall` connect `NAFNetSmall` to `train_student.py`, `NAFNetSmall`, `gen_pairs.py`, `DinoPatchDistance`, `test_ml_pipeline.py`?**
  _High betweenness centrality (0.011) - this node is a cross-community bridge._
- **Should `ConvertControls.tsx` be split into smaller, more focused modules?**
  _Cohesion score 0.13911290322580644 - nodes in this community are weakly interconnected._