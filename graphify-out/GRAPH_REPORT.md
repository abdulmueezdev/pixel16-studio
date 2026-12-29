# Graph Report - pixel16-studio  (2026-12-29)

## Corpus Check
- 112 files · ~96,833 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 17 file(s) not represented in the graph (top: (none) 15, .example 2)

## Summary
- 1179 nodes · 3005 edges · 67 communities (59 shown, 8 thin omitted)
- Extraction: 99% EXTRACTED · 1% INFERRED · 0% AMBIGUOUS · INFERRED: 45 edges (avg confidence: 0.85)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `5b1ffff3`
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
- sha256_file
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
- test_c1.py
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
- json
- App.tsx
- analyze
- render_stages
- test_batch_filters_and_contact
- api_smoke.py
- _nms_faces
- stage_colab.py
- test_c1_sequence_and_caps
- test_generate_pairs_rejects_degenerate_output_and_honors_custom_floors

## God Nodes (most connected - your core abstractions)
1. `preflight()` - 27 edges
2. `check()` - 27 edges
3. `convert()` - 27 edges
4. `fixture()` - 26 edges
5. `generate_pairs()` - 24 edges
6. `screen()` - 24 edges
7. `canny_edges()` - 22 edges
8. `post()` - 22 edges
9. `PairTarDataset` - 21 edges
10. `prepare_with_roi()` - 21 edges

## Surprising Connections (you probably didn't know these)
- `allocate()` --indirect_call--> `error()`  [INFERRED]
  tests/test_c1.py → api/main.py
- `test_theme_none_is_exact_and_theme_conditioning_is_live()` --calls--> `NAFNetSmall`  [EXTRACTED]
  tests/test_ml_pipeline.py → ml/model.py
- `test_recovery()` --uses--> `CutoutUnavailable`  [INFERRED]
  tests/test_framing.py → engine/framing.py
- `test_tables()` --indirect_call--> `adaptive()`  [INFERRED]
  tests/test_engine.py → engine/color.py
- `test_c1_sequence_and_caps()` --calls--> `run()`  [EXTRACTED]
  tests/test_c1.py → ml/c1_job.py

## Import Cycles
- None detected.

## Communities (67 total, 8 thin omitted)

### Community 0 - "test_neural_gate.py"
Cohesion: 0.21
Nodes (13): load_student(), check(), assert_fallback(), post_gate(), student_graph(), test_exact_floor_and_next_float_below(), test_icon_routes_v1_by_default_and_honors_override(), test_invariant_rejection_and_failed_retry() (+5 more)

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
Cohesion: 0.22
Nodes (9): _asset(), build_exemplar_bank(), validate_bank_manifest(), validate_sprite_record(), _record(), test_exemplar_bank_and_sprite_export_are_provenance_gated(), test_exemplar_bank_rejects_game_asset_provenance(), test_forge_generation_plan_is_original_and_l4_first() (+1 more)

### Community 5 - "TASK-03.json"
Cohesion: 0.17
Nodes (22): ApiClientError, apiUrl(), convertImage(), DEFAULT_API_BASE_URL, differsFromSample(), displayApiTarget(), fetchHealth(), fetchJson() (+14 more)

### Community 6 - "forge.py"
Cohesion: 0.14
Nodes (13): device_config(), exemplar_batch(), forge_candidate(), generate(), main(), mannequin(), validate_generation_plan(), load_teacher() (+5 more)

### Community 7 - "main.rs"
Cohesion: 0.11
Nodes (19): eslint, jsdom, tailwindcss, @testing-library/user-event, @types/node, @types/react, @types/react-dom, typescript (+11 more)

### Community 8 - "train_student.py"
Cohesion: 0.14
Nodes (10): _as_rgb(), _augment(), _autocast(), evaluate(), _palette_accuracy(), _palette_promotion_gate(), _palette_tensor(), _project_and_ssim() (+2 more)

### Community 9 - "test_engine.py"
Cohesion: 0.27
Nodes (15): convert(), hex_file(), verify(), decode(), fixture(), options(), test_adaptive(), test_avatar_adaptive_silhouette() (+7 more)

