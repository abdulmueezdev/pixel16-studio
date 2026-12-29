# Graph Report - pixel16-studio  (2026-12-29)

## Corpus Check
- 122 files · ~101,754 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 17 file(s) not represented in the graph (top: (none) 15, .example 2)

## Summary
- 1247 nodes · 3264 edges · 63 communities (58 shown, 5 thin omitted)
- Extraction: 98% EXTRACTED · 2% INFERRED · 0% AMBIGUOUS · INFERRED: 53 edges (avg confidence: 0.86)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `09135f38`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- test_neural_gate.py
- main.py
- @playwright/test
- ConvertControls.tsx
- json
- TASK-03.json
- test_c1_run5.py
- main.rs
- train
- test_engine.py
- NAFNetSmall
- pixel16-decode
- compilerOptions
- test_neural_gate.py
- prepare_smoke_sources.py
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
- test_smoke_prep.py
- forge.py
- test_ml_pipeline.py
- c1_job.py
- presets.ts
- types.ts
- PixelStage
- stage_colab.py
- losses.py
- test_framing.py
- pixel16-decode
- PixelStage.tsx
- vitest
- color.py
- @reticlehq/react
- @testing-library/jest-dom
- tsconfig.json
- pixel16-decode
- json
- hero.py
- load_lpips
- PairTarDataset
- DinoPatchDistance
- remote_weights.py
- run_c1_remote.py
- TASK-C1.json
- TASK-C2.json
- TASK-C3.json
- numpy
- TASK-08.json
- test_c1.py
- App.tsx
- lpips_factory.py
- preflight.py
- test_edge_cases.py
- validate_smoke_bundle
- gen_pairs.py

## God Nodes (most connected - your core abstractions)
1. `preflight()` - 28 edges
2. `check()` - 27 edges
3. `convert()` - 27 edges
4. `run()` - 26 edges
5. `fixture()` - 26 edges
6. `canny_edges()` - 24 edges
7. `screen()` - 24 edges
8. `generate_pairs()` - 24 edges
9. `post()` - 22 edges
10. `PairTarDataset` - 21 edges

## Surprising Connections (you probably didn't know these)
- `generate_audited()` --indirect_call--> `stage()`  [INFERRED]
  tests/test_ml_pipeline.py → ml/c1_job.py
- `allocate()` --indirect_call--> `error()`  [INFERRED]
  tests/test_c1.py → api/main.py
- `test_recovery()` --uses--> `CutoutUnavailable`  [INFERRED]
  tests/test_framing.py → engine/framing.py
- `test_unpinned_and_tampered_student_rejected()` --indirect_call--> `weights()`  [INFERRED]
  tests/test_neural_gate.py → ml/losses.py
- `test_tables()` --indirect_call--> `adaptive()`  [INFERRED]
  tests/test_engine.py → engine/color.py

## Import Cycles
- None detected.

## Communities (63 total, 5 thin omitted)

### Community 0 - "test_neural_gate.py"
Cohesion: 0.13
Nodes (11): encode(), chunk(), circle_models(), image(), test_avatar_64_max_colors_24(), test_conversion(), test_convert_concurrency_limit(), test_inputs() (+3 more)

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
Cohesion: 0.11
Nodes (20): forge_candidate(), validate_generation_plan(), validate_smoke_bundle(), _asset(), build_exemplar_bank(), validate_bank_manifest(), validate_sprite_record(), _group_for_split() (+12 more)

### Community 5 - "TASK-03.json"
Cohesion: 0.17
Nodes (22): ApiClientError, apiUrl(), convertImage(), DEFAULT_API_BASE_URL, differsFromSample(), displayApiTarget(), fetchHealth(), fetchJson() (+14 more)

### Community 6 - "test_c1_run5.py"
Cohesion: 0.19
Nodes (13): downloads(), full_body(), mannequin(), remove_key(), frame(), test_c1_aborted_download_inventory(), test_c1_canny_safe_box(), test_c1_chroma_speckles() (+5 more)

### Community 7 - "main.rs"
Cohesion: 0.11
Nodes (19): eslint, jsdom, tailwindcss, @testing-library/user-event, @types/node, @types/react, @types/react-dom, typescript (+11 more)

### Community 8 - "train"
Cohesion: 0.15
Nodes (10): _as_rgb(), _augment(), _autocast(), evaluate(), _palette_accuracy(), _palette_promotion_gate(), _palette_tensor(), _project_and_ssim() (+2 more)

