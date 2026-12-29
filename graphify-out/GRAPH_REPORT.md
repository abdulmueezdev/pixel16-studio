# Graph Report - pixel16-studio  (2026-12-29)

## Corpus Check
- 120 files · ~100,425 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 17 file(s) not represented in the graph (top: (none) 15, .example 2)

## Summary
- 1221 nodes · 3138 edges · 65 communities (59 shown, 6 thin omitted)
- Extraction: 98% EXTRACTED · 2% INFERRED · 0% AMBIGUOUS · INFERRED: 56 edges (avg confidence: 0.86)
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
- teachers.py
- main.rs
- train
- test_engine.py
- NAFNetSmall
- pixel16-decode
- compilerOptions
- test_neural_gate.py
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
- c1_job.py
- test_ml_pipeline.py
- NAFNetSmall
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
- screen
- hero.py
- load_lpips
- PairTarDataset
- DinoPatchDistance
- remote_weights.py
- run_c1_remote.py
- TASK-C1.json
- TASK-C2.json
- TASK-C3.json
- framing.py
- TASK-08.json
- batch
- gen_pairs.py
- App.tsx
- neural.py
- export.py
- test_edge_cases.py
- spatial.py
- colab_job.py
- analyze

## God Nodes (most connected - your core abstractions)
1. `preflight()` - 28 edges
2. `check()` - 27 edges
3. `convert()` - 27 edges
4. `fixture()` - 26 edges
5. `screen()` - 24 edges
6. `generate_pairs()` - 24 edges
7. `canny_edges()` - 23 edges
8. `post()` - 22 edges
9. `run()` - 21 edges
10. `PairTarDataset` - 21 edges

## Surprising Connections (you probably didn't know these)
- `generate_audited()` --indirect_call--> `stage()`  [INFERRED]
  tests/test_ml_pipeline.py → ml/c1_job.py
- `test_cc0_full_body_pose()` --calls--> `full_body()`  [INFERRED]
  tests/test_theme_forge.py → ml/themes/pose.py
- `allocate()` --indirect_call--> `error()`  [INFERRED]
  tests/test_c1.py → api/main.py
- `test_cc0_full_body_pose()` --calls--> `canny_edges()`  [INFERRED]
  tests/test_theme_forge.py → ml/prepare_smoke_sources.py
- `test_replicate_padding_prevents_pink_synthetic_portrait_border()` --uses--> `LayerNorm2d`  [INFERRED]
  tests/test_ml_pipeline.py → ml/model.py

## Import Cycles
- None detected.

## Communities (65 total, 6 thin omitted)

### Community 0 - "test_neural_gate.py"
Cohesion: 0.13
Nodes (13): chunk(), circle_models(), image(), post(), test_conversion(), test_convert_concurrency_limit(), test_inputs(), test_invalid_requests() (+5 more)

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
Cohesion: 0.18
Nodes (13): forge_candidate(), validate_generation_plan(), _asset(), build_exemplar_bank(), validate_bank_manifest(), validate_sprite_record(), train(), _record() (+5 more)

### Community 5 - "TASK-03.json"
Cohesion: 0.17
Nodes (22): ApiClientError, apiUrl(), convertImage(), DEFAULT_API_BASE_URL, differsFromSample(), displayApiTarget(), fetchHealth(), fetchJson() (+14 more)

### Community 6 - "teachers.py"
Cohesion: 0.11
Nodes (14): allocate_session(), device_config(), generate(), main(), mannequin(), load_teacher(), SDXLLightningAdapterTeacher, sha256_file() (+6 more)

### Community 7 - "main.rs"
Cohesion: 0.11
Nodes (19): eslint, jsdom, tailwindcss, @testing-library/user-event, @types/node, @types/react, @types/react-dom, typescript (+11 more)

### Community 8 - "train"
Cohesion: 0.16
Nodes (10): border_delta(), _as_rgb(), _augment(), _autocast(), evaluate(), _palette_accuracy(), _palette_promotion_gate(), _palette_tensor() (+2 more)

### Community 9 - "test_engine.py"
Cohesion: 0.20
Nodes (22): convert(), hex_file(), verify(), ssim(), test_avatar_64_max_colors_24(), calibrate(), measure(), test_avatar_separation() (+14 more)

