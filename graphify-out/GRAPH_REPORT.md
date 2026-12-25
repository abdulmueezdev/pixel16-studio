# Graph Report - pixel16-studio  (2026-12-25)

## Corpus Check
- cluster-only mode — file stats not available

## Summary
- 712 nodes · 1514 edges · 36 communities (31 shown, 5 thin omitted)
- Extraction: 99% EXTRACTED · 1% INFERRED · 0% AMBIGUOUS · INFERRED: 14 edges (avg confidence: 0.89)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `7ec6f272`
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
- TASK-02.json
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
- studio.spec.ts
- scripts
- PixelStage
- stage_colab.py
- @testing-library/jest-dom
- tsconfig.json
- pixel16-decode

## God Nodes (most connected - your core abstractions)
1. `App()` - 27 edges
2. `convert()` - 20 edges
3. `compilerOptions` - 19 edges
4. `train()` - 18 edges
5. `NAFNetSmall` - 17 edges
6. `fixture()` - 16 edges
7. `generate_pairs()` - 16 edges
8. `cn()` - 16 edges
9. `compilerOptions` - 16 edges
10. `ApiClientError` - 14 edges

## Surprising Connections (you probably didn't know these)
- `process()` --indirect_call--> `adaptive()`  [INFERRED]
  api/main.py → engine/color.py
- `test_recovery()` --uses--> `CutoutUnavailable`  [INFERRED]
  tests/test_framing.py → engine/framing.py
- `test_cpu_one_step_and_fp16_onnx_runtime_parity()` --calls--> `LPIPSFeatureDistance`  [EXTRACTED]
  tests/test_ml_pipeline.py → ml/losses.py
- `test_cpu_one_step_and_fp16_onnx_runtime_parity()` --calls--> `PatchDiscriminator`  [EXTRACTED]
  tests/test_ml_pipeline.py → ml/losses.py
- `_native_input()` --calls--> `prepare()`  [EXTRACTED]
  ml/gen_pairs.py → engine/framing.py

## Import Cycles
- None detected.

## Communities (36 total, 5 thin omitted)

### Community 0 - "TASK-04.json"
Cohesion: 0.08
Nodes (45): adaptive(), brand(), linear(), nearest(), oklab(), project(), srgb(), convert() (+37 more)

### Community 1 - "Baseline and scaffold"
Cohesion: 0.06
Nodes (25): convert(), error(), gallery(), health(), palettes(), process(), Studio, bounded() (+17 more)

### Community 2 - "gen_pairs.py"
Cohesion: 0.08
Nodes (23): main(), DINOv2IdentityFloor, generate_pairs(), _load_rgba(), main(), _native_identity_ssim(), _native_input(), pixel_hash() (+15 more)

### Community 3 - "TASK-01.json"
Cohesion: 0.17
Nodes (27): AppProps, AvatarGallery(), AvatarGalleryProps, formatBytes(), PhotoDropzone(), PhotoDropzoneProps, PixelStageProps, ZOOM_OPTIONS (+19 more)

### Community 4 - "App.tsx"
Cohesion: 0.14
Nodes (28): handleConvert(), ApiClientError, apiUrl(), convertImage(), DEFAULT_API_BASE_URL, differsFromSample(), displayApiTarget(), fetchHealth() (+20 more)

### Community 5 - "TASK-03.json"
Cohesion: 0.14
Nodes (10): export_model(), _fp16_convolution_weights(), main(), NAFNetSmall, parameter_count(), SameIdentity, SameTeacher, test_cpu_one_step_and_fp16_onnx_runtime_parity() (+2 more)

### Community 6 - "TASK-06.json"
Cohesion: 0.15
Nodes (24): @base-ui/react, ConvertControls(), ConvertControlsProps, getLockedSwatches(), SwitchRow(), SwitchRowProps, ACCEPTED_IMAGE_TYPES, ALL_PALETTE_IDS (+16 more)

### Community 7 - "main.rs"
Cohesion: 0.14
Nodes (9): _as_rgb(), _augment(), _autocast(), evaluate(), PairTarDataset, _palette_accuracy(), _palette_tensor(), _ssim_batch() (+1 more)

### Community 8 - "TASK-02.json"
Cohesion: 0.12
Nodes (16): react, App(), emitRegistration(), handleConfirmCustom(), handleConfirmPredefined(), handlePaletteChange(), handlePresetChange(), handleSelectFile() (+8 more)

### Community 9 - "TASK-00.json"
Cohesion: 0.11
Nodes (10): @playwright/test, @reticlehq/vite-plugin, @playwright/test@^1.50.0, @reticlehq/vite-plugin@4.3.0, CATALOG_PATH, TEST_PNG_PATH, AVATAR_DIR, __dirname (+2 more)

### Community 10 - "api.ts"
Cohesion: 0.10
Nodes (20): compilerOptions, allowImportingTsExtensions, isolatedModules, jsx, lib, module, moduleDetection, moduleResolution (+12 more)

