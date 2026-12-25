# Graph Report - pixel16-studio  (2026-12-25)

## Corpus Check
- cluster-only mode — file stats not available

## Summary
- 759 nodes · 1638 edges · 44 communities (37 shown, 7 thin omitted)
- Extraction: 99% EXTRACTED · 1% INFERRED · 0% AMBIGUOUS · INFERRED: 19 edges (avg confidence: 0.87)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `eae2a606`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- TASK-04.json
- Baseline and scaffold
- gen_pairs.py
- TASK-01.json
- App.tsx
- TASK-03.json
- TASK-06.json
- main.rs
- train_student.py
- TASK-00.json
- api.ts
- pixel16-decode
- compilerOptions
- compilerOptions
- TASK-05.json
- TASK-07.json
- vite.config.ts
- devDependencies
- dependencies
- eslint.config.js
- package.json
- scripts
- vitest
- @tailwindcss/vite
- devDependencies
- package.json
- tsconfig.json
- scripts
- eslint.config.js
- App
- scripts
- PixelStage
- stage_colab.py
- @testing-library/jest-dom
- tsconfig.json
- pixel16-decode
- PixelStage
- vitest
- stage_colab.py
- @reticlehq/react
- predefinedAvatarsStaticPlugin
- @testing-library/jest-dom
- tsconfig.json
- pixel16-decode

## God Nodes (most connected - your core abstractions)
1. `App()` - 27 edges
2. `convert()` - 21 edges
3. `compilerOptions` - 19 edges
4. `train()` - 18 edges
5. `fixture()` - 17 edges
6. `NAFNetSmall` - 16 edges
7. `generate_pairs()` - 16 edges
8. `cn()` - 16 edges
9. `compilerOptions` - 16 edges
10. `ApiClientError` - 14 edges

## Surprising Connections (you probably didn't know these)
- `process()` --indirect_call--> `adaptive()`  [INFERRED]
  api/main.py → engine/color.py
- `test_all_five_loss_terms_backpropagate_finite_gradients()` --calls--> `LPIPSFeatureDistance`  [EXTRACTED]
  tests/test_ml_pipeline.py → ml/losses.py
- `test_cpu_one_step_and_fp16_onnx_runtime_parity()` --calls--> `LPIPSFeatureDistance`  [EXTRACTED]
  tests/test_ml_pipeline.py → ml/losses.py
- `test_training_loop_reports_all_preset_floors_and_saves_resumable_state()` --calls--> `LPIPSFeatureDistance`  [EXTRACTED]
  tests/test_ml_pipeline.py → ml/losses.py
- `test_recovery()` --uses--> `CutoutUnavailable`  [INFERRED]
  tests/test_framing.py → engine/framing.py

## Import Cycles
- None detected.

## Communities (44 total, 7 thin omitted)

### Community 0 - "TASK-04.json"
Cohesion: 0.07
Nodes (25): verified(), main(), DINOv2IdentityFloor, generate_pairs(), _load_rgba(), main(), _native_identity_ssim(), _native_input() (+17 more)

### Community 1 - "Baseline and scaffold"
Cohesion: 0.09
Nodes (15): convert(), error(), gallery(), health(), palettes(), process(), Studio, bounded() (+7 more)

### Community 2 - "gen_pairs.py"
Cohesion: 0.13
Nodes (20): _contain(), _cutout(), CutoutUnavailable, Models, _portrait(), prepare(), render(), _transparent() (+12 more)

### Community 3 - "TASK-01.json"
Cohesion: 0.17
Nodes (27): AppProps, AvatarGallery(), AvatarGalleryProps, formatBytes(), PhotoDropzone(), PhotoDropzoneProps, PixelStageProps, ZOOM_OPTIONS (+19 more)

### Community 4 - "App.tsx"
Cohesion: 0.11
Nodes (29): @base-ui/react, handlePaletteChange(), handlePresetChange(), handleSelectFile(), ConvertControls(), ConvertControlsProps, getLockedSwatches(), SwitchRow() (+21 more)

### Community 5 - "TASK-03.json"
Cohesion: 0.17
Nodes (23): handleConvert(), ApiClientError, apiUrl(), convertImage(), DEFAULT_API_BASE_URL, differsFromSample(), displayApiTarget(), fetchHealth() (+15 more)

