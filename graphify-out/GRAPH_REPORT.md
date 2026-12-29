# Graph Report - pixel16-studio  (2026-12-29)

## Corpus Check
- 123 files · ~102,994 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 17 file(s) not represented in the graph (top: (none) 15, .example 2)

## Summary
- 1265 nodes · 3306 edges · 71 communities (60 shown, 11 thin omitted)
- Extraction: 98% EXTRACTED · 2% INFERRED · 0% AMBIGUOUS · INFERRED: 54 edges (avg confidence: 0.86)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `20f3c94e`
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
- devDependencies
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
- exemplar_batch
- losses.py
- spatial.py
- pixel16-decode
- validation.ts
- vitest
- color.py
- @reticlehq/react
- @testing-library/jest-dom
- tsconfig.json
- pixel16-decode
- cn
- hero.py
- test_smoke_prep.py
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
- _project_and_ssim
- App.tsx
- lpips_factory.py
- vitest
- test_edge_cases.py
- analyze
- validate_smoke_bundle
- preflight
- Image
- _nms_faces
- test_nonportrait_bytes_independent_of_models
- jsdom
- @types/react
- typescript

## God Nodes (most connected - your core abstractions)
1. `preflight()` - 29 edges
2. `fixture()` - 28 edges
3. `check()` - 27 edges
4. `convert()` - 27 edges
5. `remove_key()` - 26 edges
6. `run()` - 26 edges
7. `canny_edges()` - 24 edges
8. `screen()` - 24 edges
9. `generate_pairs()` - 24 edges
10. `post()` - 22 edges

## Surprising Connections (you probably didn't know these)
- `allocate()` --indirect_call--> `error()`  [INFERRED]
  tests/test_c1.py → api/main.py
- `generate_audited()` --indirect_call--> `stage()`  [INFERRED]
  tests/test_ml_pipeline.py → ml/c1_job.py
- `test_c1_stage_selection()` --calls--> `selected_stages()`  [EXTRACTED]
  tests/test_c1_run5.py → ml/c1_scope.py
- `test_recovery()` --uses--> `CutoutUnavailable`  [INFERRED]
  tests/test_framing.py → engine/framing.py
- `test_unpinned_and_tampered_student_rejected()` --indirect_call--> `weights()`  [INFERRED]
  tests/test_neural_gate.py → ml/losses.py

## Import Cycles
- None detected.

## Communities (71 total, 11 thin omitted)

### Community 0 - "test_neural_gate.py"
Cohesion: 0.14
Nodes (8): encode(), circle_models(), test_avatar_64_max_colors_24(), test_conversion(), test_convert_concurrency_limit(), test_invalid_requests(), test_routes(), segment()

### Community 1 - "main.py"
Cohesion: 0.09
Nodes (15): convert(), error(), health(), palettes(), process(), Studio, _animation_chunks(), bounded() (+7 more)

### Community 2 - "@playwright/test"
Cohesion: 0.29
Nodes (3): @playwright/test, @playwright/test@^1.50.0, TEST_PNG_PATH

### Community 3 - "ConvertControls.tsx"
Cohesion: 0.15
Nodes (17): ConvertControls(), framingLabel(), getLockedSwatches(), paletteTestId(), SwitchRow(), SwitchRowProps, themeTestId(), COPY (+9 more)

### Community 4 - "json"
Cohesion: 0.13
Nodes (16): validate_generation_plan(), main(), verify_directory_manifest(), _asset(), build_exemplar_bank(), validate_bank_manifest(), validate_sprite_record(), screen() (+8 more)

### Community 5 - "TASK-03.json"
Cohesion: 0.21
Nodes (19): ApiClientError, apiUrl(), convertImage(), DEFAULT_API_BASE_URL, differsFromSample(), displayApiTarget(), fetchHealth(), fetchJson() (+11 more)

### Community 6 - "test_c1_run5.py"
Cohesion: 0.19
Nodes (14): downloads(), full_body(), mannequin(), template(), frame(), synthetic_mask(), test_c1_aborted_download_inventory(), test_c1_canny_safe_box() (+6 more)

### Community 7 - "devDependencies"
Cohesion: 0.13
Nodes (17): eslint, @eslint/js, eslint-plugin-react-hooks, eslint-plugin-react-refresh, tailwindcss, @types/node, @types/react-dom, typescript-eslint (+9 more)

### Community 8 - "train"
Cohesion: 0.14
Nodes (9): _as_rgb(), _augment(), _autocast(), evaluate(), Pair, _palette_accuracy(), _palette_promotion_gate(), _palette_tensor() (+1 more)

### Community 9 - "test_engine.py"
Cohesion: 0.17
Nodes (25): convert(), hex_file(), verify(), ssim(), calibrate(), measure(), test_avatar_separation(), synthetic_mask() (+17 more)

### Community 10 - "NAFNetSmall"
Cohesion: 0.06
Nodes (18): export_model(), _fp16_convolution_weights(), main(), _prepare_canvas(), _gabor_3x3(), _mixing_weights(), MultiScalePerceptualNet, _normalize_kernel() (+10 more)