### Community 10 - "NAFNetSmall"
Cohesion: 0.13
Nodes (3): LayerNorm2d, NAFBlock, PresetFiLM

### Community 11 - "pixel16-decode"
Cohesion: 0.10
Nodes (20): compilerOptions, allowImportingTsExtensions, isolatedModules, jsx, lib, module, moduleDetection, moduleResolution (+12 more)

### Community 13 - "numpy"
Cohesion: 0.13
Nodes (13): predict(), area(), _cel_smooth(), _clean_avatar_mask(), collapse(), ssim(), calibrate(), measure() (+5 more)

### Community 14 - "test_detect.py"
Cohesion: 0.16
Nodes (11): record(), subject(), test_face_precedes_segmentation(), unexpected(), test_no_dominant_subject(), test_nonportrait_bytes_independent_of_models(), test_subgrid_avatar_shares_inference(), faces() (+3 more)

### Community 15 - "test_framing.py"
Cohesion: 0.22
Nodes (10): Models, test_avatar_cutout_64_sel_out(), test_lite_and_contain(), test_recovery(), lite(), test_registration(), test_rejection(), test_smoke() (+2 more)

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
Cohesion: 0.17
Nodes (20): pixel_hash(), _render_v1(), _split_for(), validate_manifest_coverage(), _assign_and_interleave(), _assign_and_interleave_medium(), _build_hf_manifests(), canny_edges() (+12 more)

### Community 26 - "sha256_file"
Cohesion: 0.25
Nodes (7): sha256_file(), verify_artifact_manifest(), verify_directory_manifest(), training_rows(), attach(), recipe(), train()

### Community 27 - "test_ml_pipeline.py"
Cohesion: 0.16
Nodes (14): _dir_manifest(), _group_for_split(), _make_source_pair(), MismatchTeacher, SameIdentity, SameTeacher, _source_entry(), test_c1_pair_archive_uses_audited_candidate() (+6 more)

### Community 28 - "NAFNetSmall"
Cohesion: 0.11
Nodes (13): main(), export_model(), _fp16_convolution_weights(), main(), _prepare_canvas(), PatchDiscriminator, NAFNetSmall, parameter_count() (+5 more)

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
Cohesion: 0.20
Nodes (10): distillation_loss(), lab_ssim_loss(), LPIPSFeatureDistance, oklab_l1(), palette_ste_loss(), patchgan_discriminator_loss(), patchgan_generator_loss(), rgb_to_oklab() (+2 more)

### Community 34 - "framing.py"
Cohesion: 0.12
Nodes (14): grid_dimensions(), fit(), _contain(), _cutout(), CutoutUnavailable, _portrait(), _portrait_with_face(), prepare() (+6 more)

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
Nodes (17): adaptive(), brand(), linear(), nearest(), oklab(), project(), srgb(), grade() (+9 more)

### Community 39 - "@reticlehq/react"
Cohesion: 0.40
Nodes (4): @reticlehq/react, @reticlehq/react@4.3.0, ImportMeta, ImportMetaEnv

### Community 40 - "lpips_factory.py"
Cohesion: 0.38
Nodes (5): _gabor_3x3(), _mixing_weights(), MultiScalePerceptualNet, _normalize_kernel(), _stage1_weights()

### Community 44 - "test_smoke_prep.py"
Cohesion: 0.14
Nodes (10): build_multiscale_perceptual_features(), write_cleanroom_lpips_bundle(), load_lpips(), verify_lpips_bundle(), test_lpips_manifest_validation_and_factory_allowlist(), _group_for_split(), test_cleanroom_lpips_bundle_loads_and_backprops_all_preset_sizes(), test_per_preset_dinov2_min_cosine_validation_and_enforcement() (+2 more)

### Community 45 - "test_c1.py"
Cohesion: 0.13
Nodes (11): screen(), verify_pins(), best(), two_pass(), audit(), border_delta(), prompt_slots(), remove_key() (+3 more)

### Community 46 - "gen_pairs.py"
Cohesion: 0.14
Nodes (12): generate_pairs(), _load_rgba(), main(), _native_identity_ssim(), _native_input(), _nonempty_str(), _resolve_asset(), validate_source_geometry() (+4 more)