### Community 9 - "test_engine.py"
Cohesion: 0.28
Nodes (14): convert(), hex_file(), verify(), decode(), options(), test_adaptive(), test_avatar_adaptive_silhouette(), test_budget() (+6 more)

### Community 10 - "NAFNetSmall"
Cohesion: 0.08
Nodes (12): export_model(), _fp16_convolution_weights(), main(), _prepare_canvas(), LayerNorm2d, NAFBlock, NAFNetSmall, parameter_count() (+4 more)

### Community 11 - "pixel16-decode"
Cohesion: 0.10
Nodes (20): compilerOptions, allowImportingTsExtensions, isolatedModules, jsx, lib, module, moduleDetection, moduleResolution (+12 more)

### Community 13 - "test_neural_gate.py"
Cohesion: 0.24
Nodes (12): check(), assert_fallback(), post_gate(), student_graph(), test_exact_floor_and_next_float_below(), test_icon_routes_v1_by_default_and_honors_override(), test_invariant_rejection_and_failed_retry(), test_missing_and_invalid_student() (+4 more)

### Community 14 - "prepare_smoke_sources.py"
Cohesion: 0.17
Nodes (15): subject(), Models, calibrate(), test_avatar_separation(), test_neighbor_and_detached_mask(), test_face_precedes_segmentation(), unexpected(), test_no_dominant_subject() (+7 more)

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

### Community 25 - "test_smoke_prep.py"
Cohesion: 0.15
Nodes (21): _portrait(), pixel_hash(), _render_v1(), _assign_and_interleave(), _assign_and_interleave_medium(), _build_hf_manifests(), canny_edges(), _canny_single() (+13 more)

### Community 26 - "forge.py"
Cohesion: 0.15
Nodes (13): checkpoints(), allocate_session(), device_config(), generate(), main(), sha256_file(), training_rows(), hero_source() (+5 more)

### Community 27 - "test_ml_pipeline.py"
Cohesion: 0.18
Nodes (15): _dir_manifest(), _group_for_split(), _make_source_pair(), MismatchTeacher, SameIdentity, SameTeacher, _source_entry(), test_c1_pair_archive_uses_audited_candidate() (+7 more)

### Community 28 - "c1_job.py"
Cohesion: 0.17
Nodes (14): artifact_names(), pack_bank(), prerequisites(), restore(), main(), release(), run(), _save() (+6 more)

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
Cohesion: 0.19
Nodes (11): distillation_loss(), lab_ssim_loss(), LPIPSFeatureDistance, oklab_l1(), palette_ste_loss(), patchgan_discriminator_loss(), patchgan_generator_loss(), rgb_to_oklab() (+3 more)

### Community 34 - "test_framing.py"
Cohesion: 0.18
Nodes (14): render(), ssim(), measure(), fixture(), test_avatar_cutout_64_sel_out(), test_framed_calibration(), measure(), test_lite_and_contain() (+6 more)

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
Cohesion: 0.11
Nodes (23): adaptive(), brand(), linear(), nearest(), oklab(), project(), srgb(), _cel_smooth() (+15 more)

### Community 39 - "@reticlehq/react"
Cohesion: 0.40
Nodes (4): @reticlehq/react, @reticlehq/react@4.3.0, ImportMeta, ImportMetaEnv

### Community 44 - "json"
Cohesion: 0.23
Nodes (7): build_multiscale_perceptual_features(), _gabor_3x3(), _mixing_weights(), MultiScalePerceptualNet, _normalize_kernel(), _stage1_weights(), write_cleanroom_lpips_bundle()

### Community 45 - "hero.py"
Cohesion: 0.08
Nodes (16): IdentityRejected, decode_latents(), attach(), best(), render_stages(), render(), two_pass(), analyze() (+8 more)

### Community 46 - "load_lpips"
Cohesion: 0.36
Nodes (4): load_lpips(), verify_lpips_bundle(), test_lpips_manifest_validation_and_factory_allowlist(), test_cleanroom_lpips_bundle_loads_and_backprops_all_preset_sizes()

### Community 47 - "PairTarDataset"
Cohesion: 0.17
Nodes (3): _render_samples(), Pair, PairTarDataset

### Community 48 - "DinoPatchDistance"
Cohesion: 0.14
Nodes (10): main(), DinoPatchDistance, PatchDiscriminator, main(), test_all_five_loss_terms_backpropagate_finite_gradients(), test_cpu_one_step_and_fp16_onnx_runtime_parity(), test_frozen_patch_schedule(), test_training_loop_reports_real_v1_baseline_and_parity() (+2 more)

