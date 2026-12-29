# Graph Report - pixel16-studio  (2026-12-29)

## Corpus Check
- 124 files · ~101,647 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 17 file(s) not represented in the graph (top: (none) 15, .example 2)

## Summary
- 1238 nodes · 3239 edges · 66 communities (60 shown, 6 thin omitted)
- Extraction: 98% EXTRACTED · 2% INFERRED · 0% AMBIGUOUS · INFERRED: 56 edges (avg confidence: 0.86)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `7d0f02b8`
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
- json
- hero.py
- c2_job.py
- PairTarDataset
- DinoPatchDistance
- remote_weights.py
- run_c1_remote.py
- TASK-C1.json
- TASK-C2.json
- TASK-C3.json
- numpy
- TASK-08.json
- batch
- gen_pairs.py
- App.tsx
- lpips_factory.py
- export.py
- test_edge_cases.py
- spatial.py
- validate_smoke_bundle
- run_colab_c2.sh
- colab_job.py

## God Nodes (most connected - your core abstractions)
1. `preflight()` - 28 edges
2. `check()` - 27 edges
3. `convert()` - 27 edges
4. `screen()` - 26 edges
5. `fixture()` - 26 edges
6. `NAFNetSmall` - 24 edges
7. `train()` - 24 edges
8. `generate_pairs()` - 24 edges
9. `PairTarDataset` - 23 edges
10. `canny_edges()` - 23 edges

## Surprising Connections (you probably didn't know these)
- `generate_audited()` --indirect_call--> `stage()`  [INFERRED]
  tests/test_ml_pipeline.py → ml/c1_job.py
- `prepare()` --indirect_call--> `image()`  [INFERRED]
  ml/c2_job.py → tests/test_api.py
- `test_replicate_padding_prevents_pink_synthetic_portrait_border()` --uses--> `LayerNorm2d`  [INFERRED]
  tests/test_ml_pipeline.py → ml/model.py
- `test_recovery()` --uses--> `CutoutUnavailable`  [INFERRED]
  tests/test_framing.py → engine/framing.py
- `test_cc0_full_body_pose()` --calls--> `canny_edges()`  [INFERRED]
  tests/test_theme_forge.py → ml/prepare_smoke_sources.py

## Import Cycles
- None detected.

## Communities (66 total, 6 thin omitted)

### Community 0 - "test_neural_gate.py"
Cohesion: 0.13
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

### Community 4 - "json"
Cohesion: 0.25
Nodes (8): _asset(), build_exemplar_bank(), validate_bank_manifest(), validate_sprite_record(), _record(), test_exemplar_bank_and_sprite_export_are_provenance_gated(), test_exemplar_bank_rejects_game_asset_provenance(), test_lora_dry_run()

### Community 5 - "TASK-03.json"
Cohesion: 0.17
Nodes (22): ApiClientError, apiUrl(), convertImage(), DEFAULT_API_BASE_URL, differsFromSample(), displayApiTarget(), fetchHealth(), fetchJson() (+14 more)

### Community 6 - "teachers.py"
Cohesion: 0.09
Nodes (15): allocate_session(), device_config(), exemplar_batch(), forge_candidate(), generate(), main(), mannequin(), validate_generation_plan() (+7 more)

### Community 7 - "main.rs"
Cohesion: 0.11
Nodes (19): eslint, jsdom, tailwindcss, @testing-library/user-event, @types/node, @types/react, @types/react-dom, typescript (+11 more)

### Community 8 - "train"
Cohesion: 0.15
Nodes (10): border_delta(), _as_rgb(), _augment(), _autocast(), evaluate(), _palette_accuracy(), _palette_tensor(), _project_and_ssim() (+2 more)

### Community 9 - "test_engine.py"
Cohesion: 0.21
Nodes (21): convert(), hex_file(), verify(), ssim(), calibrate(), measure(), test_avatar_separation(), decode() (+13 more)

### Community 10 - "NAFNetSmall"
Cohesion: 0.13
Nodes (3): LayerNorm2d, NAFBlock, PresetFiLM