### Community 47 - "PairTarDataset"
Cohesion: 0.17
Nodes (3): _render_samples(), Pair, PairTarDataset

### Community 48 - "DinoPatchDistance"
Cohesion: 0.21
Nodes (6): DinoPatchDistance, weights(), test_all_five_loss_terms_backpropagate_finite_gradients(), test_frozen_patch_schedule(), __init__(), TinyEncoder

### Community 49 - "remote_weights.py"
Cohesion: 0.24
Nodes (8): ensure_job_weights(), ensure_recipe_weights(), ensure_remote_artifact(), ensure_remote_directory(), _safe_rel_path(), _stream_verified(), validate_remote_manifest(), test_validate_remote_manifest_enforces_pinning_and_license()

### Community 50 - "neural.py"
Cohesion: 0.11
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
Cohesion: 0.11
Nodes (13): encode(), chunk(), circle_models(), image(), test_avatar_64_max_colors_24(), test_conversion(), test_convert_concurrency_limit(), test_inputs() (+5 more)

### Community 55 - "TASK-08.json"
Cohesion: 0.12
Nodes (15): acceptanceCriteria, category, dependencies, description, execution, flows, id, milestone (+7 more)

### Community 56 - "test_edge_cases.py"
Cohesion: 0.32
Nodes (13): decode(), post(), encoded(), marked(), test_color_inputs(), test_file_limit(), test_grid(), test_invalid_inputs() (+5 more)

### Community 57 - "json"
Cohesion: 0.23
Nodes (11): main(), release(), run(), DINOv2IdentityFloor, job_inputs(), main(), _path(), preflight() (+3 more)

### Community 58 - "App.tsx"
Cohesion: 0.22
Nodes (9): react, App(), handleConvert(), handlePresetChange(), getBundledPalettes(), resolveInitialApiMode(), createDefaultParams(), isValidGridSize() (+1 more)

### Community 59 - "analyze"
Cohesion: 0.40
Nodes (3): analyze(), base(), segment()

### Community 60 - "render_stages"
Cohesion: 0.14
Nodes (6): IdentityRejected, decode_latents(), SDXLLightningAdapterTeacher, render_stages(), render(), test_hero_body_conditioning_and_deadline()

### Community 61 - "test_batch_filters_and_contact"
Cohesion: 0.18
Nodes (5): allocate_session(), silhouette(), test_batch_filters_and_contact(), test_hardware_retry_only_on_503(), allocate()

### Community 63 - "_nms_faces"
Cohesion: 0.40
Nodes (3): _canny_single(), _nms_faces(), test_nms_faces_merges_overlapping_detections()

## Knowledge Gaps
- **1 isolated node(s):** `pixel16-decode`
  These have ≤1 connection - possible missing edges. (Counts symbols only; 495 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **8 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `PairTarDataset` connect `PairTarDataset` to `train_student.py`, `test_ml_pipeline.py`, `NAFNetSmall`, `test_smoke_prep.py`?**
  _High betweenness centrality (0.017) - this node is a cross-community bridge._
- **What connects `pixel16-decode` to the rest of the system?**
  _1 weakly-connected nodes found - possible missing edges._
- **Should `main.py` be split into smaller, more focused modules?**
  _Cohesion score 0.07926829268292683 - nodes in this community are weakly interconnected._
- **Why does `analyze()` connect `analyze` to `prepare_smoke_sources.py`, `render_stages`, `test_c1.py`, `color.py`?**
  _High betweenness centrality (0.016) - this node is a cross-community bridge._
- **Should `ConvertControls.tsx` be split into smaller, more focused modules?**
  _Cohesion score 0.13911290322580644 - nodes in this community are weakly interconnected._
- **Why does `DinoPatchDistance` connect `DinoPatchDistance` to `train_student.py`, `losses.py`, `test_ml_pipeline.py`, `NAFNetSmall`?**
  _High betweenness centrality (0.015) - this node is a cross-community bridge._
- **Should `forge.py` be split into smaller, more focused modules?**
  _Cohesion score 0.14153846153846153 - nodes in this community are weakly interconnected._