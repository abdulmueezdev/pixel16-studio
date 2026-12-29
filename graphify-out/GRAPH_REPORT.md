# Graph Report - pixel16-studio  (2026-12-29)

## Corpus Check
- 123 files · ~103,522 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 17 file(s) not represented in the graph (top: (none) 15, .example 2)

## Summary
- 1268 nodes · 3320 edges · 73 communities (61 shown, 12 thin omitted)
- Extraction: 98% EXTRACTED · 2% INFERRED · 0% AMBIGUOUS · INFERRED: 54 edges (avg confidence: 0.86)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `4b2d507b`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- test_neural_gate.py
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
- validation.ts
- vitest
- color.py
- @reticlehq/react
- @testing-library/jest-dom
- tsconfig.json
- pixel16-decode
- cn
- render_stages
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
- remove_key
- exemplars.py
- App.tsx
- lpips_factory.py
- vitest
- test_edge_cases.py
- identity.py
- validate_smoke_bundle
- lpips_factory.py
- best
- foreground.py
- test_convert_concurrency_limit
- jsdom
- @types/react
- typescript
- test_wire_limits
- test_independent_theme_and_palette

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
- `test_c1_stage_selection()` --calls--> `selected_stages()`  [EXTRACTED]
  tests/test_c1_run5.py → ml/c1_scope.py
- `allocate()` --indirect_call--> `error()`  [INFERRED]
  tests/test_c1.py → api/main.py
- `test_unpinned_and_tampered_student_rejected()` --indirect_call--> `weights()`  [INFERRED]
  tests/test_neural_gate.py → ml/losses.py
- `test_tables()` --indirect_call--> `adaptive()`  [INFERRED]
  tests/test_engine.py → engine/color.py

## Import Cycles
- None detected.

## Communities (73 total, 12 thin omitted)

### Community 0 - "test_neural_gate.py"
Cohesion: 0.21
Nodes (5): encode(), circle_models(), test_avatar_64_max_colors_24(), segment(), test_legacy_bytes()

### Community 1 - "main.py"
Cohesion: 0.09
Nodes (15): convert(), error(), health(), palettes(), process(), Studio, _animation_chunks(), bounded() (+7 more)

### Community 2 - "@playwright/test"
Cohesion: 0.29
Nodes (3): @playwright/test, @playwright/test@^1.50.0, TEST_PNG_PATH

### Community 3 - "ConvertControls.tsx"
Cohesion: 0.15
Nodes (17): ConvertControls(), framingLabel(), getLockedSwatches(), paletteTestId(), SwitchRow(), SwitchRowProps, themeTestId(), COPY (+9 more)

### Community 4 - "screen"
Cohesion: 0.16
Nodes (15): forge_candidate(), _asset(), build_exemplar_bank(), validate_bank_manifest(), validate_sprite_record(), screen(), verify_pins(), two_pass() (+7 more)

### Community 5 - "TASK-03.json"
Cohesion: 0.21
Nodes (19): ApiClientError, apiUrl(), convertImage(), DEFAULT_API_BASE_URL, differsFromSample(), displayApiTarget(), fetchHealth(), fetchJson() (+11 more)

### Community 6 - "test_c1_run5.py"
Cohesion: 0.18
Nodes (15): downloads(), centered_components(), training_canvas(), frame(), synthetic_mask(), test_c1_aborted_download_inventory(), test_c1_chroma_speckles(), test_c1_clean_matte_bytes() (+7 more)

### Community 7 - "devDependencies"
Cohesion: 0.13
Nodes (17): eslint, @eslint/js, eslint-plugin-react-hooks, eslint-plugin-react-refresh, tailwindcss, @types/node, @types/react-dom, typescript-eslint (+9 more)

### Community 8 - "train"
Cohesion: 0.16
Nodes (11): _as_rgb(), _augment(), _autocast(), evaluate(), main(), _palette_accuracy(), _palette_promotion_gate(), _palette_tensor() (+3 more)

### Community 9 - "test_engine.py"
Cohesion: 0.18
Nodes (23): convert(), hex_file(), verify(), ssim(), test_conversion(), calibrate(), measure(), test_avatar_separation() (+15 more)

