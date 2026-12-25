# Graph Report - pixel16-studio  (2026-12-25)

## Corpus Check
- 81 files · ~66,446 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 18 file(s) not represented in the graph (top: (none) 16, .example 2)

## Summary
- 887 nodes · 2078 edges · 45 communities (41 shown, 4 thin omitted)
- Extraction: 99% EXTRACTED · 1% INFERRED · 0% AMBIGUOUS · INFERRED: 24 edges (avg confidence: 0.85)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `8ecb726c`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- gen_pairs.py
- test_api.py
- lpips_factory.py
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
- numpy
- LayerNorm2d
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
- colab_job.py
- App
- Telemetry.test.tsx
- PixelStage
- stage_colab.py
- PairTarDataset
- hashlib
- pixel16-decode
- PixelStage
- vitest
- @reticlehq/react
- neural.py
- @testing-library/jest-dom
- tsconfig.json
- pixel16-decode
- test_smoke_prep.py
- remote_weights.py
- gen_pairs.py

## God Nodes (most connected - your core abstractions)
1. `App()` - 27 edges
2. `PairTarDataset` - 21 edges
3. `convert()` - 21 edges
4. `generate_pairs()` - 20 edges
5. `train()` - 19 edges
6. `compilerOptions` - 19 edges
7. `NAFNetSmall` - 17 edges
8. `preflight()` - 17 edges
9. `fixture()` - 17 edges
10. `cn()` - 17 edges

## Surprising Connections (you probably didn't know these)
- `process()` --indirect_call--> `adaptive()`  [INFERRED]
  api/main.py → engine/color.py
- `test_pair_tar_exact_dedupe_and_license_firewall()` --calls--> `_verify_source()`  [EXTRACTED]
  tests/test_ml_pipeline.py → ml/gen_pairs.py
- `_render_v1()` --calls--> `render()`  [EXTRACTED]
  ml/gen_pairs.py → engine/framing.py
- `_native_identity_ssim()` --calls--> `ssim()`  [EXTRACTED]
  ml/gen_pairs.py → engine/spatial.py
- `_group_for_split()` --calls--> `_split_for()`  [EXTRACTED]
  tests/test_ml_pipeline.py → ml/gen_pairs.py

## Import Cycles
- None detected.

## Communities (45 total, 4 thin omitted)

### Community 0 - "gen_pairs.py"
Cohesion: 0.26
Nodes (7): validate_manifest_coverage(), validate_source_geometry(), verify_dinov2_bundle(), main(), _path(), preflight(), _verify_dir_or_remote()

### Community 1 - "test_api.py"
Cohesion: 0.05
Nodes (35): convert(), error(), gallery(), health(), palettes(), process(), Studio, bounded() (+27 more)

### Community 2 - "lpips_factory.py"
Cohesion: 0.38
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
Cohesion: 0.11
Nodes (11): export_model(), _fp16_convolution_weights(), main(), _prepare_canvas(), NAFNetSmall, parameter_count(), test_cpu_one_step_and_fp16_onnx_runtime_parity(), test_nafnet_small_parameters_and_preset_shapes() (+3 more)

### Community 7 - "main.rs"
Cohesion: 0.11
Nodes (23): eslint, jsdom, tailwindcss, @testing-library/user-event, @types/node, @types/react, @types/react-dom, typescript (+15 more)

### Community 8 - "train_student.py"
Cohesion: 0.14
Nodes (8): _as_rgb(), _augment(), _autocast(), evaluate(), _palette_accuracy(), _palette_tensor(), _project_and_ssim(), train()

### Community 9 - "studio.spec.ts"
Cohesion: 0.25
Nodes (4): @playwright/test, @playwright/test@^1.50.0, CATALOG_PATH, TEST_PNG_PATH

### Community 10 - "api.ts"
Cohesion: 0.20
Nodes (10): distillation_loss(), LPIPSFeatureDistance, oklab_l1(), palette_ste_loss(), patchgan_discriminator_loss(), patchgan_generator_loss(), rgb_to_oklab(), sobel_l1() (+2 more)

### Community 11 - "pixel16-decode"
Cohesion: 0.10
Nodes (20): compilerOptions, allowImportingTsExtensions, isolatedModules, jsx, lib, module, moduleDetection, moduleResolution (+12 more)

