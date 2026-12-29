# Graph Report - pixel16-studio  (2026-12-29)

## Corpus Check
- 119 files · ~99,951 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 17 file(s) not represented in the graph (top: (none) 15, .example 2)

## Summary
- 1212 nodes · 3114 edges · 68 communities (62 shown, 6 thin omitted)
- Extraction: 98% EXTRACTED · 2% INFERRED · 0% AMBIGUOUS · INFERRED: 54 edges (avg confidence: 0.86)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `9074e919`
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
- lpips_factory.py
- hero.py
- test_smoke_prep.py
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
- train_student.py
- App.tsx
- neural.py
- preflight.py
- test_edge_cases.py
- spatial.py
- verified
- generate_pairs
- colab_job.py
- analyze
- _nms_faces

## God Nodes (most connected - your core abstractions)
1. `preflight()` - 28 edges
2. `check()` - 27 edges
3. `convert()` - 27 edges
4. `fixture()` - 26 edges
5. `screen()` - 24 edges
6. `generate_pairs()` - 24 edges
7. `run()` - 23 edges
8. `canny_edges()` - 22 edges
9. `post()` - 22 edges
10. `PairTarDataset` - 21 edges

## Surprising Connections (you probably didn't know these)
- `generate_audited()` --indirect_call--> `stage()`  [INFERRED]
  tests/test_ml_pipeline.py → ml/c1_job.py
- `allocate()` --indirect_call--> `error()`  [INFERRED]
  tests/test_c1.py → api/main.py
- `test_unpinned_and_tampered_student_rejected()` --indirect_call--> `weights()`  [INFERRED]
  tests/test_neural_gate.py → ml/losses.py
- `test_tables()` --indirect_call--> `adaptive()`  [INFERRED]
  tests/test_engine.py → engine/color.py
- `test_hardware_retry_only_on_503()` --calls--> `allocate_session()`  [EXTRACTED]
  tests/test_c1.py → ml/forge.py

## Import Cycles
- None detected.

## Communities (68 total, 6 thin omitted)

### Community 0 - "test_neural_gate.py"
Cohesion: 0.13
Nodes (14): chunk(), circle_models(), image(), post(), test_avatar_64_max_colors_24(), test_conversion(), test_convert_concurrency_limit(), test_inputs() (+6 more)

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
Cohesion: 0.12
Nodes (17): allocate_session(), forge_candidate(), validate_generation_plan(), _asset(), build_exemplar_bank(), validate_bank_manifest(), validate_sprite_record(), screen() (+9 more)

### Community 5 - "TASK-03.json"
Cohesion: 0.17
Nodes (22): ApiClientError, apiUrl(), convertImage(), DEFAULT_API_BASE_URL, differsFromSample(), displayApiTarget(), fetchHealth(), fetchJson() (+14 more)

### Community 6 - "teachers.py"
Cohesion: 0.16
Nodes (10): device_config(), generate(), main(), mannequin(), load_teacher(), SDXLLightningAdapterTeacher, sha256_file(), verify_artifact_manifest() (+2 more)

### Community 7 - "main.rs"
Cohesion: 0.11
Nodes (19): eslint, jsdom, tailwindcss, @testing-library/user-event, @types/node, @types/react, @types/react-dom, typescript (+11 more)

### Community 8 - "train"
Cohesion: 0.19
Nodes (9): _as_rgb(), _augment(), _autocast(), evaluate(), _palette_accuracy(), _palette_promotion_gate(), _palette_tensor(), _project_and_ssim() (+1 more)

### Community 9 - "test_engine.py"
Cohesion: 0.18
Nodes (22): convert(), encode(), hex_file(), verify(), ssim(), calibrate(), measure(), test_avatar_separation() (+14 more)

### Community 10 - "NAFNetSmall"
Cohesion: 0.12
Nodes (6): LayerNorm2d, NAFBlock, NAFNetSmall, PresetFiLM, test_replicate_padding_prevents_pink_synthetic_portrait_border(), test_theme_none_is_exact_and_theme_conditioning_is_live()

### Community 11 - "pixel16-decode"
Cohesion: 0.10
Nodes (20): compilerOptions, allowImportingTsExtensions, isolatedModules, jsx, lib, module, moduleDetection, moduleResolution (+12 more)