### Community 10 - "model.py"
Cohesion: 0.12
Nodes (4): LayerNorm2d, NAFBlock, PresetFiLM, test_replicate_padding_prevents_pink_synthetic_portrait_border()

### Community 11 - "pixel16-decode"
Cohesion: 0.10
Nodes (20): compilerOptions, allowImportingTsExtensions, isolatedModules, jsx, lib, module, moduleDetection, moduleResolution (+12 more)

### Community 13 - "test_neural_gate.py"
Cohesion: 0.20
Nodes (14): load_student(), check(), test_routes(), assert_fallback(), post_gate(), student_graph(), test_exact_floor_and_next_float_below(), test_icon_routes_v1_by_default_and_honors_override() (+6 more)

### Community 14 - "prepare_smoke_sources.py"
Cohesion: 0.12
Nodes (15): record(), subject(), Models, _portrait_with_face(), test_neighbor_and_detached_mask(), test_face_precedes_segmentation(), unexpected(), test_no_dominant_subject() (+7 more)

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
Nodes (44): _portrait(), generate_pairs(), _load_rgba(), main(), _native_identity_ssim(), _native_input(), _nonempty_str(), pixel_hash() (+36 more)

### Community 26 - "forge.py"
Cohesion: 0.12
Nodes (17): allocate_session(), device_config(), exemplar_batch(), full_body(), generate(), main(), mannequin(), validate_generation_plan() (+9 more)

### Community 27 - "test_ml_pipeline.py"
Cohesion: 0.17
Nodes (15): _dir_manifest(), _group_for_split(), _make_source_pair(), MismatchTeacher, SameIdentity, SameTeacher, _source_entry(), test_c1_pair_archive_uses_audited_candidate() (+7 more)

### Community 28 - "c1_job.py"
Cohesion: 0.13
Nodes (22): artifact_names(), pack_bank(), main(), release(), run(), _save(), stage(), checkpoints() (+14 more)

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
Cohesion: 0.13
Nodes (11): silhouette(), training_rows(), recipe(), test_batch_filters_and_contact(), embedding(), generate(), test_c1_fail_fast(), test_c1_sequence_and_caps() (+3 more)

### Community 33 - "losses.py"
Cohesion: 0.19
Nodes (11): distillation_loss(), lab_ssim_loss(), LPIPSFeatureDistance, oklab_l1(), palette_ste_loss(), patchgan_discriminator_loss(), patchgan_generator_loss(), rgb_to_oklab() (+3 more)

### Community 34 - "NAFNetSmall"
Cohesion: 0.11
Nodes (12): main(), export_model(), _fp16_convolution_weights(), main(), _prepare_canvas(), PatchDiscriminator, NAFNetSmall, parameter_count() (+4 more)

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
Cohesion: 0.12
Nodes (20): adaptive(), brand(), linear(), nearest(), oklab(), project(), srgb(), _cel_smooth() (+12 more)

### Community 39 - "@reticlehq/react"
Cohesion: 0.40
Nodes (4): @reticlehq/react, @reticlehq/react@4.3.0, ImportMeta, ImportMetaEnv

### Community 44 - "cn"
Cohesion: 0.31
Nodes (7): formatBytes(), PhotoDropzone(), PhotoDropzoneProps, CapabilityChip(), CapabilityChipProps, StudioHeader(), cn()

### Community 45 - "render_stages"
Cohesion: 0.18
Nodes (5): decode_latents(), render_stages(), render(), prompt_slots(), test_hero_body_conditioning_and_deadline()

### Community 46 - "load_lpips"
Cohesion: 0.38
Nodes (3): load_lpips(), verify_lpips_bundle(), test_lpips_manifest_validation_and_factory_allowlist()

### Community 47 - "PairTarDataset"
Cohesion: 0.15
Nodes (3): _render_samples(), Pair, PairTarDataset

### Community 48 - "DinoPatchDistance"
Cohesion: 0.24
Nodes (5): DinoPatchDistance, test_all_five_loss_terms_backpropagate_finite_gradients(), test_frozen_patch_schedule(), __init__(), TinyEncoder

### Community 49 - "remote_weights.py"
Cohesion: 0.21
Nodes (9): ensure_job_weights(), ensure_recipe_weights(), ensure_remote_artifact(), ensure_remote_directory(), isnet_pin(), _safe_rel_path(), _stream_verified(), validate_remote_manifest() (+1 more)

