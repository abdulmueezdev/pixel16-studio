# Graph Report - pixel16-studio  (2026-12-29)

## Corpus Check
- 106 files · ~92,498 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 17 file(s) not represented in the graph (top: (none) 15, .example 2)

## Summary
- 1121 nodes · 2761 edges · 60 communities (56 shown, 4 thin omitted)
- Extraction: 99% EXTRACTED · 1% INFERRED · 0% AMBIGUOUS · INFERRED: 36 edges (avg confidence: 0.86)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `c87c2a2b`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- test_neural_gate.py
- main.py
- @playwright/test
- ConvertControls.tsx
- json
- TASK-03.json
- forge.py
- main.rs
- train_student.py
- test_engine.py
- NAFNetSmall
- pixel16-decode
- compilerOptions
- numpy
- test_detect.py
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
- test_themes.py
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
- lpips_factory.py
- @testing-library/jest-dom
- tsconfig.json
- pixel16-decode
- test_smoke_prep.py
- pathlib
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
- test_edge_cases.py
- colab_job.py
- App.tsx
- analyze

## God Nodes (most connected - your core abstractions)
1. `check()` - 27 edges
2. `convert()` - 27 edges
3. `fixture()` - 26 edges
4. `post()` - 22 edges
5. `prepare_with_roi()` - 21 edges
6. `preflight()` - 21 edges
7. `PairTarDataset` - 21 edges
8. `generate_pairs()` - 21 edges
9. `Models` - 20 edges
10. `canny_edges()` - 20 edges

## Surprising Connections (you probably didn't know these)
- `test_tables()` --indirect_call--> `adaptive()`  [INFERRED]
  tests/test_engine.py → engine/color.py
- `palettes()` --calls--> `brand()`  [EXTRACTED]
  api/main.py → engine/color.py
- `process()` --calls--> `subject()`  [EXTRACTED]
  api/main.py → engine/detect.py
- `process()` --calls--> `render()`  [EXTRACTED]
  api/main.py → engine/neural.py
- `convert()` --references--> `post()`  [EXTRACTED]
  api/main.py → tests/test_api.py

## Import Cycles
- None detected.

## Communities (60 total, 4 thin omitted)

### Community 0 - "test_neural_gate.py"
Cohesion: 0.21
Nodes (14): load_student(), check(), assert_fallback(), no_local_files(), post_gate(), student_graph(), test_exact_floor_and_next_float_below(), test_icon_routes_v1_by_default_and_honors_override() (+6 more)

### Community 1 - "main.py"
Cohesion: 0.08
Nodes (15): convert(), error(), health(), palettes(), process(), Studio, _animation_chunks(), bounded() (+7 more)

### Community 2 - "@playwright/test"
Cohesion: 0.29
Nodes (3): @playwright/test, @playwright/test@^1.50.0, TEST_PNG_PATH

### Community 3 - "ConvertControls.tsx"
Cohesion: 0.14
Nodes (26): AppProps, ConvertControls(), ConvertControlsProps, framingLabel(), getLockedSwatches(), paletteTestId(), SwitchRow(), SwitchRowProps (+18 more)

### Community 4 - "json"
Cohesion: 0.20
Nodes (11): forge_candidate(), _asset(), build_exemplar_bank(), validate_bank_manifest(), validate_sprite_record(), test_generate_pairs_rejects_degenerate_output_and_honors_custom_floors(), _record(), test_exemplar_bank_and_sprite_export_are_provenance_gated() (+3 more)

### Community 5 - "TASK-03.json"
Cohesion: 0.17
Nodes (22): ApiClientError, apiUrl(), convertImage(), DEFAULT_API_BASE_URL, differsFromSample(), displayApiTarget(), fetchHealth(), fetchJson() (+14 more)

### Community 6 - "forge.py"
Cohesion: 0.12
Nodes (13): generate(), main(), mannequin(), validate_generation_plan(), load_teacher(), sha256_file(), verify_artifact_manifest(), verify_directory_manifest() (+5 more)

