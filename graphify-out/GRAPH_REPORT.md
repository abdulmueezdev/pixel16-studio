# Graph Report - pixel16-studio  (2026-12-25)

## Corpus Check
- 81 files · ~67,407 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 18 file(s) not represented in the graph (top: (none) 16, .example 2)

## Summary
- 891 nodes · 2093 edges · 45 communities (39 shown, 6 thin omitted)
- Extraction: 99% EXTRACTED · 1% INFERRED · 0% AMBIGUOUS · INFERRED: 25 edges (avg confidence: 0.86)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `3f181a4d`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- test_api.py
- main.py
- lpips_factory.py
- TASK-01.json
- App.tsx
- TASK-03.json
- TASK-06.json
- main.rs
- train_student.py
- studio.spec.ts
- losses.py
- pixel16-decode
- compilerOptions
- test_engine.py
- framing.py
- numpy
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
- vite.config.ts
- test_ml_pipeline.py
- fetch_weights.py
- App
- Telemetry.test.tsx
- PixelStage
- stage_colab.py
- PairTarDataset
- TarFile
- pixel16-decode
- PixelStage
- vitest
- @reticlehq/react
- neural.py
- @testing-library/jest-dom
- tsconfig.json
- pixel16-decode
- test_smoke_prep.py
- gen_pairs.py

## God Nodes (most connected - your core abstractions)
1. `App()` - 27 edges
2. `generate_pairs()` - 21 edges
3. `PairTarDataset` - 21 edges
4. `convert()` - 21 edges
5. `train()` - 19 edges
6. `compilerOptions` - 19 edges
7. `preflight()` - 18 edges
8. `NAFNetSmall` - 17 edges
9. `fixture()` - 17 edges
10. `cn()` - 17 edges

## Surprising Connections (you probably didn't know these)
- `process()` --indirect_call--> `adaptive()`  [INFERRED]
  api/main.py → engine/color.py
- `_fetch_open_images_medium()` --calls--> `load_models()`  [EXTRACTED]
  ml/prepare_smoke_sources.py → engine/neural.py
- `process()` --calls--> `render()`  [EXTRACTED]
  api/main.py → engine/neural.py
- `test_icon_routes_v1_by_default_and_honors_override()` --calls--> `render()`  [EXTRACTED]
  tests/test_neural_gate.py → engine/neural.py
- `test_pair_tar_exact_dedupe_and_license_firewall()` --calls--> `_verify_source()`  [EXTRACTED]
  tests/test_ml_pipeline.py → ml/gen_pairs.py

## Import Cycles
- None detected.

## Communities (45 total, 6 thin omitted)

### Community 0 - "test_api.py"
Cohesion: 0.12
Nodes (22): load_student(), check(), chunk(), image(), post(), test_conversion(), test_convert_concurrency_limit(), test_inputs() (+14 more)

### Community 1 - "main.py"
Cohesion: 0.09
Nodes (15): convert(), error(), gallery(), health(), palettes(), process(), Studio, bounded() (+7 more)

### Community 2 - "lpips_factory.py"
Cohesion: 0.33
Nodes (5): _gabor_3x3(), _mixing_weights(), MultiScalePerceptualNet, _normalize_kernel(), _stage1_weights()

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
Cohesion: 0.09
Nodes (15): main(), export_model(), _fp16_convolution_weights(), main(), _prepare_canvas(), PatchDiscriminator, NAFNetSmall, parameter_count() (+7 more)

### Community 7 - "main.rs"
Cohesion: 0.11
Nodes (23): eslint, jsdom, tailwindcss, @testing-library/user-event, @types/node, @types/react, @types/react-dom, typescript (+15 more)

### Community 8 - "train_student.py"
Cohesion: 0.14
Nodes (8): _as_rgb(), _augment(), _autocast(), evaluate(), _palette_accuracy(), _palette_tensor(), _project_and_ssim(), train()

### Community 9 - "studio.spec.ts"
Cohesion: 0.25
Nodes (4): @playwright/test, @playwright/test@^1.50.0, CATALOG_PATH, TEST_PNG_PATH

### Community 10 - "losses.py"
Cohesion: 0.08
Nodes (13): distillation_loss(), LPIPSFeatureDistance, oklab_l1(), palette_ste_loss(), patchgan_discriminator_loss(), patchgan_generator_loss(), rgb_to_oklab(), sobel_l1() (+5 more)