### Community 11 - "pixel16-decode"
Cohesion: 0.10
Nodes (20): compilerOptions, allowImportingTsExtensions, isolatedModules, jsx, lib, module, moduleDetection, moduleResolution (+12 more)

### Community 13 - "test_neural_gate.py"
Cohesion: 0.20
Nodes (14): load_student(), check(), assert_fallback(), no_local_files(), post_gate(), student_graph(), test_exact_floor_and_next_float_below(), test_icon_routes_v1_by_default_and_honors_override() (+6 more)

### Community 14 - "prepare_smoke_sources.py"
Cohesion: 0.22
Nodes (16): _portrait(), pixel_hash(), _render_v1(), _assign_and_interleave(), _assign_and_interleave_medium(), _build_hf_manifests(), _crop_fit(), _download_oi_image() (+8 more)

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
Cohesion: 0.12
Nodes (15): _split_for(), build_multiscale_perceptual_features(), write_cleanroom_lpips_bundle(), canny_edges(), _canny_single(), _nms_faces(), _group_for_split(), test_canny_edges_deterministic_opaque_and_transparent() (+7 more)

### Community 26 - "c1_job.py"
Cohesion: 0.14
Nodes (16): release(), run(), _save(), stage(), checkpoints(), scope(), job_inputs(), sha256_file() (+8 more)

### Community 27 - "test_ml_pipeline.py"
Cohesion: 0.16
Nodes (13): _dir_manifest(), _group_for_split(), _make_source_pair(), MismatchTeacher, SameIdentity, SameTeacher, _source_entry(), test_c1_pair_archive_uses_audited_candidate() (+5 more)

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
Cohesion: 0.18
Nodes (11): distillation_loss(), lab_ssim_loss(), LPIPSFeatureDistance, oklab_l1(), palette_ste_loss(), patchgan_discriminator_loss(), patchgan_generator_loss(), rgb_to_oklab() (+3 more)

### Community 34 - "test_framing.py"
Cohesion: 0.15
Nodes (19): subject(), Models, render(), test_face_precedes_segmentation(), unexpected(), test_no_dominant_subject(), test_nonportrait_bytes_independent_of_models(), test_subgrid_avatar_shares_inference() (+11 more)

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
Nodes (14): adaptive(), brand(), nearest(), oklab(), project(), srgb(), grade(), smooth() (+6 more)

### Community 39 - "@reticlehq/react"
Cohesion: 0.40
Nodes (4): @reticlehq/react, @reticlehq/react@4.3.0, ImportMeta, ImportMetaEnv

### Community 44 - "json"
Cohesion: 0.21
Nodes (10): main(), main(), _path(), preflight(), _verify_dir_or_remote(), read_teacher(), SDXLLightningAdapterTeacher, verify_artifact_manifest() (+2 more)

### Community 45 - "hero.py"
Cohesion: 0.09
Nodes (18): IdentityRejected, decode_latents(), best(), render_stages(), render(), two_pass(), analyze(), base() (+10 more)

### Community 46 - "c2_job.py"
Cohesion: 0.22
Nodes (9): gate(), main(), prepare(), validate_row(), _palette_promotion_gate(), archive(), test_c2_joint_gate(), test_c2_leakage() (+1 more)

### Community 47 - "PairTarDataset"
Cohesion: 0.15
Nodes (3): _render_samples(), Pair, PairTarDataset

### Community 48 - "DinoPatchDistance"
Cohesion: 0.15
Nodes (11): DinoPatchDistance, load_lpips(), verify_lpips_bundle(), test_all_five_loss_terms_backpropagate_finite_gradients(), test_frozen_patch_schedule(), test_lpips_manifest_validation_and_factory_allowlist(), test_pair_tar_dataset_indexes_once_and_reuses_handle(), test_training_loop_reports_real_v1_baseline_and_parity() (+3 more)

### Community 49 - "remote_weights.py"
Cohesion: 0.19
Nodes (10): ensure_job_weights(), ensure_recipe_weights(), ensure_remote_artifact(), ensure_remote_directory(), _safe_rel_path(), _stream_verified(), validate_remote_manifest(), verify_pins() (+2 more)

