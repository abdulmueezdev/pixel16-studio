# Graph Report - pixel16-studio  (2026-12-25)

## Corpus Check
- cluster-only mode — file stats not available

## Summary
- 766 nodes · 1673 edges · 42 communities (36 shown, 6 thin omitted)
- Extraction: 99% EXTRACTED · 1% INFERRED · 0% AMBIGUOUS · INFERRED: 20 edges (avg confidence: 0.87)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `fed6591a`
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
- studio.spec.ts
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
- framing.py
- vite.config.ts
- scripts
- eslint.config.js
- App
- Telemetry.test.tsx
- PixelStage
- stage_colab.py
- @testing-library/jest-dom
- pixel16-decode
- PixelStage
- vitest
- stage_colab.py
- @reticlehq/react
- @testing-library/jest-dom
- tsconfig.json
- pixel16-decode

## God Nodes (most connected - your core abstractions)
1. `App()` - 27 edges
2. `convert()` - 21 edges
3. `compilerOptions` - 19 edges
4. `train()` - 18 edges
5. `fixture()` - 17 edges
6. `cn()` - 17 edges
7. `NAFNetSmall` - 16 edges
8. `generate_pairs()` - 16 edges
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

## Communities (42 total, 6 thin omitted)

### Community 0 - "TASK-04.json"
Cohesion: 0.07
Nodes (25): verified(), main(), DINOv2IdentityFloor, generate_pairs(), _load_rgba(), main(), _native_identity_ssim(), _native_input() (+17 more)

### Community 1 - "Baseline and scaffold"
Cohesion: 0.09
Nodes (15): convert(), error(), gallery(), health(), palettes(), process(), Studio, bounded() (+7 more)

### Community 2 - "gen_pairs.py"
Cohesion: 0.16
Nodes (14): CutoutUnavailable, Models, render(), ssim(), face(), test_framed_calibration(), measure(), test_lite_and_contain() (+6 more)

### Community 3 - "TASK-01.json"
Cohesion: 0.16
Nodes (27): @base-ui/react, AppProps, AvatarGallery(), AvatarGalleryProps, formatBytes(), PhotoDropzone(), PhotoDropzoneProps, PixelStageProps (+19 more)

### Community 4 - "App.tsx"
Cohesion: 0.15
Nodes (23): ConvertControls(), ConvertControlsProps, getLockedSwatches(), SwitchRow(), SwitchRowProps, ACCEPTED_IMAGE_TYPES, ALL_PALETTE_IDS, MAX_IMAGE_PIXELS (+15 more)

### Community 5 - "TASK-03.json"
Cohesion: 0.14
Nodes (29): handleConvert(), ApiClientError, apiUrl(), convertImage(), DEFAULT_API_BASE_URL, differsFromSample(), displayApiTarget(), fetchHealth() (+21 more)

### Community 6 - "TASK-06.json"
Cohesion: 0.14
Nodes (6): export_model(), _fp16_convolution_weights(), main(), NAFNetSmall, parameter_count(), test_nafnet_small_parameters_and_preset_shapes()

### Community 7 - "main.rs"
Cohesion: 0.11
Nodes (23): eslint, jsdom, tailwindcss, @testing-library/user-event, @types/node, @types/react, @types/react-dom, typescript (+15 more)

### Community 8 - "train_student.py"
Cohesion: 0.17
Nodes (8): _as_rgb(), _augment(), _autocast(), evaluate(), _palette_accuracy(), _palette_tensor(), _ssim_batch(), train()

### Community 9 - "studio.spec.ts"
Cohesion: 0.25
Nodes (4): @playwright/test, @playwright/test@^1.50.0, CATALOG_PATH, TEST_PNG_PATH

### Community 10 - "api.ts"
Cohesion: 0.20
Nodes (10): distillation_loss(), LPIPSFeatureDistance, oklab_l1(), palette_ste_loss(), patchgan_discriminator_loss(), patchgan_generator_loss(), rgb_to_oklab(), sobel_l1() (+2 more)

### Community 11 - "pixel16-decode"
Cohesion: 0.10
Nodes (20): compilerOptions, allowImportingTsExtensions, isolatedModules, jsx, lib, module, moduleDetection, moduleResolution (+12 more)

### Community 13 - "compilerOptions"
Cohesion: 0.15
Nodes (17): check(), chunk(), image(), post(), test_conversion(), test_inputs(), test_invalid_requests(), test_orientation() (+9 more)

### Community 14 - "TASK-05.json"
Cohesion: 0.19
Nodes (17): convert(), encode(), hex_file(), verify(), collapse(), decode(), fixture(), options() (+9 more)