### Community 13 - "test_neural_gate.py"
Cohesion: 0.23
Nodes (13): load_student(), check(), assert_fallback(), post_gate(), student_graph(), test_exact_floor_and_next_float_below(), test_icon_routes_v1_by_default_and_honors_override(), test_invariant_rejection_and_failed_retry() (+5 more)

### Community 14 - "test_detect.py"
Cohesion: 0.15
Nodes (11): record(), subject(), test_neighbor_and_detached_mask(), test_face_precedes_segmentation(), unexpected(), test_no_dominant_subject(), test_nonportrait_bytes_independent_of_models(), test_subgrid_avatar_shares_inference() (+3 more)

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
Cohesion: 0.21
Nodes (15): pixel_hash(), _render_v1(), _split_for(), _assign_and_interleave(), _assign_and_interleave_medium(), _build_hf_manifests(), _crop_fit(), _download_oi_image() (+7 more)

### Community 26 - "c1_job.py"
Cohesion: 0.12
Nodes (16): main(), release(), run(), _save(), stage(), checkpoints(), scope(), job_inputs() (+8 more)

### Community 27 - "test_ml_pipeline.py"
Cohesion: 0.20
Nodes (13): _dir_manifest(), _group_for_split(), _make_source_pair(), MismatchTeacher, SameIdentity, SameTeacher, _source_entry(), test_c1_pair_archive_uses_audited_candidate() (+5 more)

### Community 28 - "NAFNetSmall"
Cohesion: 0.17
Nodes (6): export_model(), _fp16_convolution_weights(), main(), _prepare_canvas(), parameter_count(), test_nafnet_small_parameters_and_preset_shapes()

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
Cohesion: 0.18
Nodes (11): distillation_loss(), lab_ssim_loss(), LPIPSFeatureDistance, oklab_l1(), palette_ste_loss(), patchgan_discriminator_loss(), patchgan_generator_loss(), rgb_to_oklab() (+3 more)

### Community 34 - "test_framing.py"
Cohesion: 0.20
Nodes (11): CutoutUnavailable, Models, render(), test_avatar_cutout_64_sel_out(), test_lite_and_contain(), test_recovery(), lite(), test_registration() (+3 more)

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
Cohesion: 0.12
Nodes (21): adaptive(), brand(), nearest(), oklab(), project(), srgb(), grade(), smooth() (+13 more)

### Community 39 - "@reticlehq/react"
Cohesion: 0.40
Nodes (4): @reticlehq/react, @reticlehq/react@4.3.0, ImportMeta, ImportMetaEnv

### Community 44 - "lpips_factory.py"
Cohesion: 0.33
Nodes (5): _gabor_3x3(), _mixing_weights(), MultiScalePerceptualNet, _normalize_kernel(), _stage1_weights()

### Community 45 - "hero.py"
Cohesion: 0.11
Nodes (9): IdentityRejected, decode_latents(), best(), render_stages(), render(), remove_key(), test_adaptive_matte(), test_hero_body_conditioning_and_deadline() (+1 more)

### Community 46 - "test_smoke_prep.py"
Cohesion: 0.12
Nodes (14): build_multiscale_perceptual_features(), write_cleanroom_lpips_bundle(), canny_edges(), load_lpips(), verify_lpips_bundle(), test_lpips_manifest_validation_and_factory_allowlist(), _group_for_split(), test_canny_edges_deterministic_opaque_and_transparent() (+6 more)

### Community 47 - "PairTarDataset"
Cohesion: 0.15
Nodes (3): _render_samples(), Pair, PairTarDataset

### Community 48 - "DinoPatchDistance"
Cohesion: 0.13
Nodes (12): DinoPatchDistance, PatchDiscriminator, main(), test_all_five_loss_terms_backpropagate_finite_gradients(), test_cpu_one_step_and_fp16_onnx_runtime_parity(), test_frozen_patch_schedule(), test_pair_tar_dataset_indexes_once_and_reuses_handle(), test_sparse_ssim_and_nonfinite_rejection() (+4 more)

### Community 49 - "remote_weights.py"
Cohesion: 0.27
Nodes (7): ensure_job_weights(), ensure_recipe_weights(), ensure_remote_artifact(), ensure_remote_directory(), read_teacher(), _safe_rel_path(), _stream_verified()