### Community 14 - "numpy"
Cohesion: 0.07
Nodes (50): adaptive(), linear(), nearest(), oklab(), project(), srgb(), convert(), hex_file() (+42 more)

### Community 15 - "LayerNorm2d"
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

### Community 25 - "prepare_smoke_sources.py"
Cohesion: 0.22
Nodes (14): pixel_hash(), _render_v1(), _assign_and_interleave(), _assign_and_interleave_medium(), _crop_fit(), _download_oi_image(), _fetch_kenney_icons(), _fetch_kenney_pack_icons() (+6 more)

### Community 26 - "vite.config.ts"
Cohesion: 0.18
Nodes (6): @reticlehq/vite-plugin, @reticlehq/vite-plugin@4.3.0, AVATAR_DIR, __dirname, predefinedAvatarsStaticPlugin(), serveAvatarAsset()

### Community 27 - "test_ml_pipeline.py"
Cohesion: 0.17
Nodes (16): brand(), _dir_manifest(), _group_for_split(), _make_source_pair(), MismatchTeacher, SameIdentity, SameTeacher, _source_entry() (+8 more)

### Community 28 - "colab_job.py"
Cohesion: 0.18
Nodes (7): main(), PatchDiscriminator, load_lpips(), main(), verify_lpips_bundle(), test_lpips_manifest_validation_and_factory_allowlist(), test_cleanroom_lpips_bundle_loads_and_backprops_all_preset_sizes()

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
Cohesion: 0.14
Nodes (3): _render_samples(), Pair, PairTarDataset

### Community 34 - "hashlib"
Cohesion: 0.20
Nodes (5): load_teacher(), SDXLLightningAdapterTeacher, sha256_file(), verify_artifact_manifest(), verify_directory_manifest()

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
Cohesion: 0.09
Nodes (9): _adapter(), load_student(), _session(), verified(), verify_file(), extract_data(), main(), fetch() (+1 more)

### Community 44 - "test_smoke_prep.py"
Cohesion: 0.14
Nodes (12): build_multiscale_perceptual_features(), write_cleanroom_lpips_bundle(), canny_edges(), _canny_single(), _nms_faces(), _group_for_split(), test_canny_edges_deterministic_opaque_and_transparent(), test_generate_pairs_rejects_degenerate_output_and_honors_custom_floors() (+4 more)

### Community 45 - "remote_weights.py"
Cohesion: 0.24
Nodes (8): _build_hf_manifests(), _hf_tree_digests(), ensure_job_weights(), ensure_remote_artifact(), ensure_remote_directory(), _safe_rel_path(), _stream_verified(), validate_remote_manifest()

### Community 46 - "gen_pairs.py"
Cohesion: 0.17
Nodes (10): DINOv2IdentityFloor, generate_pairs(), _load_rgba(), main(), _native_identity_ssim(), _nonempty_str(), _resolve_asset(), _split_for() (+2 more)

## Knowledge Gaps
- **1 isolated node(s):** `pixel16-decode`
  These have ≤1 connection - possible missing edges. (Counts symbols only; 364 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **4 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `PairTarDataset` connect `PairTarDataset` to `train_student.py`, `test_ml_pipeline.py`, `colab_job.py`, `TASK-06.json`?**
  _High betweenness centrality (0.013) - this node is a cross-community bridge._
- **What connects `pixel16-decode` to the rest of the system?**
  _1 weakly-connected nodes found - possible missing edges._
- **Should `test_api.py` be split into smaller, more focused modules?**
  _Cohesion score 0.05 - nodes in this community are weakly interconnected._
- **Why does `NAFNetSmall` connect `TASK-06.json` to `train_student.py`, `test_ml_pipeline.py`, `colab_job.py`, `LayerNorm2d`?**
  _High betweenness centrality (0.009) - this node is a cross-community bridge._
- **Should `TASK-03.json` be split into smaller, more focused modules?**
  _Cohesion score 0.1361344537815126 - nodes in this community are weakly interconnected._
- **Why does `@base-ui/react` connect `TASK-01.json` to `PixelStage`, `App.tsx`, `main.rs`?**
  _High betweenness centrality (0.009) - this node is a cross-community bridge._
- **Should `TASK-06.json` be split into smaller, more focused modules?**
  _Cohesion score 0.11375661375661375 - nodes in this community are weakly interconnected._