### Community 50 - "run_c1_remote.py"
Cohesion: 0.16
Nodes (12): prerequisites(), restore(), extract_data(), main(), curl(), main(), inventory(), main() (+4 more)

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
Cohesion: 0.11
Nodes (21): grid_dimensions(), _contain(), _cutout(), CutoutUnavailable, prepare(), prepare_with_roi(), render(), _rescue_dark_hair() (+13 more)

### Community 55 - "TASK-08.json"
Cohesion: 0.12
Nodes (15): acceptanceCriteria, category, dependencies, description, execution, flows, id, milestone (+7 more)

### Community 56 - "remove_key"
Cohesion: 0.20
Nodes (8): curate(), isnet(), remove_key(), test_c1_cpu_replay(), test_c1_degenerate_fallback(), test_c1_disconnected_central_parts_retained(), test_c1_fixed_keys_and_center_cleanup(), test_adaptive_matte()

### Community 57 - "exemplars.py"
Cohesion: 0.17
Nodes (5): SDXLLightningAdapterTeacher, sha256_file(), verify_artifact_manifest(), verify_directory_manifest(), attach()

### Community 58 - "App.tsx"
Cohesion: 0.20
Nodes (10): react, App(), handleConvert(), handlePresetChange(), AppProps, getBundledPalettes(), resolveInitialApiMode(), createDefaultParams() (+2 more)

### Community 59 - "lpips_factory.py"
Cohesion: 0.19
Nodes (6): _adapter(), _bilinear_rgb(), _faces(), load_models(), _mask(), _session()

### Community 60 - "vitest"
Cohesion: 0.29
Nodes (6): @testing-library/react, @testing-library/user-event, vitest, @testing-library/react@^16.2.0, @testing-library/user-event@^14.6.0, vitest@^3.0.8

### Community 61 - "test_edge_cases.py"
Cohesion: 0.23
Nodes (18): decode(), chunk(), image(), post(), test_inputs(), test_invalid_requests(), test_orientation(), encoded() (+10 more)

### Community 62 - "identity.py"
Cohesion: 0.16
Nodes (6): analyze(), base(), segment(), border_fallback(), colors(), purge_chroma()

### Community 63 - "validate_smoke_bundle"
Cohesion: 0.22
Nodes (3): verified(), verify_file(), fetch()

### Community 64 - "lpips_factory.py"
Cohesion: 0.33
Nodes (5): _gabor_3x3(), _mixing_weights(), MultiScalePerceptualNet, _normalize_kernel(), _stage1_weights()

### Community 65 - "best"
Cohesion: 0.25
Nodes (5): IdentityRejected, best(), audit(), border_delta(), test_hero_selection_and_cleanup()

## Knowledge Gaps
- **1 isolated node(s):** `pixel16-decode`
  These have ≤1 connection - possible missing edges. (Counts symbols only; 512 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **12 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `brand()` connect `color.py` to `test_c1.py`, `main.py`, `NAFNetSmall`, `screen`, `train`, `test_engine.py`, `DinoPatchDistance`, `run_c1_remote.py`, `test_ml_pipeline.py`?**
  _High betweenness centrality (0.015) - this node is a cross-community bridge._
- **What connects `pixel16-decode` to the rest of the system?**
  _1 weakly-connected nodes found - possible missing edges._
- **Should `main.py` be split into smaller, more focused modules?**
  _Cohesion score 0.0915915915915916 - nodes in this community are weakly interconnected._
- **Why does `PairTarDataset` connect `PairTarDataset` to `NAFNetSmall`, `train`, `load_lpips`, `run_c1_remote.py`, `test_ml_pipeline.py`?**
  _High betweenness centrality (0.012) - this node is a cross-community bridge._
- **Should `devDependencies` be split into smaller, more focused modules?**
  _Cohesion score 0.13071895424836602 - nodes in this community are weakly interconnected._
- **Why does `test_orientation_before_detector()` connect `test_edge_cases.py` to `numpy`, `prepare_smoke_sources.py`?**
  _High betweenness centrality (0.009) - this node is a cross-community bridge._
- **Should `model.py` be split into smaller, more focused modules?**
  _Cohesion score 0.11956521739130435 - nodes in this community are weakly interconnected._