### Community 12 - "compilerOptions"
Cohesion: 0.22
Nodes (9): distillation_loss(), oklab_l1(), palette_ste_loss(), patchgan_discriminator_loss(), patchgan_generator_loss(), rgb_to_oklab(), sobel_l1(), _srgb_to_linear() (+1 more)

### Community 13 - "compilerOptions"
Cohesion: 0.11
Nodes (17): compilerOptions, allowImportingTsExtensions, isolatedModules, lib, module, moduleDetection, moduleResolution, noEmit (+9 more)

### Community 14 - "TASK-05.json"
Cohesion: 0.12
Nodes (15): acceptanceCriteria, category, dependencies, description, estimatedComplexity, execution, flows, id (+7 more)

### Community 15 - "TASK-07.json"
Cohesion: 0.12
Nodes (15): acceptanceCriteria, category, dependencies, description, estimatedComplexity, execution, flows, id (+7 more)

### Community 16 - "vite.config.ts"
Cohesion: 0.12
Nodes (15): acceptanceCriteria, category, dependencies, description, estimatedComplexity, execution, flows, id (+7 more)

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
Cohesion: 0.16
Nodes (7): LPIPSFeatureDistance, PatchDiscriminator, main(), test_all_five_loss_terms_backpropagate_finite_gradients(), test_training_loop_reports_all_preset_floors_and_saves_resumable_state(), __init__(), TinyLPIPSFeatures

### Community 23 - "@tailwindcss/vite"
Cohesion: 0.18
Nodes (3): LayerNorm2d, NAFBlock, PresetFiLM

### Community 24 - "devDependencies"
Cohesion: 0.13
Nodes (15): eslint, jsdom, tailwindcss, @types/node, @types/react, @types/react-dom, typescript, devDependencies (+7 more)

### Community 25 - "package.json"
Cohesion: 0.18
Nodes (13): clsx, react-dom, tailwind-merge, dependencies, @base-ui/react@^1.0.0, clsx@^2.1.1, react@^19.0.0, react-dom@^19.0.0 (+5 more)

### Community 26 - "tsconfig.json"
Cohesion: 0.22
Nodes (8): @eslint/js, eslint-plugin-react-hooks, eslint-plugin-react-refresh, typescript-eslint, @eslint/js@^9.22.0, eslint-plugin-react-hooks@^5.1.0, eslint-plugin-react-refresh@^0.4.19, typescript-eslint@^8.26.0

### Community 27 - "scripts"
Cohesion: 0.25
Nodes (8): scripts, build, dev, lint, preview, test, test:e2e, typecheck

### Community 28 - "eslint.config.js"
Cohesion: 0.39
Nodes (8): formatEngineLabel(), PixelStage(), handleDownload1x(), handleDownloadHex(), handleDownloadManifest(), handleDownloadNx(), base64ToBlob(), triggerDownload()

### Community 29 - "studio.spec.ts"
Cohesion: 0.29
Nodes (6): @testing-library/react, @testing-library/user-event, vitest, @testing-library/react@^16.2.0, @testing-library/user-event@^14.6.0, vitest@^3.0.8

### Community 31 - "PixelStage"
Cohesion: 0.40
Nodes (4): @reticlehq/react, @reticlehq/react@4.3.0, ImportMeta, ImportMetaEnv

### Community 32 - "stage_colab.py"
Cohesion: 0.40
Nodes (4): @tailwindcss/vite, @vitejs/plugin-react, @tailwindcss/vite@^4.1.0, @vitejs/plugin-react@^4.3.4

## Knowledge Gaps
- **1 isolated node(s):** `pixel16-decode`
  These have ≤1 connection - possible missing edges. (Counts symbols only; 307 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **5 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `@base-ui/react` connect `TASK-06.json` to `package.json`, `TASK-01.json`?**
  _High betweenness centrality (0.016) - this node is a cross-community bridge._
- **What connects `pixel16-decode` to the rest of the system?**
  _1 weakly-connected nodes found - possible missing edges._
- **Should `TASK-04.json` be split into smaller, more focused modules?**
  _Cohesion score 0.07725607725607726 - nodes in this community are weakly interconnected._
- **Why does `react` connect `TASK-02.json` to `package.json`, `TASK-01.json`?**
  _High betweenness centrality (0.010) - this node is a cross-community bridge._
- **Should `Baseline and scaffold` be split into smaller, more focused modules?**
  _Cohesion score 0.06327683615819209 - nodes in this community are weakly interconnected._
- **Why does `NAFNetSmall` connect `TASK-03.json` to `gen_pairs.py`, `main.rs`, `vitest`, `@tailwindcss/vite`?**
  _High betweenness centrality (0.010) - this node is a cross-community bridge._
- **Should `gen_pairs.py` be split into smaller, more focused modules?**
  _Cohesion score 0.08065458796025717 - nodes in this community are weakly interconnected._