### Community 7 - "main.rs"
Cohesion: 0.11
Nodes (19): eslint, jsdom, tailwindcss, @testing-library/user-event, @types/node, @types/react, @types/react-dom, typescript (+11 more)

### Community 8 - "train_student.py"
Cohesion: 0.17
Nodes (9): border_delta(), _as_rgb(), _augment(), _autocast(), evaluate(), _palette_accuracy(), _palette_promotion_gate(), _palette_tensor() (+1 more)

### Community 9 - "test_engine.py"
Cohesion: 0.23
Nodes (16): convert(), hex_file(), verify(), curl(), decode(), fixture(), options(), test_adaptive() (+8 more)

### Community 10 - "NAFNetSmall"
Cohesion: 0.13
Nodes (3): LayerNorm2d, NAFBlock, PresetFiLM

### Community 11 - "pixel16-decode"
Cohesion: 0.10
Nodes (20): compilerOptions, allowImportingTsExtensions, isolatedModules, jsx, lib, module, moduleDetection, moduleResolution (+12 more)

### Community 13 - "numpy"
Cohesion: 0.20
Nodes (10): _cel_smooth(), _clean_avatar_mask(), collapse(), ssim(), calibrate(), measure(), test_avatar_separation(), test_neighbor_and_detached_mask() (+2 more)

### Community 14 - "test_detect.py"
Cohesion: 0.16
Nodes (12): record(), subject(), Models, test_face_precedes_segmentation(), unexpected(), test_no_dominant_subject(), test_nonportrait_bytes_independent_of_models(), test_subgrid_avatar_shares_inference() (+4 more)

### Community 15 - "test_framing.py"
Cohesion: 0.18
Nodes (11): CutoutUnavailable, prepare(), render(), test_avatar_cutout_64_sel_out(), test_lite_and_contain(), test_recovery(), lite(), test_registration() (+3 more)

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
Nodes (22): _portrait(), pixel_hash(), _render_v1(), _split_for(), validate_manifest_coverage(), validate_source_geometry(), _assign_and_interleave(), _assign_and_interleave_medium() (+14 more)

### Community 26 - "test_themes.py"
Cohesion: 0.17
Nodes (8): grid_dimensions(), grade(), smooth(), test_grades(), test_grading_limits_and_feature_protection(), test_grid_bounds(), test_independent_theme_and_palette(), test_legacy_bytes()

### Community 27 - "test_ml_pipeline.py"
Cohesion: 0.27
Nodes (11): _dir_manifest(), _group_for_split(), _make_source_pair(), MismatchTeacher, SameIdentity, SameTeacher, _source_entry(), test_max_pairs_and_max_attempts_budget_caps() (+3 more)

### Community 28 - "NAFNetSmall"
Cohesion: 0.15
Nodes (9): export_model(), _fp16_convolution_weights(), main(), _prepare_canvas(), NAFNetSmall, parameter_count(), test_nafnet_small_parameters_and_preset_shapes(), test_replicate_padding_prevents_pink_synthetic_portrait_border() (+1 more)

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

### Community 34 - "framing.py"
Cohesion: 0.13
Nodes (12): fit(), _contain(), _cutout(), _portrait_with_face(), prepare_with_roi(), _rescue_dark_hair(), _resize(), _transparent() (+4 more)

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
Cohesion: 0.18
Nodes (12): adaptive(), brand(), linear(), nearest(), oklab(), project(), srgb(), test_bayer() (+4 more)

### Community 39 - "@reticlehq/react"
Cohesion: 0.40
Nodes (4): @reticlehq/react, @reticlehq/react@4.3.0, ImportMeta, ImportMetaEnv

### Community 40 - "lpips_factory.py"
Cohesion: 0.33
Nodes (5): _gabor_3x3(), _mixing_weights(), MultiScalePerceptualNet, _normalize_kernel(), _stage1_weights()

### Community 44 - "test_smoke_prep.py"
Cohesion: 0.11
Nodes (14): build_multiscale_perceptual_features(), write_cleanroom_lpips_bundle(), _nms_faces(), load_lpips(), verify_lpips_bundle(), test_lpips_manifest_validation_and_factory_allowlist(), _group_for_split(), test_canny_edges_deterministic_opaque_and_transparent() (+6 more)