### Community 50 - "run_c1_remote.py"
Cohesion: 0.20
Nodes (9): extract_data(), main(), curl(), main(), main(), heartbeat(), mirror_loras(), mirror_pairs() (+1 more)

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
Cohesion: 0.14
Nodes (11): grid_dimensions(), fit(), _contain(), _cutout(), _portrait(), _portrait_with_face(), prepare(), prepare_with_roi() (+3 more)

### Community 55 - "TASK-08.json"
Cohesion: 0.12
Nodes (15): acceptanceCriteria, category, dependencies, description, execution, flows, id, milestone (+7 more)

### Community 56 - "batch"
Cohesion: 0.15
Nodes (12): exemplar_batch(), batch(), face_counter(), count(), silhouette(), template(), test_batch_filters_and_contact(), embedding() (+4 more)

### Community 57 - "train_student.py"
Cohesion: 0.17
Nodes (6): _nonempty_str(), _resolve_asset(), validate_source_row(), verify_dinov2_bundle(), _verify_source(), main()

### Community 58 - "App.tsx"
Cohesion: 0.22
Nodes (9): react, App(), handleConvert(), handlePresetChange(), getBundledPalettes(), resolveInitialApiMode(), createDefaultParams(), isValidGridSize() (+1 more)

### Community 59 - "neural.py"
Cohesion: 0.17
Nodes (7): _adapter(), _bilinear_rgb(), _faces(), load_models(), _mask(), render(), _session()

### Community 60 - "preflight.py"
Cohesion: 0.21
Nodes (9): _load_rgba(), validate_manifest_coverage(), validate_source_geometry(), main(), _path(), preflight(), _verify_dir_or_remote(), validate_smoke_bundle() (+1 more)

### Community 61 - "test_edge_cases.py"
Cohesion: 0.32
Nodes (11): decode(), encoded(), marked(), test_color_inputs(), test_grid(), test_invalid_inputs(), test_nearest(), test_orientation_before_detector() (+3 more)

### Community 62 - "spatial.py"
Cohesion: 0.22
Nodes (7): linear(), predict(), area(), _cel_smooth(), _clean_avatar_mask(), collapse(), test_coverage()

### Community 63 - "verified"
Cohesion: 0.22
Nodes (3): verified(), verify_file(), fetch()

### Community 64 - "generate_pairs"
Cohesion: 0.22
Nodes (4): generate_pairs(), main(), _native_identity_ssim(), _native_input()

### Community 66 - "analyze"
Cohesion: 0.40
Nodes (3): analyze(), base(), segment()

### Community 67 - "_nms_faces"
Cohesion: 0.40
Nodes (3): _canny_single(), _nms_faces(), test_nms_faces_merges_overlapping_detections()

## Knowledge Gaps
- **1 isolated node(s):** `pixel16-decode`
  These have ≤1 connection - possible missing edges. (Counts symbols only; 501 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **6 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `PairTarDataset` connect `PairTarDataset` to `colab_job.py`, `train`, `DinoPatchDistance`, `train_student.py`, `test_ml_pipeline.py`, `NAFNetSmall`?**
  _High betweenness centrality (0.011) - this node is a cross-community bridge._
- **What connects `pixel16-decode` to the rest of the system?**
  _1 weakly-connected nodes found - possible missing edges._
- **Should `test_neural_gate.py` be split into smaller, more focused modules?**
  _Cohesion score 0.13333333333333333 - nodes in this community are weakly interconnected._
- **Why does `load_teacher()` connect `teachers.py` to `generate_pairs`, `colab_job.py`, `json`, `train_student.py`, `c1_job.py`?**
  _High betweenness centrality (0.010) - this node is a cross-community bridge._
- **Should `main.py` be split into smaller, more focused modules?**
  _Cohesion score 0.08502024291497975 - nodes in this community are weakly interconnected._
- **Why does `canny_edges()` connect `test_smoke_prep.py` to `analyze`, `_nms_faces`, `json`, `color.py`, `teachers.py`, `hero.py`, `batch`, `prepare_smoke_sources.py`, `c1_job.py`?**
  _High betweenness centrality (0.010) - this node is a cross-community bridge._
- **Should `ConvertControls.tsx` be split into smaller, more focused modules?**
  _Cohesion score 0.13911290322580644 - nodes in this community are weakly interconnected._