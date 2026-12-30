# Graph Report - pixel16-studio  (2026-12-30)

## Corpus Check
- 128 files · ~114,314 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 17 file(s) not represented in the graph (top: (none) 15, .example 2)

## Summary
- 1309 nodes · 3510 edges · 71 communities (63 shown, 8 thin omitted)
- Extraction: 98% EXTRACTED · 2% INFERRED · 0% AMBIGUOUS · INFERRED: 56 edges (avg confidence: 0.86)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `8c47de6d`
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
- sha256_file
- test_ml_pipeline.py
- forge.py
- presets.ts
- types.ts
- PixelStage
- test_c1.py
- losses.py
- NAFNetSmall
- pixel16-decode
- validation.ts
- vitest
- color.py
- @reticlehq/react
- @testing-library/jest-dom
- tsconfig.json
- pixel16-decode
- gen_pairs.py
- render_stages
- json
- PairTarDataset
- remove_key
- remote_weights.py
- run_c1_remote.py
- TASK-C1.json
- TASK-C2.json
- TASK-C3.json
- numpy
- TASK-08.json
- DinoPatchDistance
- run_retrain_pilot.sh
- App.tsx
- lpips_factory.py
- test_detect.py
- test_edge_cases.py
- c1_job.py
- identity.py
- cn
- best
- vitest
- analyze
- jsdom
- @types/react
- typescript

## God Nodes (most connected - your core abstractions)
1. `preflight()` - 29 edges
2. `fixture()` - 29 edges
3. `check()` - 27 edges
4. `convert()` - 27 edges
5. `canny_edges()` - 26 edges
6. `sha256_file()` - 26 edges
7. `run()` - 26 edges
8. `remove_key()` - 26 edges
9. `training_rows()` - 24 edges
10. `generate_pairs()` - 24 edges

## Surprising Connections (you probably didn't know these)
- `generate_audited()` --indirect_call--> `stage()`  [INFERRED]
  tests/test_ml_pipeline.py → ml/c1_job.py
- `allocate()` --indirect_call--> `error()`  [INFERRED]
  tests/test_c1.py → api/main.py
- `test_replicate_padding_prevents_pink_synthetic_portrait_border()` --uses--> `LayerNorm2d`  [INFERRED]
  tests/test_ml_pipeline.py → ml/model.py
- `test_unpinned_and_tampered_student_rejected()` --indirect_call--> `weights()`  [INFERRED]
  tests/test_neural_gate.py → ml/losses.py
- `test_tables()` --indirect_call--> `adaptive()`  [INFERRED]
  tests/test_engine.py → engine/color.py

## Import Cycles
- None detected.

## Communities (71 total, 8 thin omitted)

### Community 0 - "test_api.py"
Cohesion: 0.14
Nodes (7): encode(), circle_models(), test_avatar_64_max_colors_24(), test_conversion(), test_convert_concurrency_limit(), test_invalid_requests(), test_routes()

### Community 1 - "main.py"
Cohesion: 0.09
Nodes (16): convert(), error(), health(), palettes(), process(), Studio, _animation_chunks(), bounded() (+8 more)

### Community 2 - "@playwright/test"
Cohesion: 0.29
Nodes (3): @playwright/test, @playwright/test@^1.50.0, TEST_PNG_PATH

### Community 3 - "ConvertControls.tsx"
Cohesion: 0.15
Nodes (17): ConvertControls(), framingLabel(), getLockedSwatches(), paletteTestId(), SwitchRow(), SwitchRowProps, themeTestId(), COPY (+9 more)

### Community 4 - "screen"
Cohesion: 0.20
Nodes (11): forge_candidate(), _asset(), build_exemplar_bank(), validate_bank_manifest(), validate_sprite_record(), _record(), test_exemplar_bank_and_sprite_export_are_provenance_gated(), test_exemplar_bank_rejects_game_asset_provenance() (+3 more)

### Community 5 - "TASK-03.json"
Cohesion: 0.21
Nodes (19): ApiClientError, apiUrl(), convertImage(), DEFAULT_API_BASE_URL, differsFromSample(), displayApiTarget(), fetchHealth(), fetchJson() (+11 more)

### Community 6 - "test_c1_run5.py"
Cohesion: 0.14
Nodes (19): downloads(), full_body(), prompt_for(), training_canvas(), frame(), synthetic_mask(), test_c1_aborted_download_inventory(), test_c1_canny_safe_box() (+11 more)

### Community 7 - "devDependencies"
Cohesion: 0.13
Nodes (17): eslint, @eslint/js, eslint-plugin-react-hooks, eslint-plugin-react-refresh, tailwindcss, @types/node, @types/react-dom, typescript-eslint (+9 more)

### Community 8 - "train"
Cohesion: 0.20
Nodes (8): _as_rgb(), _augment(), _autocast(), evaluate(), _palette_accuracy(), _palette_promotion_gate(), _palette_tensor(), train()

### Community 9 - "test_engine.py"
Cohesion: 0.17
Nodes (20): convert(), hex_file(), verify(), ssim(), measure(), synthetic_mask(), decode(), fixture() (+12 more)