### Community 6 - "TASK-06.json"
Cohesion: 0.14
Nodes (10): export_model(), _fp16_convolution_weights(), main(), NAFNetSmall, parameter_count(), SameIdentity, SameTeacher, test_cpu_one_step_and_fp16_onnx_runtime_parity() (+2 more)

### Community 7 - "main.rs"
Cohesion: 0.12
Nodes (23): eslint, jsdom, tailwindcss, @testing-library/react, @testing-library/user-event, @types/node, @types/react, @types/react-dom (+15 more)

### Community 8 - "train_student.py"
Cohesion: 0.17
Nodes (8): _as_rgb(), _augment(), _autocast(), evaluate(), _palette_accuracy(), _palette_tensor(), _ssim_batch(), train()

### Community 9 - "TASK-00.json"
Cohesion: 0.16
Nodes (8): encode(), hex_file(), chunk(), image(), test_inputs(), test_invalid_requests(), test_orientation(), test_routes()

### Community 10 - "api.ts"
Cohesion: 0.20
Nodes (10): distillation_loss(), LPIPSFeatureDistance, oklab_l1(), palette_ste_loss(), patchgan_discriminator_loss(), patchgan_generator_loss(), rgb_to_oklab(), sobel_l1() (+2 more)

### Community 11 - "pixel16-decode"
Cohesion: 0.10
Nodes (20): compilerOptions, allowImportingTsExtensions, isolatedModules, jsx, lib, module, moduleDetection, moduleResolution (+12 more)

### Community 13 - "compilerOptions"
Cohesion: 0.23
Nodes (12): load_student(), check(), post(), test_conversion(), assert_fallback(), student_graph(), test_exact_floor_and_next_float_below(), test_invariant_rejection_and_failed_retry() (+4 more)

### Community 14 - "TASK-05.json"
Cohesion: 0.32
Nodes (14): brand(), convert(), verify(), decode(), fixture(), options(), test_adaptive(), test_budget() (+6 more)

### Community 15 - "TASK-07.json"
Cohesion: 0.15
Nodes (3): LayerNorm2d, NAFBlock, PresetFiLM

### Community 16 - "vite.config.ts"
Cohesion: 0.11
Nodes (17): compilerOptions, allowImportingTsExtensions, isolatedModules, lib, module, moduleDetection, moduleResolution, noEmit (+9 more)

### Community 17 - "devDependencies"
Cohesion: 0.12
Nodes (15): acceptanceCriteria, category, dependencies, description, estimatedComplexity, execution, flows, id (+7 more)

### Community 18 - "dependencies"
Cohesion: 0.12
Nodes (15): acceptanceCriteria, category, dependencies, description, estimatedComplexity, execution, flows, id (+7 more)

### Community 19 - "eslint.config.js"
Cohesion: 0.12
Nodes (15): acceptanceCriteria, category, dependencies, description, estimatedComplexity, execution, flows, id (+7 more)

### Community 20 - "package.json"
Cohesion: 0.12
Nodes (15): acceptanceCriteria, category, dependencies, description, estimatedComplexity, execution, flows, id (+7 more)

### Community 21 - "scripts"
Cohesion: 0.12
Nodes (15): acceptanceCriteria, category, dependencies, description, estimatedComplexity, execution, flows, id (+7 more)

### Community 22 - "vitest"
Cohesion: 0.12
Nodes (15): acceptanceCriteria, category, dependencies, description, estimatedComplexity, execution, flows, id (+7 more)

### Community 23 - "@tailwindcss/vite"
Cohesion: 0.12
Nodes (15): acceptanceCriteria, category, dependencies, description, estimatedComplexity, execution, flows, id (+7 more)

### Community 24 - "devDependencies"
Cohesion: 0.12
Nodes (15): acceptanceCriteria, category, dependencies, description, estimatedComplexity, execution, flows, id (+7 more)

### Community 25 - "package.json"
Cohesion: 0.17
Nodes (7): _resize(), _adapter(), _faces(), load_models(), predict(), _mask(), _session()