### Community 49 - "remote_weights.py"
Cohesion: 0.21
Nodes (9): ensure_job_weights(), ensure_recipe_weights(), ensure_remote_artifact(), ensure_remote_directory(), read_teacher(), _safe_rel_path(), _stream_verified(), validate_remote_manifest() (+1 more)

### Community 50 - "run_c1_remote.py"
Cohesion: 0.16
Nodes (10): extract_data(), main(), curl(), main(), inventory(), main(), heartbeat(), mirror_loras() (+2 more)

### Community 51 - "TASK-C1.json"
Cohesion: 0.12
Nodes (15): acceptanceCriteria, category, dependencies, description, execution, flows, id, milestone (+7 more)

### Community 52 - "TASK-C2.json"
Cohesion: 0.12
Nodes (15): acceptanceCriteria, category, dependencies, description, execution, flows, id, milestone (+7 more)

### Community 53 - "TASK-C3.json"
Cohesion: 0.12
Nodes (15): acceptanceCriteria, category, dependencies, description, execution, flows, id, milestone (+7 more)

### Community 54 - "numpy"
Cohesion: 0.09
Nodes (16): record(), grid_dimensions(), fit(), _contain(), _cutout(), CutoutUnavailable, _portrait_with_face(), prepare() (+8 more)

### Community 55 - "TASK-08.json"
Cohesion: 0.12
Nodes (15): acceptanceCriteria, category, dependencies, description, execution, flows, id, milestone (+7 more)

### Community 56 - "test_c1.py"
Cohesion: 0.11
Nodes (16): scope(), exemplar_batch(), job_inputs(), batch(), face_counter(), count(), silhouette(), template() (+8 more)

### Community 58 - "App.tsx"
Cohesion: 0.22
Nodes (9): react, App(), handleConvert(), handlePresetChange(), getBundledPalettes(), resolveInitialApiMode(), createDefaultParams(), isValidGridSize() (+1 more)

### Community 59 - "lpips_factory.py"
Cohesion: 0.16
Nodes (7): _adapter(), _bilinear_rgb(), _faces(), load_models(), _mask(), render(), _session()

### Community 60 - "preflight.py"
Cohesion: 0.14
Nodes (11): validate_manifest_coverage(), validate_source_geometry(), main(), _path(), preflight(), _verify_dir_or_remote(), SDXLLightningAdapterTeacher, verify_artifact_manifest() (+3 more)

### Community 61 - "test_edge_cases.py"
Cohesion: 0.32
Nodes (13): decode(), post(), encoded(), marked(), test_color_inputs(), test_file_limit(), test_grid(), test_invalid_inputs() (+5 more)

### Community 63 - "validate_smoke_bundle"
Cohesion: 0.20
Nodes (4): verified(), verify_file(), fetch(), test_unpinned_and_tampered_student_rejected()

### Community 64 - "gen_pairs.py"
Cohesion: 0.12
Nodes (13): DINOv2IdentityFloor, generate_pairs(), _load_rgba(), main(), _native_identity_ssim(), _native_input(), _nonempty_str(), _resolve_asset() (+5 more)

## Knowledge Gaps
- **1 isolated node(s):** `pixel16-decode`
  These have ≤1 connection - possible missing edges. (Counts symbols only; 506 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **5 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `PairTarDataset` connect `PairTarDataset` to `gen_pairs.py`, `train`, `NAFNetSmall`, `load_lpips`, `test_ml_pipeline.py`?**
  _High betweenness centrality (0.012) - this node is a cross-community bridge._
- **What connects `pixel16-decode` to the rest of the system?**
  _1 weakly-connected nodes found - possible missing edges._
- **Should `test_neural_gate.py` be split into smaller, more focused modules?**
  _Cohesion score 0.13438735177865613 - nodes in this community are weakly interconnected._
- **Why does `test_lite_and_contain()` connect `test_framing.py` to `numpy`, `color.py`, `prepare_smoke_sources.py`?**
  _High betweenness centrality (0.012) - this node is a cross-community bridge._
- **Should `main.py` be split into smaller, more focused modules?**
  _Cohesion score 0.08502024291497975 - nodes in this community are weakly interconnected._
- **Why does `NAFNetSmall` connect `NAFNetSmall` to `gen_pairs.py`, `train`, `DinoPatchDistance`, `test_ml_pipeline.py`?**
  _High betweenness centrality (0.011) - this node is a cross-community bridge._
- **Should `ConvertControls.tsx` be split into smaller, more focused modules?**
  _Cohesion score 0.13911290322580644 - nodes in this community are weakly interconnected._