### Community 10 - "NAFNetSmall"
Cohesion: 0.13
Nodes (3): LayerNorm2d, NAFBlock, PresetFiLM

### Community 11 - "pixel16-decode"
Cohesion: 0.10
Nodes (20): compilerOptions, allowImportingTsExtensions, isolatedModules, jsx, lib, module, moduleDetection, moduleResolution (+12 more)

### Community 13 - "test_neural_gate.py"
Cohesion: 0.21
Nodes (13): load_student(), check(), assert_fallback(), post_gate(), student_graph(), test_exact_floor_and_next_float_below(), test_icon_routes_v1_by_default_and_honors_override(), test_invariant_rejection_and_failed_retry() (+5 more)

### Community 14 - "test_detect.py"
Cohesion: 0.14
Nodes (12): record(), subject(), _portrait_with_face(), test_neighbor_and_detached_mask(), test_face_precedes_segmentation(), unexpected(), test_no_dominant_subject(), test_nonportrait_bytes_independent_of_models() (+4 more)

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
Nodes (36): _portrait(), _native_identity_ssim(), pixel_hash(), _render_v1(), build_multiscale_perceptual_features(), _gabor_3x3(), _mixing_weights(), MultiScalePerceptualNet (+28 more)

### Community 26 - "c1_job.py"
Cohesion: 0.14
Nodes (10): release(), run(), _save(), stage(), checkpoints(), scope(), job_inputs(), attach() (+2 more)

### Community 27 - "test_ml_pipeline.py"
Cohesion: 0.20
Nodes (15): generate_pairs(), _split_for(), _dir_manifest(), _group_for_split(), _make_source_pair(), MismatchTeacher, SameIdentity, SameTeacher (+7 more)

### Community 28 - "NAFNetSmall"
Cohesion: 0.16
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
Cohesion: 0.19
Nodes (11): distillation_loss(), lab_ssim_loss(), LPIPSFeatureDistance, oklab_l1(), palette_ste_loss(), patchgan_discriminator_loss(), patchgan_generator_loss(), rgb_to_oklab() (+3 more)

### Community 34 - "test_framing.py"
Cohesion: 0.24
Nodes (10): Models, render(), test_avatar_cutout_64_sel_out(), test_lite_and_contain(), test_recovery(), lite(), test_registration(), test_rejection() (+2 more)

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
Cohesion: 0.16
Nodes (15): adaptive(), brand(), nearest(), oklab(), project(), srgb(), grade(), smooth() (+7 more)

### Community 39 - "@reticlehq/react"
Cohesion: 0.40
Nodes (4): @reticlehq/react, @reticlehq/react@4.3.0, ImportMeta, ImportMetaEnv

### Community 44 - "screen"
Cohesion: 0.26
Nodes (5): screen(), verify_pins(), two_pass(), test_c1_pins_stream_sizes_and_digests(), test_recipe_clearance()

### Community 45 - "hero.py"
Cohesion: 0.11
Nodes (13): IdentityRejected, decode_latents(), best(), render_stages(), render(), audit(), colors(), prompt_slots() (+5 more)

### Community 46 - "load_lpips"
Cohesion: 0.36
Nodes (4): load_lpips(), verify_lpips_bundle(), test_lpips_manifest_validation_and_factory_allowlist(), test_cleanroom_lpips_bundle_loads_and_backprops_all_preset_sizes()

### Community 48 - "DinoPatchDistance"
Cohesion: 0.16
Nodes (9): DinoPatchDistance, test_all_five_loss_terms_backpropagate_finite_gradients(), test_frozen_patch_schedule(), test_pair_tar_dataset_indexes_once_and_reuses_handle(), test_sparse_ssim_and_nonfinite_rejection(), test_training_loop_reports_real_v1_baseline_and_parity(), __init__(), TinyEncoder (+1 more)

### Community 49 - "remote_weights.py"
Cohesion: 0.24
Nodes (8): ensure_job_weights(), ensure_recipe_weights(), ensure_remote_artifact(), ensure_remote_directory(), read_teacher(), _safe_rel_path(), _stream_verified(), validate_remote_manifest()

### Community 50 - "run_c1_remote.py"
Cohesion: 0.11
Nodes (12): verified(), verify_file(), extract_data(), main(), fetch(), curl(), main(), main() (+4 more)

