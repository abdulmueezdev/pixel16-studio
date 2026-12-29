# Graph Report - pixel16-studio  (2026-12-30)

## Corpus Check
- 123 files · ~104,276 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 17 file(s) not represented in the graph (top: (none) 15, .example 2)

## Summary
- 1273 nodes · 3338 edges · 67 communities (62 shown, 5 thin omitted)
- Extraction: 98% EXTRACTED · 2% INFERRED · 0% AMBIGUOUS · INFERRED: 54 edges (avg confidence: 0.86)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `c57773df`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- test_api.py
- main.py
- @playwright/test
- ConvertControls.tsx
- screen
- TASK-03.json
- test_c1_run5.py
- devDependencies
- train
- test_engine.py
- model.py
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
- prepare_smoke_sources.py
- forge.py
- test_ml_pipeline.py
- c1_job.py
- presets.ts
- types.ts
- PixelStage
- test_c1.py
- losses.py
- NAFNetSmall
- pixel16-decode
- PixelStage.tsx
- vitest
- color.py
- @reticlehq/react
- @testing-library/jest-dom
- tsconfig.json
- pixel16-decode
- gen_pairs.py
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
- test_smoke_prep.py
- json
- App.tsx
- lpips_factory.py
- spatial.py
- test_edge_cases.py
- analyze
- validate_smoke_bundle
- lpips_factory.py
- template
- eslint.config.js

## God Nodes (most connected - your core abstractions)
1. `preflight()` - 29 edges
2. `fixture()` - 28 edges
3. `check()` - 27 edges
4. `convert()` - 27 edges
5. `remove_key()` - 26 edges
6. `run()` - 26 edges
7. `canny_edges()` - 24 edges
8. `generate_pairs()` - 24 edges
9. `screen()` - 24 edges
10. `post()` - 22 edges

## Surprising Connections (you probably didn't know these)
- `generate_audited()` --indirect_call--> `stage()`  [INFERRED]
  tests/test_ml_pipeline.py → ml/c1_job.py
- `test_adaptive_matte()` --calls--> `remove_key()`  [EXTRACTED]
  tests/test_c1.py → ml/themes/identity.py
- `allocate()` --indirect_call--> `error()`  [INFERRED]
  tests/test_c1.py → api/main.py
- `test_recovery()` --uses--> `CutoutUnavailable`  [INFERRED]
  tests/test_framing.py → engine/framing.py
- `test_unpinned_and_tampered_student_rejected()` --indirect_call--> `weights()`  [INFERRED]
  tests/test_neural_gate.py → ml/losses.py

## Import Cycles
- None detected.

## Communities (67 total, 5 thin omitted)

### Community 0 - "test_api.py"
Cohesion: 0.14
Nodes (14): encode(), chunk(), circle_models(), image(), post(), test_avatar_64_max_colors_24(), test_conversion(), test_convert_concurrency_limit() (+6 more)

### Community 1 - "main.py"
Cohesion: 0.09
Nodes (16): convert(), error(), health(), palettes(), process(), Studio, _animation_chunks(), bounded() (+8 more)

### Community 2 - "@playwright/test"
Cohesion: 0.29
Nodes (3): @playwright/test, @playwright/test@^1.50.0, TEST_PNG_PATH

### Community 3 - "ConvertControls.tsx"
Cohesion: 0.14
Nodes (26): AppProps, ConvertControls(), ConvertControlsProps, framingLabel(), getLockedSwatches(), paletteTestId(), SwitchRow(), SwitchRowProps (+18 more)

### Community 4 - "screen"
Cohesion: 0.17
Nodes (13): _asset(), build_exemplar_bank(), validate_bank_manifest(), validate_sprite_record(), screen(), verify_pins(), train(), test_c1_pins_stream_sizes_and_digests() (+5 more)

### Community 5 - "TASK-03.json"
Cohesion: 0.17
Nodes (22): ApiClientError, apiUrl(), convertImage(), DEFAULT_API_BASE_URL, differsFromSample(), displayApiTarget(), fetchHealth(), fetchJson() (+14 more)

### Community 6 - "test_c1_run5.py"
Cohesion: 0.11
Nodes (24): curate(), centered_components(), remove_key(), prompt_for(), snap(), training_canvas(), _training_dtype(), test_c1_cpu_replay() (+16 more)

### Community 7 - "devDependencies"
Cohesion: 0.11
Nodes (19): eslint, jsdom, tailwindcss, @testing-library/user-event, @types/node, @types/react, @types/react-dom, typescript (+11 more)

### Community 8 - "train"
Cohesion: 0.15
Nodes (10): border_delta(), _as_rgb(), _augment(), _autocast(), evaluate(), _palette_accuracy(), _palette_promotion_gate(), _palette_tensor() (+2 more)

### Community 9 - "test_engine.py"
Cohesion: 0.17
Nodes (26): convert(), hex_file(), verify(), ssim(), calibrate(), measure(), test_avatar_separation(), synthetic_mask() (+18 more)

### Community 10 - "model.py"
Cohesion: 0.14
Nodes (4): LayerNorm2d, NAFBlock, PresetFiLM, test_replicate_padding_prevents_pink_synthetic_portrait_border()