### Community 11 - "pixel16-decode"
Cohesion: 0.10
Nodes (20): compilerOptions, allowImportingTsExtensions, isolatedModules, jsx, lib, module, moduleDetection, moduleResolution (+12 more)

### Community 13 - "test_neural_gate.py"
Cohesion: 0.20
Nodes (14): load_student(), check(), assert_fallback(), post_gate(), student_graph(), test_exact_floor_and_next_float_below(), test_icon_routes_v1_by_default_and_honors_override(), test_invariant_rejection_and_failed_retry() (+6 more)

### Community 14 - "prepare_smoke_sources.py"
Cohesion: 0.10
Nodes (17): record(), subject(), Models, test_neighbor_and_detached_mask(), test_face_precedes_segmentation(), test_no_dominant_subject(), test_subgrid_avatar_shares_inference(), faces() (+9 more)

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
Cohesion: 0.19
Nodes (17): _portrait(), pixel_hash(), _render_v1(), _assign_and_interleave(), _assign_and_interleave_medium(), _build_hf_manifests(), _crop_fit(), _download_oi_image() (+9 more)

### Community 26 - "forge.py"
Cohesion: 0.15
Nodes (11): device_config(), forge_candidate(), generate(), main(), load_teacher(), SDXLLightningAdapterTeacher, sha256_file(), verify_artifact_manifest() (+3 more)

### Community 27 - "test_ml_pipeline.py"
Cohesion: 0.20
Nodes (15): generate_pairs(), _split_for(), _dir_manifest(), _group_for_split(), _make_source_pair(), MismatchTeacher, SameIdentity, SameTeacher (+7 more)

### Community 28 - "c1_job.py"
Cohesion: 0.17
Nodes (13): artifact_names(), pack_bank(), prerequisites(), restore(), main(), release(), run(), _save() (+5 more)

### Community 29 - "presets.ts"
Cohesion: 0.11
Nodes (27): handlePaletteChange(), handleSelectFile(), ASPECT_BOX, AVATAR_SUBTITLE, AxisStepper(), AxisStepperProps, GridTilePicker(), commitDimensions() (+19 more)

### Community 30 - "types.ts"
Cohesion: 0.16
Nodes (25): ConvertControlsProps, GridTilePickerProps, PixelStageProps, ZOOM_OPTIONS, StageOutputDetailsProps, StudioHeaderProps, CopyBundle, PresetSpec (+17 more)

### Community 31 - "PixelStage"
Cohesion: 0.17
Nodes (14): @base-ui/react, clsx, react-dom, tailwind-merge, dependencies, @base-ui/react@^1.0.0, clsx@^2.1.1, react@^19.0.0 (+6 more)

### Community 32 - "exemplar_batch"
Cohesion: 0.12
Nodes (10): allocate_session(), exemplar_batch(), face_counter(), count(), embedding(), test_c1_sequence_and_caps(), exemplars(), train() (+2 more)

### Community 33 - "losses.py"
Cohesion: 0.18
Nodes (11): distillation_loss(), lab_ssim_loss(), LPIPSFeatureDistance, oklab_l1(), palette_ste_loss(), patchgan_discriminator_loss(), patchgan_generator_loss(), rgb_to_oklab() (+3 more)

### Community 34 - "spatial.py"
Cohesion: 0.18
Nodes (8): linear(), predict(), area(), _cel_smooth(), _clean_avatar_mask(), collapse(), _native_input(), test_coverage()

### Community 35 - "pixel16-decode"
Cohesion: 0.25
Nodes (8): scripts, build, dev, lint, preview, test, test:e2e, typecheck

### Community 36 - "validation.ts"
Cohesion: 0.23
Nodes (14): PixelStage(), downloadArtifact(), engineBadgeClass(), formatEngineLabel(), StageOutputDetails(), ConversionResponse, PalettesResponse, ScaleFactor (+6 more)

### Community 37 - "vitest"
Cohesion: 0.25
Nodes (6): @reticlehq/vite-plugin, @tailwindcss/vite, @vitejs/plugin-react, @reticlehq/vite-plugin@4.3.0, @tailwindcss/vite@^4.1.0, @vitejs/plugin-react@^4.3.4

### Community 38 - "color.py"
Cohesion: 0.11
Nodes (22): adaptive(), brand(), nearest(), oklab(), project(), srgb(), grade(), smooth() (+14 more)

### Community 39 - "@reticlehq/react"
Cohesion: 0.40
Nodes (4): @reticlehq/react, @reticlehq/react@4.3.0, ImportMeta, ImportMetaEnv

### Community 44 - "cn"
Cohesion: 0.31
Nodes (7): formatBytes(), PhotoDropzone(), PhotoDropzoneProps, CapabilityChip(), CapabilityChipProps, StudioHeader(), cn()

### Community 45 - "hero.py"
Cohesion: 0.10
Nodes (11): DINOv2IdentityFloor, IdentityRejected, main(), decode_latents(), attach(), best(), render_stages(), render() (+3 more)