### Community 50 - "run_c1_remote.py"
Cohesion: 0.10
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

### Community 54 - "numpy"
Cohesion: 0.09
Nodes (18): record(), fit(), _contain(), _cutout(), CutoutUnavailable, _portrait_with_face(), prepare_with_roi(), _rescue_dark_hair() (+10 more)

### Community 55 - "TASK-08.json"
Cohesion: 0.12
Nodes (15): acceptanceCriteria, category, dependencies, description, execution, flows, id, milestone (+7 more)

### Community 56 - "batch"
Cohesion: 0.15
Nodes (10): batch(), silhouette(), template(), test_adaptive_matte(), test_batch_filters_and_contact(), embedding(), generate(), test_c1_fail_fast() (+2 more)

### Community 57 - "gen_pairs.py"
Cohesion: 0.16
Nodes (10): generate_pairs(), _load_rgba(), main(), _native_identity_ssim(), _native_input(), _nonempty_str(), _resolve_asset(), validate_source_row() (+2 more)

### Community 58 - "App.tsx"
Cohesion: 0.22
Nodes (9): react, App(), handleConvert(), handlePresetChange(), getBundledPalettes(), resolveInitialApiMode(), createDefaultParams(), isValidGridSize() (+1 more)

### Community 59 - "lpips_factory.py"
Cohesion: 0.33
Nodes (5): _gabor_3x3(), _mixing_weights(), MultiScalePerceptualNet, _normalize_kernel(), _stage1_weights()

### Community 60 - "export.py"
Cohesion: 0.24
Nodes (5): grid_dimensions(), prepare(), test_grid_bounds(), test_legacy_bytes(), test_scene_default_contains_both_edges()

### Community 61 - "test_edge_cases.py"
Cohesion: 0.32
Nodes (11): decode(), encoded(), marked(), test_color_inputs(), test_grid(), test_invalid_inputs(), test_nearest(), test_orientation_before_detector() (+3 more)

### Community 62 - "spatial.py"
Cohesion: 0.22
Nodes (7): linear(), predict(), area(), _cel_smooth(), _clean_avatar_mask(), collapse(), test_coverage()

### Community 63 - "validate_smoke_bundle"
Cohesion: 0.33
Nodes (3): validate_manifest_coverage(), validate_source_geometry(), validate_smoke_bundle()

### Community 65 - "colab_job.py"
Cohesion: 0.24
Nodes (4): main(), DINOv2IdentityFloor, PatchDiscriminator, main()

## Knowledge Gaps
- **1 isolated node(s):** `pixel16-decode`
  These have ≤1 connection - possible missing edges. (Counts symbols only; 510 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **6 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `NAFNetSmall` connect `NAFNetSmall` to `colab_job.py`, `train`, `NAFNetSmall`, `c2_job.py`, `DinoPatchDistance`?**
  _High betweenness centrality (0.009) - this node is a cross-community bridge._
- **What connects `pixel16-decode` to the rest of the system?**
  _1 weakly-connected nodes found - possible missing edges._
- **Should `test_neural_gate.py` be split into smaller, more focused modules?**
  _Cohesion score 0.1282051282051282 - nodes in this community are weakly interconnected._
- **Why does `validate_sprite_record()` connect `json` to `c1_job.py`, `json`, `teachers.py`?**
  _High betweenness centrality (0.008) - this node is a cross-community bridge._
- **Should `main.py` be split into smaller, more focused modules?**
  _Cohesion score 0.08502024291497975 - nodes in this community are weakly interconnected._
- **Why does `PatchDiscriminator` connect `colab_job.py` to `losses.py`, `train`, `c2_job.py`, `DinoPatchDistance`, `NAFNetSmall`?**
  _High betweenness centrality (0.008) - this node is a cross-community bridge._
- **Should `ConvertControls.tsx` be split into smaller, more focused modules?**
  _Cohesion score 0.13911290322580644 - nodes in this community are weakly interconnected._