### Community 10 - "model.py"
Cohesion: 0.15
Nodes (3): LayerNorm2d, NAFBlock, PresetFiLM

### Community 11 - "pixel16-decode"
Cohesion: 0.10
Nodes (20): compilerOptions, allowImportingTsExtensions, isolatedModules, jsx, lib, module, moduleDetection, moduleResolution (+12 more)

### Community 13 - "test_neural_gate.py"
Cohesion: 0.24
Nodes (12): check(), assert_fallback(), post_gate(), student_graph(), test_exact_floor_and_next_float_below(), test_icon_routes_v1_by_default_and_honors_override(), test_invariant_rejection_and_failed_retry(), test_missing_and_invalid_student() (+4 more)

### Community 14 - "prepare_smoke_sources.py"
Cohesion: 0.13
Nodes (17): CutoutUnavailable, Models, prepare(), render(), calibrate(), test_avatar_separation(), test_neighbor_and_detached_mask(), face() (+9 more)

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
Cohesion: 0.05
Nodes (44): generate_pairs(), _native_identity_ssim(), _native_input(), pixel_hash(), _render_v1(), _split_for(), validate_manifest_coverage(), validate_source_geometry() (+36 more)

### Community 26 - "sha256_file"
Cohesion: 0.20
Nodes (8): sha256_file(), attach(), PairTeacher, recipe(), train(), _training_dtype(), test_c1_sequence_and_caps(), train()

### Community 27 - "test_ml_pipeline.py"
Cohesion: 0.22
Nodes (13): _dir_manifest(), _group_for_split(), _make_source_pair(), MismatchTeacher, SameIdentity, SameTeacher, _source_entry(), test_c1_pair_archive_uses_audited_candidate() (+5 more)

### Community 28 - "forge.py"
Cohesion: 0.12
Nodes (20): run(), allocate_session(), device_config(), exemplar_batch(), generate(), main(), mannequin(), validate_generation_plan() (+12 more)

### Community 29 - "presets.ts"
Cohesion: 0.11
Nodes (27): handlePaletteChange(), handleSelectFile(), ASPECT_BOX, AVATAR_SUBTITLE, AxisStepper(), AxisStepperProps, GridTilePicker(), commitDimensions() (+19 more)

### Community 30 - "types.ts"
Cohesion: 0.16
Nodes (25): ConvertControlsProps, GridTilePickerProps, PixelStageProps, ZOOM_OPTIONS, StageOutputDetailsProps, StudioHeaderProps, CopyBundle, PresetSpec (+17 more)

### Community 31 - "PixelStage"
Cohesion: 0.17
Nodes (14): @base-ui/react, clsx, react-dom, tailwind-merge, dependencies, @base-ui/react@^1.0.0, clsx@^2.1.1, react@^19.0.0 (+6 more)

### Community 32 - "test_c1.py"
Cohesion: 0.12
Nodes (15): checkpoints(), scope(), job_inputs(), bank_census(), batch(), paste_tile(), silhouette(), test_batch_filters_and_contact() (+7 more)

### Community 33 - "losses.py"
Cohesion: 0.19
Nodes (11): distillation_loss(), lab_ssim_loss(), LPIPSFeatureDistance, oklab_l1(), palette_ste_loss(), patchgan_discriminator_loss(), patchgan_generator_loss(), rgb_to_oklab() (+3 more)

### Community 34 - "NAFNetSmall"
Cohesion: 0.15
Nodes (9): export_model(), _fp16_convolution_weights(), main(), _prepare_canvas(), NAFNetSmall, parameter_count(), test_nafnet_small_parameters_and_preset_shapes(), test_replicate_padding_prevents_pink_synthetic_portrait_border() (+1 more)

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
Cohesion: 0.13
Nodes (19): adaptive(), brand(), linear(), nearest(), oklab(), project(), srgb(), grade() (+11 more)

### Community 39 - "@reticlehq/react"
Cohesion: 0.40
Nodes (4): @reticlehq/react, @reticlehq/react@4.3.0, ImportMeta, ImportMetaEnv

### Community 44 - "gen_pairs.py"
Cohesion: 0.10
Nodes (17): main(), _load_rgba(), main(), _nonempty_str(), _resolve_asset(), validate_source_row(), verify_dinov2_bundle(), _verify_source() (+9 more)

### Community 45 - "render_stages"
Cohesion: 0.18
Nodes (5): decode_latents(), render_stages(), render(), prompt_slots(), test_hero_body_conditioning_and_deadline()

### Community 46 - "json"
Cohesion: 0.16
Nodes (15): artifact_names(), pack_bank(), prerequisites(), restore(), _save(), stage(), extract_data(), main() (+7 more)

### Community 47 - "PairTarDataset"
Cohesion: 0.12
Nodes (5): main(), _render_samples(), Pair, PairTarDataset, _project_and_ssim()

### Community 48 - "remove_key"
Cohesion: 0.16
Nodes (10): curate(), remove_key(), test_c1_cpu_replay(), test_c1_degenerate_fallback(), test_c1_disconnected_central_parts_retained(), test_c1_fixed_keys_and_center_cleanup(), test_c1_palette_cutout(), test_r1_integrity_replay() (+2 more)

