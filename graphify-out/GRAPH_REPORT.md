# Graph Report - pixel16-studio  (2026-12-25)

## Corpus Check
- cluster-only mode — file stats not available

## Summary
- 540 nodes · 1079 edges · 27 communities (22 shown, 5 thin omitted)
- Extraction: 99% EXTRACTED · 1% INFERRED · 0% AMBIGUOUS · INFERRED: 11 edges (avg confidence: 0.87)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `7fee7bb1`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- TASK-04.json
- Baseline and scaffold
- test_engine.py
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
- @testing-library/jest-dom
- @playwright/test
- tsconfig.json

## God Nodes (most connected - your core abstractions)
1. `App()` - 27 edges
2. `convert()` - 20 edges
3. `compilerOptions` - 19 edges
4. `fixture()` - 16 edges
5. `cn()` - 16 edges
6. `compilerOptions` - 16 edges
7. `ApiClientError` - 14 edges
8. `Failure` - 14 edges
9. `CopyBundle` - 13 edges
10. `test_framed_calibration()` - 13 edges

## Surprising Connections (you probably didn't know these)
- `process()` --indirect_call--> `adaptive()`  [INFERRED]
  api/main.py → engine/color.py
- `test_recovery()` --uses--> `CutoutUnavailable`  [INFERRED]
  tests/test_framing.py → engine/framing.py
- `convert()` --references--> `post()`  [EXTRACTED]
  api/main.py → tests/test_api.py
- `palettes()` --calls--> `brand()`  [EXTRACTED]
  api/main.py → engine/color.py
- `process()` --calls--> `render()`  [EXTRACTED]
  api/main.py → engine/framing.py

## Import Cycles
- None detected.

## Communities (27 total, 5 thin omitted)

### Community 0 - "TASK-04.json"
Cohesion: 0.12
Nodes (15): acceptanceCriteria, category, dependencies, description, estimatedComplexity, execution, flows, id (+7 more)

### Community 1 - "Baseline and scaffold"
Cohesion: 0.10
Nodes (14): convert(), error(), gallery(), health(), palettes(), process(), Studio, bounded() (+6 more)

### Community 2 - "test_engine.py"
Cohesion: 0.06
Nodes (56): adaptive(), brand(), linear(), nearest(), oklab(), project(), srgb(), convert() (+48 more)

### Community 3 - "TASK-01.json"
Cohesion: 0.12
Nodes (15): acceptanceCriteria, category, dependencies, description, estimatedComplexity, execution, flows, id (+7 more)

### Community 4 - "App.tsx"
Cohesion: 0.07
Nodes (64): @base-ui/react, react, handlePaletteChange(), handlePresetChange(), AppProps, AvatarGallery(), AvatarGalleryProps, ConvertControls() (+56 more)

### Community 5 - "TASK-03.json"
Cohesion: 0.12
Nodes (15): acceptanceCriteria, category, dependencies, description, estimatedComplexity, execution, flows, id (+7 more)

### Community 6 - "TASK-06.json"
Cohesion: 0.12
Nodes (15): acceptanceCriteria, category, dependencies, description, estimatedComplexity, execution, flows, id (+7 more)

### Community 8 - "TASK-02.json"
Cohesion: 0.12
Nodes (15): acceptanceCriteria, category, dependencies, description, estimatedComplexity, execution, flows, id (+7 more)

### Community 9 - "TASK-00.json"
Cohesion: 0.12
Nodes (15): acceptanceCriteria, category, dependencies, description, estimatedComplexity, execution, flows, id (+7 more)

### Community 10 - "api.ts"
Cohesion: 0.09
Nodes (39): App(), emitRegistration(), handleConfirmCustom(), handleConfirmPredefined(), handleConvert(), handleSelectFile(), ApiClientError, apiUrl() (+31 more)

### Community 12 - "compilerOptions"
Cohesion: 0.10
Nodes (20): compilerOptions, allowImportingTsExtensions, isolatedModules, jsx, lib, module, moduleDetection, moduleResolution (+12 more)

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
Cohesion: 0.15
Nodes (6): CATALOG_PATH, TEST_PNG_PATH, AVATAR_DIR, __dirname, predefinedAvatarsStaticPlugin(), serveAvatarAsset()

### Community 17 - "devDependencies"
Cohesion: 0.18
Nodes (11): eslint, tailwindcss, @types/node, @types/react, typescript, devDependencies, eslint@^9.22.0, tailwindcss@^4.1.0 (+3 more)

### Community 18 - "dependencies"
Cohesion: 0.22
Nodes (9): clsx, react-dom, tailwind-merge, dependencies, @base-ui/react@^1.0.0, clsx@^2.1.1, react@^19.0.0, react-dom@^19.0.0 (+1 more)

### Community 19 - "eslint.config.js"
Cohesion: 0.22
Nodes (8): @eslint/js, eslint-plugin-react-hooks, eslint-plugin-react-refresh, typescript-eslint, @eslint/js@^9.22.0, eslint-plugin-react-hooks@^5.1.0, eslint-plugin-react-refresh@^0.4.19, typescript-eslint@^8.26.0

### Community 20 - "package.json"
Cohesion: 0.22
Nodes (8): jsdom, @types/react-dom, jsdom@^26.0.0, @types/react-dom@^19.0.0, name, private, type, version

### Community 21 - "scripts"
Cohesion: 0.25
Nodes (8): scripts, build, dev, lint, preview, test, test:e2e, typecheck

### Community 22 - "vitest"
Cohesion: 0.29
Nodes (6): @testing-library/react, @testing-library/user-event, vitest, @testing-library/react@^16.2.0, @testing-library/user-event@^14.6.0, vitest@^3.0.8

### Community 23 - "@tailwindcss/vite"
Cohesion: 0.40
Nodes (4): @tailwindcss/vite, @vitejs/plugin-react, @tailwindcss/vite@^4.1.0, @vitejs/plugin-react@^4.3.4

## Knowledge Gaps
- **1 isolated node(s):** `pixel16-decode`
  These have ≤1 connection - possible missing edges. (Counts symbols only; 252 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **5 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `@base-ui/react` connect `App.tsx` to `dependencies`, `package.json`?**
  _High betweenness centrality (0.025) - this node is a cross-community bridge._
- **What connects `pixel16-decode` to the rest of the system?**
  _1 weakly-connected nodes found - possible missing edges._
- **Should `TASK-04.json` be split into smaller, more focused modules?**
  _Cohesion score 0.125 - nodes in this community are weakly interconnected._
- **Why does `react` connect `App.tsx` to `dependencies`, `package.json`?**
  _High betweenness centrality (0.016) - this node is a cross-community bridge._
- **Should `Baseline and scaffold` be split into smaller, more focused modules?**
  _Cohesion score 0.0990990990990991 - nodes in this community are weakly interconnected._
- **Why does `vitest` connect `vitest` to `api.ts`, `package.json`, `@tailwindcss/vite`?**
  _High betweenness centrality (0.015) - this node is a cross-community bridge._
- **Should `test_engine.py` be split into smaller, more focused modules?**
  _Cohesion score 0.055825242718446605 - nodes in this community are weakly interconnected._