### Community 45 - "pathlib"
Cohesion: 0.14
Nodes (9): decode_latents(), SDXLLightningAdapterTeacher, attach(), best(), two_pass(), render(), audit(), prompt_slots() (+1 more)

### Community 46 - "gen_pairs.py"
Cohesion: 0.11
Nodes (17): DINOv2IdentityFloor, generate_pairs(), _load_rgba(), main(), _native_identity_ssim(), _native_input(), _nonempty_str(), _resolve_asset() (+9 more)

### Community 47 - "PairTarDataset"
Cohesion: 0.13
Nodes (4): extract_data(), main(), Pair, PairTarDataset

### Community 48 - "DinoPatchDistance"
Cohesion: 0.16
Nodes (9): DinoPatchDistance, test_cpu_one_step_and_fp16_onnx_runtime_parity(), test_frozen_patch_schedule(), test_pair_tar_dataset_indexes_once_and_reuses_handle(), test_sparse_ssim_and_nonfinite_rejection(), test_training_loop_reports_real_v1_baseline_and_parity(), __init__(), TinyEncoder (+1 more)

### Community 49 - "remote_weights.py"
Cohesion: 0.27
Nodes (6): ensure_job_weights(), ensure_remote_artifact(), ensure_remote_directory(), _safe_rel_path(), _stream_verified(), validate_remote_manifest()

### Community 50 - "neural.py"
Cohesion: 0.10
Nodes (9): _adapter(), _bilinear_rgb(), _faces(), load_models(), _mask(), _session(), verified(), verify_file() (+1 more)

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
Nodes (11): encode(), chunk(), circle_models(), image(), test_avatar_64_max_colors_24(), test_conversion(), test_convert_concurrency_limit(), test_inputs() (+3 more)

### Community 55 - "TASK-08.json"
Cohesion: 0.12
Nodes (15): acceptanceCriteria, category, dependencies, description, execution, flows, id, milestone (+7 more)

### Community 56 - "test_edge_cases.py"
Cohesion: 0.32
Nodes (13): decode(), post(), encoded(), marked(), test_color_inputs(), test_file_limit(), test_grid(), test_invalid_inputs() (+5 more)

### Community 57 - "colab_job.py"
Cohesion: 0.15
Nodes (5): main(), _render_samples(), PatchDiscriminator, main(), _project_and_ssim()

### Community 58 - "App.tsx"
Cohesion: 0.22
Nodes (9): react, App(), handleConvert(), handlePresetChange(), getBundledPalettes(), resolveInitialApiMode(), createDefaultParams(), isValidGridSize() (+1 more)

### Community 59 - "analyze"
Cohesion: 0.33
Nodes (4): analyze(), base(), segment(), colors()

## Knowledge Gaps
- **1 isolated node(s):** `pixel16-decode`
  These have ≤1 connection - possible missing edges. (Counts symbols only; 472 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **4 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `DINOv2IdentityFloor` connect `gen_pairs.py` to `train_student.py`, `colab_job.py`, `pathlib`?**
  _High betweenness centrality (0.009) - this node is a cross-community bridge._
- **What connects `pixel16-decode` to the rest of the system?**
  _1 weakly-connected nodes found - possible missing edges._
- **Should `main.py` be split into smaller, more focused modules?**
  _Cohesion score 0.07926829268292683 - nodes in this community are weakly interconnected._
- **Why does `validate_sprite_record()` connect `json` to `gen_pairs.py`, `forge.py`?**
  _High betweenness centrality (0.008) - this node is a cross-community bridge._
- **Should `ConvertControls.tsx` be split into smaller, more focused modules?**
  _Cohesion score 0.13911290322580644 - nodes in this community are weakly interconnected._
- **Why does `load_teacher()` connect `forge.py` to `colab_job.py`, `pathlib`, `gen_pairs.py`?**
  _High betweenness centrality (0.008) - this node is a cross-community bridge._
- **Should `forge.py` be split into smaller, more focused modules?**
  _Cohesion score 0.12473118279569892 - nodes in this community are weakly interconnected._