### Community 51 - "TASK-C1.json"
Cohesion: 0.12
Nodes (15): acceptanceCriteria, category, dependencies, description, execution, flows, id, milestone (+7 more)

### Community 52 - "TASK-C2.json"
Cohesion: 0.12
Nodes (15): acceptanceCriteria, category, dependencies, description, execution, flows, id, milestone (+7 more)

### Community 53 - "TASK-C3.json"
Cohesion: 0.12
Nodes (15): acceptanceCriteria, category, dependencies, description, execution, flows, id, milestone (+7 more)

### Community 54 - "framing.py"
Cohesion: 0.15
Nodes (9): fit(), _contain(), _cutout(), CutoutUnavailable, prepare(), prepare_with_roi(), _rescue_dark_hair(), _resize() (+1 more)

### Community 55 - "TASK-08.json"
Cohesion: 0.12
Nodes (15): acceptanceCriteria, category, dependencies, description, execution, flows, id, milestone (+7 more)

### Community 56 - "batch"
Cohesion: 0.12
Nodes (16): exemplar_batch(), batch(), face_counter(), count(), silhouette(), template(), training_rows(), recipe() (+8 more)

### Community 57 - "gen_pairs.py"
Cohesion: 0.14
Nodes (15): main(), DINOv2IdentityFloor, _load_rgba(), main(), _nonempty_str(), _resolve_asset(), validate_manifest_coverage(), validate_source_geometry() (+7 more)

### Community 58 - "App.tsx"
Cohesion: 0.22
Nodes (9): react, App(), handleConvert(), handlePresetChange(), getBundledPalettes(), resolveInitialApiMode(), createDefaultParams(), isValidGridSize() (+1 more)

### Community 59 - "neural.py"
Cohesion: 0.16
Nodes (7): _adapter(), _bilinear_rgb(), _faces(), load_models(), _mask(), render(), _session()

### Community 60 - "export.py"
Cohesion: 0.33
Nodes (4): encode(), grid_dimensions(), test_grid_bounds(), test_legacy_bytes()

### Community 61 - "test_edge_cases.py"
Cohesion: 0.32
Nodes (11): decode(), encoded(), marked(), test_color_inputs(), test_grid(), test_invalid_inputs(), test_nearest(), test_orientation_before_detector() (+3 more)

### Community 62 - "spatial.py"
Cohesion: 0.18
Nodes (8): linear(), predict(), area(), _cel_smooth(), _clean_avatar_mask(), collapse(), _native_input(), test_coverage()

### Community 65 - "colab_job.py"
Cohesion: 0.20
Nodes (4): main(), _render_samples(), PatchDiscriminator, main()

### Community 66 - "analyze"
Cohesion: 0.40
Nodes (3): analyze(), base(), segment()

## Knowledge Gaps
- **1 isolated node(s):** `pixel16-decode`
  These have ≤1 connection - possible missing edges. (Counts symbols only; 503 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **6 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `DINOv2IdentityFloor` connect `gen_pairs.py` to `colab_job.py`, `teachers.py`, `train`, `screen`, `hero.py`, `prepare_smoke_sources.py`, `c1_job.py`?**
  _High betweenness centrality (0.016) - this node is a cross-community bridge._
- **What connects `pixel16-decode` to the rest of the system?**
  _1 weakly-connected nodes found - possible missing edges._
- **Should `test_neural_gate.py` be split into smaller, more focused modules?**
  _Cohesion score 0.12666666666666668 - nodes in this community are weakly interconnected._
- **Why does `PairTarDataset` connect `PairTarDataset` to `colab_job.py`, `train`, `load_lpips`, `DinoPatchDistance`, `test_ml_pipeline.py`, `NAFNetSmall`?**
  _High betweenness centrality (0.012) - this node is a cross-community bridge._
- **Should `main.py` be split into smaller, more focused modules?**
  _Cohesion score 0.08502024291497975 - nodes in this community are weakly interconnected._
- **Why does `brand()` connect `color.py` to `main.py`, `json`, `train`, `test_engine.py`, `screen`, `DinoPatchDistance`, `batch`, `test_ml_pipeline.py`, `NAFNetSmall`?**
  _High betweenness centrality (0.011) - this node is a cross-community bridge._
- **Should `ConvertControls.tsx` be split into smaller, more focused modules?**
  _Cohesion score 0.13911290322580644 - nodes in this community are weakly interconnected._