### Community 26 - "tsconfig.json"
Cohesion: 0.13
Nodes (8): @playwright/test, @reticlehq/vite-plugin, @playwright/test@^1.50.0, @reticlehq/vite-plugin@4.3.0, CATALOG_PATH, TEST_PNG_PATH, AVATAR_DIR, __dirname

### Community 27 - "scripts"
Cohesion: 0.26
Nodes (7): adaptive(), nearest(), oklab(), project(), srgb(), test_bayer(), test_color()

### Community 28 - "eslint.config.js"
Cohesion: 0.20
Nodes (6): PatchDiscriminator, main(), test_all_five_loss_terms_backpropagate_finite_gradients(), test_training_loop_reports_all_preset_floors_and_saves_resumable_state(), __init__(), TinyLPIPSFeatures

### Community 29 - "App"
Cohesion: 0.20
Nodes (6): react, App(), emitRegistration(), handleConfirmCustom(), handleConfirmPredefined(), resolveInitialApiMode()

### Community 30 - "scripts"
Cohesion: 0.23
Nodes (10): ApiErrorPayload, ConversionManifest, ConversionResponse, ConversionTelemetry, EngineMode, GalleryResponse, LockedPaletteId, PalettesResponse (+2 more)

### Community 31 - "PixelStage"
Cohesion: 0.22
Nodes (9): clsx, react-dom, tailwind-merge, dependencies, @base-ui/react@^1.0.0, clsx@^2.1.1, react@^19.0.0, react-dom@^19.0.0 (+1 more)

### Community 32 - "stage_colab.py"
Cohesion: 0.22
Nodes (8): @eslint/js, eslint-plugin-react-hooks, eslint-plugin-react-refresh, typescript-eslint, @eslint/js@^9.22.0, eslint-plugin-react-hooks@^5.1.0, eslint-plugin-react-refresh@^0.4.19, typescript-eslint@^8.26.0

### Community 34 - "tsconfig.json"
Cohesion: 0.36
Nodes (4): linear(), area(), collapse(), test_coverage()

### Community 35 - "pixel16-decode"
Cohesion: 0.25
Nodes (8): scripts, build, dev, lint, preview, test, test:e2e, typecheck

### Community 36 - "PixelStage"
Cohesion: 0.39
Nodes (8): formatEngineLabel(), PixelStage(), handleDownload1x(), handleDownloadHex(), handleDownloadManifest(), handleDownloadNx(), base64ToBlob(), triggerDownload()

### Community 37 - "vitest"
Cohesion: 0.29
Nodes (6): @tailwindcss/vite, @vitejs/plugin-react, vitest, @tailwindcss/vite@^4.1.0, @vitejs/plugin-react@^4.3.4, vitest@^3.0.8

### Community 39 - "@reticlehq/react"
Cohesion: 0.40
Nodes (4): @reticlehq/react, @reticlehq/react@4.3.0, ImportMeta, ImportMetaEnv

## Knowledge Gaps
- **1 isolated node(s):** `pixel16-decode`
  These have ≤1 connection - possible missing edges. (Counts symbols only; 324 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **7 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `@base-ui/react` connect `App.tsx` to `TASK-01.json`, `PixelStage`, `main.rs`?**
  _High betweenness centrality (0.014) - this node is a cross-community bridge._
- **What connects `pixel16-decode` to the rest of the system?**
  _1 weakly-connected nodes found - possible missing edges._
- **Should `TASK-04.json` be split into smaller, more focused modules?**
  _Cohesion score 0.06692242114236999 - nodes in this community are weakly interconnected._
- **Why does `NAFNetSmall` connect `TASK-06.json` to `TASK-04.json`, `train_student.py`, `eslint.config.js`, `TASK-07.json`?**
  _High betweenness centrality (0.009) - this node is a cross-community bridge._
- **Should `Baseline and scaffold` be split into smaller, more focused modules?**
  _Cohesion score 0.0931174089068826 - nodes in this community are weakly interconnected._
- **Why does `react` connect `App` to `TASK-01.json`, `PixelStage`, `main.rs`?**
  _High betweenness centrality (0.009) - this node is a cross-community bridge._
- **Should `gen_pairs.py` be split into smaller, more focused modules?**
  _Cohesion score 0.12857142857142856 - nodes in this community are weakly interconnected._