### Community 11 - "pixel16-decode"
Cohesion: 0.10
Nodes (20): compilerOptions, allowImportingTsExtensions, isolatedModules, jsx, lib, module, moduleDetection, moduleResolution (+12 more)

### Community 13 - "test_engine.py"
Cohesion: 0.19
Nodes (17): convert(), encode(), hex_file(), verify(), ssim(), decode(), fixture(), options() (+9 more)

### Community 14 - "framing.py"
Cohesion: 0.14
Nodes (17): _contain(), _cutout(), CutoutUnavailable, Models, _portrait(), prepare(), render(), _transparent() (+9 more)

### Community 15 - "numpy"
Cohesion: 0.18
Nodes (12): adaptive(), brand(), linear(), nearest(), oklab(), project(), srgb(), area() (+4 more)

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

### Community 25 - "prepare_smoke_sources.py"
Cohesion: 0.07
Nodes (33): pixel_hash(), _render_v1(), _assign_and_interleave(), _assign_and_interleave_medium(), _build_hf_manifests(), canny_edges(), _canny_single(), _crop_fit() (+25 more)

### Community 26 - "vite.config.ts"
Cohesion: 0.18
Nodes (6): @reticlehq/vite-plugin, @reticlehq/vite-plugin@4.3.0, AVATAR_DIR, __dirname, predefinedAvatarsStaticPlugin(), serveAvatarAsset()

### Community 27 - "test_ml_pipeline.py"
Cohesion: 0.19
Nodes (14): _dir_manifest(), _group_for_split(), _make_source_pair(), MismatchTeacher, SameIdentity, SameTeacher, _source_entry(), test_max_pairs_and_max_attempts_budget_caps() (+6 more)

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

### Community 33 - "PairTarDataset"
Cohesion: 0.15
Nodes (3): _render_samples(), Pair, PairTarDataset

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

### Community 40 - "neural.py"
Cohesion: 0.13
Nodes (9): _resize(), _adapter(), _faces(), load_models(), predict(), _mask(), _session(), verified() (+1 more)

### Community 44 - "test_smoke_prep.py"
Cohesion: 0.14
Nodes (12): _split_for(), build_multiscale_perceptual_features(), write_cleanroom_lpips_bundle(), load_lpips(), verify_lpips_bundle(), test_lpips_manifest_validation_and_factory_allowlist(), _group_for_split(), test_canny_edges_deterministic_opaque_and_transparent() (+4 more)

### Community 46 - "gen_pairs.py"
Cohesion: 0.12
Nodes (17): DINOv2IdentityFloor, generate_pairs(), _load_rgba(), main(), _native_identity_ssim(), _native_input(), _nonempty_str(), _resolve_asset() (+9 more)

## Knowledge Gaps
- **1 isolated node(s):** `pixel16-decode`
  These have ≤1 connection - possible missing edges. (Counts symbols only; 366 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **6 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `PairTarDataset` connect `PairTarDataset` to `train_student.py`, `test_ml_pipeline.py`, `TASK-06.json`?**
  _High betweenness centrality (0.013) - this node is a cross-community bridge._
- **What connects `pixel16-decode` to the rest of the system?**
  _1 weakly-connected nodes found - possible missing edges._
- **Should `test_api.py` be split into smaller, more focused modules?**
  _Cohesion score 0.11522048364153627 - nodes in this community are weakly interconnected._
- **Why does `NAFNetSmall` connect `TASK-06.json` to `train_student.py`, `losses.py`, `test_ml_pipeline.py`?**
  _High betweenness centrality (0.009) - this node is a cross-community bridge._
- **Should `main.py` be split into smaller, more focused modules?**
  _Cohesion score 0.09176788124156546 - nodes in this community are weakly interconnected._
- **Why does `@base-ui/react` connect `TASK-01.json` to `PixelStage`, `App.tsx`, `main.rs`?**
  _High betweenness centrality (0.009) - this node is a cross-community bridge._
- **Should `TASK-03.json` be split into smaller, more focused modules?**
  _Cohesion score 0.1361344537815126 - nodes in this community are weakly interconnected._