### Community 46 - "test_smoke_prep.py"
Cohesion: 0.12
Nodes (13): build_multiscale_perceptual_features(), write_cleanroom_lpips_bundle(), canny_edges(), load_lpips(), verify_lpips_bundle(), test_lpips_manifest_validation_and_factory_allowlist(), _group_for_split(), test_canny_edges_deterministic_opaque_and_transparent() (+5 more)

### Community 48 - "DinoPatchDistance"
Cohesion: 0.17
Nodes (8): DinoPatchDistance, PatchDiscriminator, main(), test_all_five_loss_terms_backpropagate_finite_gradients(), test_frozen_patch_schedule(), test_training_loop_reports_real_v1_baseline_and_parity(), __init__(), TinyEncoder

### Community 49 - "remote_weights.py"
Cohesion: 0.14
Nodes (12): main(), ensure_job_weights(), ensure_recipe_weights(), ensure_remote_artifact(), ensure_remote_directory(), isnet_pin(), read_teacher(), _safe_rel_path() (+4 more)

### Community 50 - "run_c1_remote.py"
Cohesion: 0.21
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
Cohesion: 0.13
Nodes (13): grid_dimensions(), fit(), _contain(), _cutout(), CutoutUnavailable, _portrait_with_face(), prepare(), prepare_with_roi() (+5 more)

### Community 55 - "TASK-08.json"
Cohesion: 0.12
Nodes (15): acceptanceCriteria, category, dependencies, description, execution, flows, id, milestone (+7 more)

### Community 56 - "test_c1.py"
Cohesion: 0.12
Nodes (19): checkpoints(), scope(), job_inputs(), batch(), curate(), silhouette(), remove_key(), snap() (+11 more)

### Community 57 - "_project_and_ssim"
Cohesion: 0.25
Nodes (4): _project_and_ssim(), test_pair_tar_dataset_indexes_once_and_reuses_handle(), test_sparse_ssim_and_nonfinite_rejection(), _write_archive()

### Community 58 - "App.tsx"
Cohesion: 0.20
Nodes (10): react, App(), handleConvert(), handlePresetChange(), AppProps, getBundledPalettes(), resolveInitialApiMode(), createDefaultParams() (+2 more)

### Community 59 - "lpips_factory.py"
Cohesion: 0.24
Nodes (5): _bilinear_rgb(), _faces(), load_models(), _mask(), isnet()

### Community 60 - "vitest"
Cohesion: 0.29
Nodes (6): @testing-library/react, @testing-library/user-event, vitest, @testing-library/react@^16.2.0, @testing-library/user-event@^14.6.0, vitest@^3.0.8

### Community 61 - "test_edge_cases.py"
Cohesion: 0.24
Nodes (17): decode(), chunk(), image(), post(), test_inputs(), test_orientation(), encoded(), marked() (+9 more)

### Community 62 - "analyze"
Cohesion: 0.40
Nodes (3): analyze(), base(), segment()

### Community 63 - "validate_smoke_bundle"
Cohesion: 0.14
Nodes (5): _adapter(), _session(), verified(), verify_file(), fetch()

### Community 64 - "preflight"
Cohesion: 0.15
Nodes (13): _load_rgba(), _nonempty_str(), _resolve_asset(), validate_manifest_coverage(), validate_source_geometry(), validate_source_row(), verify_dinov2_bundle(), _verify_source() (+5 more)

### Community 66 - "_nms_faces"
Cohesion: 0.40
Nodes (3): _canny_single(), _nms_faces(), test_nms_faces_merges_overlapping_detections()

## Knowledge Gaps
- **1 isolated node(s):** `pixel16-decode`
  These have ≤1 connection - possible missing edges. (Counts symbols only; 512 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **11 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `area()` connect `spatial.py` to `color.py`, `test_engine.py`, `NAFNetSmall`, `test_neural_gate.py`, `numpy`, `lpips_factory.py`?**
  _High betweenness centrality (0.010) - this node is a cross-community bridge._
- **What connects `pixel16-decode` to the rest of the system?**
  _1 weakly-connected nodes found - possible missing edges._
- **Should `test_neural_gate.py` be split into smaller, more focused modules?**
  _Cohesion score 0.1437908496732026 - nodes in this community are weakly interconnected._
- **Why does `remove_key()` connect `test_c1.py` to `json`, `color.py`, `test_c1_run5.py`, `hero.py`, `forge.py`, `lpips_factory.py`?**
  _High betweenness centrality (0.010) - this node is a cross-community bridge._
- **Should `main.py` be split into smaller, more focused modules?**
  _Cohesion score 0.08819345661450925 - nodes in this community are weakly interconnected._
- **Why does `analyze()` connect `analyze` to `test_smoke_prep.py`, `hero.py`, `color.py`?**
  _High betweenness centrality (0.009) - this node is a cross-community bridge._
- **Should `json` be split into smaller, more focused modules?**
  _Cohesion score 0.13076923076923078 - nodes in this community are weakly interconnected._