### Community 49 - "remote_weights.py"
Cohesion: 0.11
Nodes (13): verified(), verify_file(), ensure_job_weights(), ensure_recipe_weights(), ensure_remote_artifact(), ensure_remote_directory(), isnet_pin(), _safe_rel_path() (+5 more)

### Community 50 - "run_c1_remote.py"
Cohesion: 0.24
Nodes (8): curl(), main(), inventory(), main(), heartbeat(), mirror_loras(), mirror_pairs(), worker()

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
Cohesion: 0.14
Nodes (11): grid_dimensions(), fit(), _contain(), _cutout(), _portrait(), _portrait_with_face(), prepare_with_roi(), _rescue_dark_hair() (+3 more)

### Community 55 - "TASK-08.json"
Cohesion: 0.12
Nodes (15): acceptanceCriteria, category, dependencies, description, execution, flows, id, milestone (+7 more)

### Community 56 - "DinoPatchDistance"
Cohesion: 0.12
Nodes (12): DinoPatchDistance, PatchDiscriminator, main(), test_all_five_loss_terms_backpropagate_finite_gradients(), test_cpu_one_step_and_fp16_onnx_runtime_parity(), test_frozen_patch_schedule(), test_pair_tar_dataset_indexes_once_and_reuses_handle(), test_sparse_ssim_and_nonfinite_rejection() (+4 more)

### Community 57 - "run_retrain_pilot.sh"
Cohesion: 0.52
Nodes (6): cleanup(), download_safe(), parse_balance(), parse_rate(), run_retrain_pilot.sh script, stop_watchdog()

### Community 58 - "App.tsx"
Cohesion: 0.20
Nodes (10): react, App(), handleConvert(), handlePresetChange(), AppProps, getBundledPalettes(), resolveInitialApiMode(), createDefaultParams() (+2 more)

### Community 59 - "lpips_factory.py"
Cohesion: 0.09
Nodes (13): _adapter(), _bilinear_rgb(), _faces(), load_student(), predict(), _mask(), render(), _session() (+5 more)

### Community 60 - "test_detect.py"
Cohesion: 0.15
Nodes (10): record(), subject(), test_face_precedes_segmentation(), unexpected(), test_no_dominant_subject(), test_nonportrait_bytes_independent_of_models(), test_subgrid_avatar_shares_inference(), faces() (+2 more)

### Community 61 - "test_edge_cases.py"
Cohesion: 0.24
Nodes (17): decode(), chunk(), image(), post(), test_inputs(), test_orientation(), encoded(), marked() (+9 more)

### Community 62 - "c1_job.py"
Cohesion: 0.32
Nodes (6): release(), figure_height(), min_component_fraction(), profile(), selected_stages(), test_c1_stage_selection()

### Community 63 - "identity.py"
Cohesion: 0.20
Nodes (6): load_models(), border_fallback(), centered_components(), isnet(), purge_chroma(), test_c1_component_threshold()

### Community 64 - "cn"
Cohesion: 0.31
Nodes (7): formatBytes(), PhotoDropzone(), PhotoDropzoneProps, CapabilityChip(), CapabilityChipProps, StudioHeader(), cn()

### Community 65 - "best"
Cohesion: 0.25
Nodes (5): IdentityRejected, best(), audit(), border_delta(), test_hero_selection_and_cleanup()

### Community 66 - "vitest"
Cohesion: 0.29
Nodes (6): @testing-library/react, @testing-library/user-event, vitest, @testing-library/react@^16.2.0, @testing-library/user-event@^14.6.0, vitest@^3.0.8

### Community 67 - "analyze"
Cohesion: 0.40
Nodes (3): analyze(), base(), segment()

## Knowledge Gaps
- **1 isolated node(s):** `pixel16-decode`
  These have ≤1 connection - possible missing edges. (Counts symbols only; 518 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **8 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `test_c1_sequence_and_caps()` connect `sha256_file` to `test_c1.py`, `forge.py`, `json`?**
  _High betweenness centrality (0.010) - this node is a cross-community bridge._
- **What connects `pixel16-decode` to the rest of the system?**
  _1 weakly-connected nodes found - possible missing edges._
- **Should `test_api.py` be split into smaller, more focused modules?**
  _Cohesion score 0.14035087719298245 - nodes in this community are weakly interconnected._
- **Why does `NAFNetSmall` connect `NAFNetSmall` to `train`, `model.py`, `PairTarDataset`, `DinoPatchDistance`, `test_ml_pipeline.py`?**
  _High betweenness centrality (0.010) - this node is a cross-community bridge._
- **Should `main.py` be split into smaller, more focused modules?**
  _Cohesion score 0.08502024291497975 - nodes in this community are weakly interconnected._
- **Why does `test_per_preset_dinov2_min_cosine_validation_and_enforcement()` connect `prepare_smoke_sources.py` to `gen_pairs.py`, `json`?**
  _High betweenness centrality (0.009) - this node is a cross-community bridge._
- **Should `test_c1_run5.py` be split into smaller, more focused modules?**
  _Cohesion score 0.14492753623188406 - nodes in this community are weakly interconnected._