### Community 15 - "TASK-07.json"
Cohesion: 0.18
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

### Community 25 - "framing.py"
Cohesion: 0.11
Nodes (15): _contain(), _cutout(), _portrait(), prepare(), _resize(), _transparent(), _adapter(), _faces() (+7 more)

### Community 26 - "vite.config.ts"
Cohesion: 0.18
Nodes (6): @reticlehq/vite-plugin, @reticlehq/vite-plugin@4.3.0, AVATAR_DIR, __dirname, predefinedAvatarsStaticPlugin(), serveAvatarAsset()

### Community 27 - "scripts"
Cohesion: 0.24
Nodes (8): adaptive(), linear(), nearest(), oklab(), project(), srgb(), test_bayer(), test_color()

### Community 28 - "eslint.config.js"
Cohesion: 0.16
Nodes (11): brand(), PatchDiscriminator, main(), SameIdentity, SameTeacher, test_all_five_loss_terms_backpropagate_finite_gradients(), test_cpu_one_step_and_fp16_onnx_runtime_parity(), test_pair_tar_exact_dedupe_and_license_firewall() (+3 more)

### Community 29 - "App"
Cohesion: 0.11
Nodes (17): react, App(), emitRegistration(), handleConfirmCustom(), handleConfirmPredefined(), handlePaletteChange(), handlePresetChange(), handleSelectFile() (+9 more)

### Community 30 - "Telemetry.test.tsx"
Cohesion: 0.28
Nodes (5): @testing-library/react, vitest, COPY, EngineMode, LocaleId

### Community 31 - "PixelStage"
Cohesion: 0.22
Nodes (9): clsx, react-dom, tailwind-merge, dependencies, @base-ui/react@^1.0.0, clsx@^2.1.1, react@^19.0.0, react-dom@^19.0.0 (+1 more)

### Community 32 - "stage_colab.py"
Cohesion: 0.22
Nodes (8): @eslint/js, eslint-plugin-react-hooks, eslint-plugin-react-refresh, typescript-eslint, @eslint/js@^9.22.0, eslint-plugin-react-hooks@^5.1.0, eslint-plugin-react-refresh@^0.4.19, typescript-eslint@^8.26.0

### Community 35 - "pixel16-decode"
Cohesion: 0.25
Nodes (8): scripts, build, dev, lint, preview, test, test:e2e, typecheck

### Community 36 - "PixelStage"
Cohesion: 0.33
Nodes (9): engineBadgeClass(), formatEngineLabel(), PixelStage(), handleDownload1x(), handleDownloadHex(), handleDownloadManifest(), handleDownloadNx(), base64ToBlob() (+1 more)

### Community 37 - "vitest"
Cohesion: 0.40
Nodes (4): @tailwindcss/vite, @vitejs/plugin-react, @tailwindcss/vite@^4.1.0, @vitejs/plugin-react@^4.3.4

### Community 39 - "@reticlehq/react"
Cohesion: 0.40
Nodes (4): @reticlehq/react, @reticlehq/react@4.3.0, ImportMeta, ImportMetaEnv

## Knowledge Gaps
- **1 isolated node(s):** `pixel16-decode`
  These have ≤1 connection - possible missing edges. (Counts symbols only; 328 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **6 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `@base-ui/react` connect `TASK-01.json` to `PixelStage`, `App.tsx`, `main.rs`?**
  _High betweenness centrality (0.012) - this node is a cross-community bridge._
- **What connects `pixel16-decode` to the rest of the system?**
  _1 weakly-connected nodes found - possible missing edges._
- **Should `TASK-04.json` be split into smaller, more focused modules?**
  _Cohesion score 0.06692242114236999 - nodes in this community are weakly interconnected._
- **Why does `vitest` connect `Telemetry.test.tsx` to `App`, `vitest`, `TASK-03.json`, `main.rs`?**
  _High betweenness centrality (0.010) - this node is a cross-community bridge._
- **Should `Baseline and scaffold` be split into smaller, more focused modules?**
  _Cohesion score 0.08974358974358974 - nodes in this community are weakly interconnected._
- **Why does `NAFNetSmall` connect `TASK-06.json` to `TASK-04.json`, `train_student.py`, `eslint.config.js`, `TASK-07.json`?**
  _High betweenness centrality (0.009) - this node is a cross-community bridge._
- **Should `TASK-03.json` be split into smaller, more focused modules?**
  _Cohesion score 0.1361344537815126 - nodes in this community are weakly interconnected._