### Community 11 - "pixel16-decode"
Cohesion: 0.10
Nodes (20): compilerOptions, allowImportingTsExtensions, isolatedModules, jsx, lib, module, moduleDetection, moduleResolution (+12 more)

### Community 13 - "test_neural_gate.py"
Cohesion: 0.20
Nodes (14): load_student(), check(), assert_fallback(), post_gate(), student_graph(), test_exact_floor_and_next_float_below(), test_icon_routes_v1_by_default_and_honors_override(), test_invariant_rejection_and_failed_retry() (+6 more)

### Community 14 - "prepare_smoke_sources.py"
Cohesion: 0.18
Nodes (13): subject(), Models, test_neighbor_and_detached_mask(), test_face_precedes_segmentation(), unexpected(), test_no_dominant_subject(), test_nonportrait_bytes_independent_of_models(), test_subgrid_avatar_shares_inference() (+5 more)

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
Cohesion: 0.19
Nodes (18): _portrait(), pixel_hash(), _render_v1(), _assign_and_interleave(), _assign_and_interleave_medium(), _build_hf_manifests(), canny_edges(), _canny_single() (+10 more)

### Community 26 - "forge.py"
Cohesion: 0.12
Nodes (13): allocate_session(), device_config(), forge_candidate(), generate(), main(), validate_generation_plan(), load_teacher(), SDXLLightningAdapterTeacher (+5 more)

### Community 27 - "test_ml_pipeline.py"
Cohesion: 0.18
Nodes (15): _dir_manifest(), _group_for_split(), _make_source_pair(), MismatchTeacher, SameIdentity, SameTeacher, _source_entry(), test_c1_pair_archive_uses_audited_candidate() (+7 more)

### Community 28 - "c1_job.py"
Cohesion: 0.12
Nodes (17): artifact_names(), downloads(), pack_bank(), prerequisites(), restore(), release(), run(), _save() (+9 more)

### Community 29 - "presets.ts"
Cohesion: 0.09
Nodes (33): handlePaletteChange(), handleSelectFile(), ASPECT_BOX, AVATAR_SUBTITLE, AxisStepper(), AxisStepperProps, GridTilePicker(), commitDimensions() (+25 more)

### Community 30 - "types.ts"
Cohesion: 0.16
Nodes (12): @testing-library/react, vitest, COPY, ApiErrorPayload, ConversionManifest, ConversionResponse, ConversionTelemetry, EngineMode (+4 more)

### Community 31 - "PixelStage"
Cohesion: 0.17
Nodes (14): @base-ui/react, clsx, react-dom, tailwind-merge, dependencies, @base-ui/react@^1.0.0, clsx@^2.1.1, react@^19.0.0 (+6 more)

### Community 32 - "test_c1.py"
Cohesion: 0.11
Nodes (16): checkpoints(), scope(), job_inputs(), batch(), silhouette(), recipe(), test_adaptive_matte(), test_batch_filters_and_contact() (+8 more)

### Community 33 - "losses.py"
Cohesion: 0.19
Nodes (11): distillation_loss(), lab_ssim_loss(), LPIPSFeatureDistance, oklab_l1(), palette_ste_loss(), patchgan_discriminator_loss(), patchgan_generator_loss(), rgb_to_oklab() (+3 more)

### Community 34 - "NAFNetSmall"
Cohesion: 0.12
Nodes (10): export_model(), _fp16_convolution_weights(), main(), _prepare_canvas(), NAFNetSmall, parameter_count(), test_cpu_one_step_and_fp16_onnx_runtime_parity(), test_nafnet_small_parameters_and_preset_shapes() (+2 more)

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
Nodes (19): adaptive(), brand(), nearest(), oklab(), project(), srgb(), fit(), grade() (+11 more)

### Community 39 - "@reticlehq/react"
Cohesion: 0.40
Nodes (4): @reticlehq/react, @reticlehq/react@4.3.0, ImportMeta, ImportMetaEnv

### Community 44 - "gen_pairs.py"
Cohesion: 0.14
Nodes (12): generate_pairs(), _load_rgba(), main(), _native_identity_ssim(), _native_input(), _nonempty_str(), _resolve_asset(), _split_for() (+4 more)

### Community 45 - "hero.py"
Cohesion: 0.11
Nodes (12): DINOv2IdentityFloor, IdentityRejected, decode_latents(), attach(), best(), render_stages(), render(), two_pass() (+4 more)

### Community 46 - "load_lpips"
Cohesion: 0.38
Nodes (3): load_lpips(), verify_lpips_bundle(), test_lpips_manifest_validation_and_factory_allowlist()

### Community 47 - "PairTarDataset"
Cohesion: 0.17
Nodes (3): _render_samples(), Pair, PairTarDataset

### Community 48 - "DinoPatchDistance"
Cohesion: 0.14
Nodes (8): DinoPatchDistance, PatchDiscriminator, main(), test_all_five_loss_terms_backpropagate_finite_gradients(), test_frozen_patch_schedule(), test_sparse_ssim_and_nonfinite_rejection(), __init__(), TinyEncoder

### Community 49 - "remote_weights.py"
Cohesion: 0.22
Nodes (9): ensure_job_weights(), ensure_recipe_weights(), ensure_remote_artifact(), ensure_remote_directory(), isnet_pin(), _safe_rel_path(), _stream_verified(), validate_remote_manifest() (+1 more)

### Community 50 - "run_c1_remote.py"
Cohesion: 0.20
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
Cohesion: 0.10
Nodes (15): record(), grid_dimensions(), _contain(), _cutout(), CutoutUnavailable, _portrait_with_face(), prepare(), prepare_with_roi() (+7 more)

### Community 55 - "TASK-08.json"
Cohesion: 0.12
Nodes (15): acceptanceCriteria, category, dependencies, description, execution, flows, id, milestone (+7 more)

### Community 56 - "test_smoke_prep.py"
Cohesion: 0.14
Nodes (9): _nms_faces(), _group_for_split(), test_canny_edges_deterministic_opaque_and_transparent(), test_generate_pairs_rejects_degenerate_output_and_honors_custom_floors(), test_nms_faces_merges_overlapping_detections(), test_per_preset_dinov2_min_cosine_validation_and_enforcement(), test_preflight_accepts_remote_manifests_and_blocks_oversized_pixel_art(), test_validate_remote_manifest_enforces_pinning_and_license() (+1 more)

### Community 57 - "json"
Cohesion: 0.30
Nodes (8): main(), validate_source_geometry(), main(), _path(), preflight(), _verify_dir_or_remote(), main(), read_teacher()

### Community 58 - "App.tsx"
Cohesion: 0.22
Nodes (9): react, App(), handleConvert(), handlePresetChange(), getBundledPalettes(), resolveInitialApiMode(), createDefaultParams(), isValidGridSize() (+1 more)

### Community 59 - "lpips_factory.py"
Cohesion: 0.12
Nodes (9): _adapter(), _bilinear_rgb(), _faces(), load_models(), _mask(), _session(), isnet(), test_grid_bounds() (+1 more)

### Community 60 - "spatial.py"
Cohesion: 0.22
Nodes (7): linear(), predict(), area(), _cel_smooth(), _clean_avatar_mask(), collapse(), test_coverage()

### Community 61 - "test_edge_cases.py"
Cohesion: 0.32
Nodes (11): decode(), encoded(), marked(), test_color_inputs(), test_grid(), test_invalid_inputs(), test_nearest(), test_orientation_before_detector() (+3 more)

### Community 62 - "analyze"
Cohesion: 0.40
Nodes (3): analyze(), base(), segment()

### Community 63 - "validate_smoke_bundle"
Cohesion: 0.15
Nodes (4): verified(), verify_file(), main(), fetch()

### Community 64 - "lpips_factory.py"
Cohesion: 0.20
Nodes (8): build_multiscale_perceptual_features(), _gabor_3x3(), _mixing_weights(), MultiScalePerceptualNet, _normalize_kernel(), _stage1_weights(), write_cleanroom_lpips_bundle(), test_cleanroom_lpips_bundle_loads_and_backprops_all_preset_sizes()

### Community 65 - "template"
Cohesion: 0.33
Nodes (7): exemplar_batch(), full_body(), mannequin(), face_counter(), count(), template(), test_c1_canny_safe_box()

### Community 66 - "eslint.config.js"
Cohesion: 0.22
Nodes (8): @eslint/js, eslint-plugin-react-hooks, eslint-plugin-react-refresh, typescript-eslint, @eslint/js@^9.22.0, eslint-plugin-react-hooks@^5.1.0, eslint-plugin-react-refresh@^0.4.19, typescript-eslint@^8.26.0

## Knowledge Gaps
- **1 isolated node(s):** `pixel16-decode`
  These have ≤1 connection - possible missing edges. (Counts symbols only; 511 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **5 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `PairTarDataset` connect `PairTarDataset` to `NAFNetSmall`, `train`, `load_lpips`, `DinoPatchDistance`, `test_ml_pipeline.py`, `validate_smoke_bundle`?**
  _High betweenness centrality (0.017) - this node is a cross-community bridge._
- **What connects `pixel16-decode` to the rest of the system?**
  _1 weakly-connected nodes found - possible missing edges._
- **Should `test_api.py` be split into smaller, more focused modules?**
  _Cohesion score 0.14333333333333334 - nodes in this community are weakly interconnected._
- **Why does `NAFNetSmall` connect `NAFNetSmall` to `train`, `model.py`, `DinoPatchDistance`, `test_ml_pipeline.py`, `validate_smoke_bundle`?**
  _High betweenness centrality (0.015) - this node is a cross-community bridge._
- **Should `main.py` be split into smaller, more focused modules?**
  _Cohesion score 0.08502024291497975 - nodes in this community are weakly interconnected._
- **Why does `LPIPSFeatureDistance` connect `losses.py` to `train`, `load_lpips`?**
  _High betweenness centrality (0.014) - this node is a cross-community bridge._
- **Should `ConvertControls.tsx` be split into smaller, more focused modules?**
  _Cohesion score 0.13911290322580644 - nodes in this community are weakly interconnected._