# Project Build Log

`Current Status`
=================
**Last Updated:** 2026-12-25 02:03 UTC
**Tasks Completed:** 1
**Current Task:** TASK-00 Complete

----------------------------------------------

## Session Log

### TASK-00 · P-1 and P-2 baseline

All commands exited 0 except the expected upstream probe. PATH began with `/tmp/pixel16-tools/bin`.

- `git status -sb` clean before claim on feat/codex-backend. `git log -1` gave fe107b6fb268b55b624f2ad4491c1af1aef51794. `git remote -v` empty, `git rev-parse '@{u}'` exited 128. Local-only exception, no pull.
- Individual `--version` checks gave Git 2.47.3, codex-cli 0.180.0, Graphify 0.9.123, jq 1.8.2, Python 3.14.11, pytest 9.2.0, uv 0.14.0 and openapi-spec-validator 0.9.0. No standalone ponytail skill found. Used prompt guidance.
- `git ls-tree -r HEAD -- engine api ml web assets tests docs contracts graphify-out` confirmed .gitkeep in engine, api, ml, web, assets/palettes, assets/predefined-avatars and tests. Locked paths checked by metadata only. Architecture, system spec, research Content.md and Data.md, both contracts and both graph files tracked and readable. Palette JSON parsed.
- Individual `git check-ignore -v` probes matched .env, .venv/probe, node_modules/probe, datasets/probe and probe.onnx at .gitignore lines 16, 2, 11, 23 and 26 respectively.
- `graphify query TASK-00 --budget 350` located M0. `python /tmp/pixel16-m0.py` (temporary audit) parsed index and specs, compared shared fields and canonical paths, sorted eight unique tasks with graphlib.TopologicalSorter and checked all 157 nodes and 175 edge endpoints. Graph depends_on and example_of sets matched all eight dependencies and four operation IDs. Initial roots were TASK-00 (Codex sandbox) and TASK-04 (Antigravity host only).
- `openapi-spec-validator contracts/api_contract.json` passed. The Python audit walked all 27 local references and used jsonschema.Draft202012Validator with contract components for each operation/status pair. All 16 checks passed including icon, scene, empty gallery and applicable error mocks.
- `git ls-files` showed runner Vitest and Playwright configs only for JS testing. No application Python suite, lint/type configuration, integration or smoke targets yet. No runtime gates claimed.

### Read-only UI & full-stack audit @ `3d8d34d4e3037dccfb5d751ab06686e27113dea5`

- **Date:** 2026-12-28 | **Branch:** `master` (`git pull --rebase` up to date) | **Edits:** NONE (read-only audit; report in `work/ui_audit/AUDIT.md`).
- **Health (`:8000` & `:5173`):** `{"yunet":true,"cutout":true,"nafnet_student_v2":false}`.
- **Gates (all exit 0):** `pytest -W error -q` (125 passed, 28.48s), `ruff` clean, `mypy` core (18 files) + `ml` (13 files) clean, `openapi-spec-validator` OK, `tsc --noEmit` clean, `eslint .` clean, `vite build` (1.32s), `vitest` (4 files / 18 passed), `playwright` (4 passed, 4.3s).
- **Reticle live (`sd7f10985-83d0-45a8-bdc9-90f9953ebc98`, 0 console errors):** (a) gallery select `Dhaba Lantern` → `Avatar ID: lantern`, `0` `POST /api/v1/convert` (`verified: "yes"`); (b) avatar `48x48` (HTTP 200, 1761ms, Zero-Mixel + Binary Alpha PASS, `yes`) & `64x64` (HTTP 200, 1901ms, PASS, `yes`); (c) icon `16x16` (HTTP 200, 1958ms, PASS, `yes`); (d) scene `256x144` `scene-11.jpg` 16:9 (HTTP 200, 763ms, PASS, `yes`) & `avatar-001.jpg` 1:1 (HTTP 200, 578ms, PASS, `yes`). (2 superseded initial checks: radio duplicate accessible name `"Dhaba Lantern Dhaba Lantern..."` and hidden Base UI tabpanel `already_true`.)
- **Key defects recorded in `work/ui_audit/AUDIT.md`:**
  1. `web/src/lib/presets.ts:98, 124-155` + `App.tsx:225-229`: `scene.defaultMaxColors` is `32` (matches spec), but `normalizeParamsForPreset` clamps `prev.max_colors` (16/12 → `24`) and carries over `palette_id` (`avatar → scene` keeps `Adaptive Oklab K-Means` `24-64`; `scene → avatar` keeps `DuoKhata-32` + `24` + `8x`).
  2. `web/src/components/PixelStage.tsx:235, 261`: `flex items-center justify-center overflow-auto` clips `512x288` scene output `90px` left/right on desktop (`130px` at 320px), `minScrollLeft: 0` (unreachable). `engine/framing.py:209-211` center-crops 1:1 photos by 43.75% height with no UI crop guide.
  3. `web/src/components/RegistrationReceipt.tsx:35-46`: `size-20` (`80x80`) circle clips `96x96`/`128x128` avatars.
  4. Dead/locked controls per preset (`ConvertControls.tsx:167-213, 248-320`); duplicate palette control on Avatar (`139-166` + `167-207`); inconsistent grid buttons (`100-130`: `316x44` / `676x44` vs `80-84x44`).
  5. Layout waste (`verticalWastePx`: `892` desktop empty, `315-428` converted, `860` tablet 768px gap), `headerH: 273px` on 320px mobile.
  6. A11y: double Tab stop `PhotoDropzone.tsx:62-84`, duplicate radio names + 12 radio nodes `AvatarGallery.tsx:111-158`, hover-only swatch `title` `ConvertControls.tsx:215-227`, 0px-gap segmented controls, hardcoded English `aria-label`s. Contrast passes WCAG AAA (≥ `7.37:1`).
  7. Dev-facing/unlocalized copy inventory logged (`StudioHeader.tsx:140`, `i18n.ts:207/320/433`, `PixelStage.tsx:194-198, 277`, `api.ts:116/219`, untranslated Urdu technical strings).

## v2 · TASK-00 · 694d802

Host synced master and fast-forwarded feat/codex-backend, tracking origin/master. Graphify query returned 907 nodes, report dated 88c08b21. Ralph --once exited 1 on sandbox D-Bus denial, then 2 on the already pending Phase A files during repeat rebase. Host fallback after successful pre-plan pull verified HEAD, no source changes and identical pre/post diff SHA-256 559c31210f9c72c2898db089cf746ca86491163eabad7676a7376d5f668b0d76. Live GET http://127.0.0.1:18716/api/v1/health returned {"yunet":true,"cutout":true,"nafnet_student_v2":false}. Temporary server stopped. Host python -m pytest -W error -q passed 125 in 23.74s. Proof and flags recorded after read-only gate.
## v2 · TASK-03 · host recovery @ 3c8bc68

The fixed Ralph run reached Task 3, then exited 1 after its iteration cap. Its exact log blocker was `git pull --rebase` exit 128 with unstaged Task 3 changes. Aligned AGENTS.md and AI_MEMORY §6 with the host-only Git rule. Preserved the stashed earlier Task 3 work and reconciled it with Ralph’s native/scaled byte-parity and themed API tests. The post-commit Graphify hook is saved as `.git/hooks/post-commit.off` for restoration at TASK-07.

`python -m pytest -W error -q`: 146 passed. `ruff check api engine ml scripts tests`: passed. `mypy --ignore-missing-imports --check-untyped-defs api engine scripts`: 12 files passed. `mypy --ignore-missing-imports --check-untyped-defs -p ml`: 13 files passed. `openapi-spec-validator contracts/api_contract.json`: OK. Native and scaled no-theme PNG SHA-256 match the saved 3c8bc68 baselines for avatar, icon and scene. Palette spacing, theme grading, independent theme controls and 512/513/519 grid boundaries pass.

Live local health returned `yunet=true`, `cutout=true`, `nafnet_student_v2=false`. `PYTHONPATH=. python tests/api_smoke.py`: six gallery entries and all avatar/icon/scene conversions returned verified output. p95 ms: avatar 2618.65, icon 2667.50, scene 392.11. Temporary server stopped. Visually inspected synthetic avatar and scene outputs for all three theme IDs in ignored `work/theme_review/`. `STUDENT_PIN` remains untouched.
The hook-generated Graphify files are included in this Task 3 commit as the last host-generated snapshot at 3c8bc68. Task 7 remains responsible for the final graph refresh. Concurrent Antigravity Reticle work is preserved as stash@{0}; the earlier, superseded Task 3 snapshot remains stash@{1}. Neither stash is dropped.

## TASK-08 · D10 · feat/codex-backend @ 5d660bd

Timed the live tests/api_smoke.py loop on CPU, two warmups then 20 serial conversions per preset. No concurrent test suite. Measured adapter and subject spans with perf_counter, p95 from API telemetry, process high-water RSS via getrusage. Reference engine, API, contracts and fixtures unchanged from 237d6ad. Used loopback 8000 before and 18716 after. OPENBLAS_NUM_THREADS=1 and OMP_NUM_THREADS=1 in both runs.

| Preset | B17 p95 ms | Before p95 ms | After p95 ms | Limit ms | YuNet calls | IS-Net calls | Median subject ms before → after |
|---|---:|---:|---:|---:|---:|---:|---:|
| Avatar | 7988.54 | 4383.52 | 2406.80 | 2500 | 2 → 1 | 2 → 1 | 1724.23 → 0.002 |
| Alpha icon | 5785.64 | 4382.45 | 18.60 | 60 | 1 → 0 | 2 → 0 | 1947.63 → 0.004 |
| Scene | 2931.37 | 2833.66 | 453.68 | 600 | 1 → 0 | 1 → 0 | 2024.78 → 0.003 |

Framing now records the label from the same face ROI, cutout coverage or original alpha. Only a weak frame reference and the label cross the render/telemetry boundary. No pre-cutout grid enlargement was present. A 12×12 avatar reached the adapter at 12×12 before the model's fixed 1024² preprocessing. Disabling the IS-Net memory pattern reduced peak RSS from 1,928,856 to 1,353,036 KiB. Initial deduplication alone peaked at 1,966,448 KiB with avatar p95 3225.56 ms. Intermediate memory trials measured 4131.53 and 3781.85 ms on avatar while a second API was running. Its CPU time rose by 33 seconds during the latter run. Final run began after that process exited.

192 pytest -W error tests passed. Ruff, mypy core 13 / ML 18, OpenAPI passed. Compared SHA-256 of decoded native and scaled PNG files at none, medieval and darkfantasy. Subjects matched 9/9 (character, character, unknown by preset). Avatar and scene matched 12/12 PNGs. Icon matched 0/6. Reference IS-Net erased 34 opaque pixels from the 48×48 source. Preserving supplied alpha changes the resulting 16×16 projection. Raw measurements and hashes in ignored work/d10/{base,repeat}.{log,json}.

PASS with user-approved exception for all six alpha icon PNGs. Source alpha and the 60 ms limit take priority. Scene and icon tests assert that neither adapter runs and that outputs are identical with and without loaded adapters.

## TASK-09 · STOP at framing calibration · ef0f506

Contract v2.1.0 committed. OpenAPI and 5 focused tests passed. Uncommitted trial used floor(face height / 0.85), 60% of vertical slack above face, edge clamping. Avatar floor unchanged at 0.8276064572765718. Edge before pass 0.9742593001022739, quarter shift 0.187784782748486, one pixel 0.7950293816146707, missing 0.8172444322886728. After, missing ties accepted and one-pixel drift exceeds floor. No separating threshold. Stop before grading, integration or publication. Hook restored.

After scores in fixture order (accepted, shift failures, matte where applicable, missing detail). For 48/64 the separate missing score is diagnostic. Raw calibration rows give accepted and quarter shift.

    center 32x32 0.9841243858078517 [0.19731854537287116, 0.7699226263474502, 0.8244357915170575]
    edge 32x32 0.9547003718657666 [0.2369727316978046, 0.8294222353809759, 0.9547003718657666]
    masked 32x32 0.986276067579264 [0.5023221893347447, 0.7949695458106559, 0.7555555295859119, 0.8276064572765717]
    avatar48 48x48 0.9800307156211022 [0.2204779398053343, 0.8010986107201261] 0.8672089377705093
    avatar64 64x64 0.9840238519874709 [0.36461290443777217, 0.736093386629229] 0.9224302331522947
    icon 16x16 0.9871693250393052 [0.5867303043112069, 0.8944220200894523, 0.6129709165648083, 0.807201634795543]
    scene 160x90 0.8397263868577729 [0.5845399859775279, 0.8044620169399482, 0.7209425967424975]
    opaque 160x90 0.833256525253328 [0.5780701243730826, 0.7979921553355035, 0.714472735138053]
    avatar 32x32 0.9841243858078517 0.19731854537287116
    avatar 48x48 0.9800307156211022 0.2204779398053343
    avatar 64x64 0.9840238519874709 0.36461290443777217
    icon 16x16 0.9871693250393052 0.5867303043112069
    scene 160x90 0.833256525253328 0.5780701243730826

Open Images V7 CC-BY-2.0 per-image evidence in work/prod/sources.jsonl. Strips in work/framing_fill/portrait-{1..4}.png. Before SSIM in order 0.8490280597457737, 0.8966498654526786, 0.9574354555830549, 0.8911061387789271. After measurements follow.

    1 e780a9712fc54fd2 [231.35041122  84.44622345 257.47988892 396.06877441]
    face height 0.8517608051915322
    bbox (6, 0, 47, 48) ssim 0.8663559558262605
    2 d3c089a8999ef98d [224.76950912 161.94677181 347.24066162 447.85894775]
    face height 0.8514428664522933
    bbox (0, 0, 45, 48) ssim 0.9621770373196692
    3 2c6f4e582a3450f3 [346.61739349  66.75838623 394.96699219 555.94954834]
    face height 0.8500757619875288
    bbox (0, 0, 48, 48) ssim 0.9331884933283852
    4 10c405ea867ec356 [218.52567444 104.47689972 315.8423584  374.38275146]
    face height 0.8508698896928266
    bbox (7, 0, 45, 48) ssim 0.8217282932508838

## TASK-10 · ef0f506 · post-framing calibration

Pass, then failures in order one pixel, quarter roll, eye/mouth erase, boundary removal where a cutout exists. Minimum pass 0.9775796435205653 minus maximum failure 0.8901706384198981 = 0.08740900510066718. New avatar floor 0.8901706384198982. Other floors unchanged.

    32 center 0.9841243858078517 [0.7699226263474502, 0.19731854537287116, 0.7213686052249457]
    32 edge 0.9810786030197799 [0.8368741545319963, 0.22711879682074268, 0.7219326354071823]
    32 masked 0.9775796435205653 [0.8076374679419658, 0.4065392275963927, 0.6816633771084841, 0.7942097787155296]
    48 center 0.9800307156211022 [0.8010986107201261, 0.2204779398053343, 0.7985154292790565]
    48 edge 0.980240290295607 [0.8114792416065572, 0.2216729700552816, 0.7987250039535598]
    48 masked 0.9838885774505528 [0.843958613712096, 0.41424023645807684, 0.758651569724284, 0.7927136160962568]
    64 center 0.9840238519874709 [0.8490366572340092, 0.36461290443777217, 0.8745924826619773]
    64 edge 0.9842350515977062 [0.8791889940930546, 0.3650627159267332, 0.8636336251412967]
    64 masked 0.9882779478195287 [0.8901706384198981, 0.5180000923416438, 0.8451390115524366, 0.8164263039524183]

Portrait strips under work/framing_fill and work/theme_review2. Source IDs reference per-image Open Images attribution in work/prod/sources.jsonl. Fourth subject is a painted sculpture with a green coat, so a fifth portrait was included. Visible height 43–48 of 48. Unstyled PNGs byte identical on identical framing, deliberate crop changes separate. Mean Oklab distance over visible pixels from previous grade follows.

    1 e780a9712fc54fd2 [231.35041122  84.44622345 257.47988892 396.06877441]
    face height 0.5885122948203009
    bbox (10, 0, 38, 48) ssim 0.8296835214090693
    none changed 0 mean delta 0.0
    medieval changed 1012 mean delta 0.06840802879574955
    darkfantasy changed 1012 mean delta 0.08349989146277362
    2 d3c089a8999ef98d [224.76950912 161.94677181 347.24066162 447.85894775]
    face height 0.588513728980166
    bbox (3, 1, 45, 48) ssim 0.8912706834746718
    none changed 0 mean delta 0.0
    medieval changed 1314 mean delta 0.07130389240959938
    darkfantasy changed 1314 mean delta 0.060467263713784976
    3 2c6f4e582a3450f3 [346.61739349  66.75838623 394.96699219 555.94954834]
    face height 0.723892641067505
    bbox (10, 0, 38, 48) ssim 0.9877105724147859
    none changed 0 mean delta 0.0
    medieval changed 1171 mean delta 0.09836637534386132
    darkfantasy changed 1171 mean delta 0.07607792534292061
    4 10c405ea867ec356 [218.52567444 104.47689972 315.8423584  374.38275146]
    face height 0.588652124944723
    bbox (6, 0, 43, 48) ssim 0.8936899379956209
    none changed 0 mean delta 0.0
    medieval changed 1349 mean delta 0.04651473909704073
    darkfantasy changed 1349 mean delta 0.08260175683105286
    5 fe9dfa78b6fcc146 [201.24166546 283.71217575 300.93158569 361.03146973]
    face height 0.5879991363624797
    bbox (5, 2, 43, 45) ssim 0.968179964390247
    none changed 0 mean delta 0.0
    medieval changed 1131 mean delta 0.10309490173189446
    darkfantasy changed 1131 mean delta 0.02640857817644442

- TASK-10 | Calibration and palette checks passed. 191 pytest passed, 33 focused after final margin adjustment, Ruff, core/ML mypy and OpenAPI passed. Live 2+20 warm timings avatar/icon/scene 9481.14/34.32/1318.49 ms. Avatar and scene over budget. Repeat after integration. No publication.

- TASK-11 | CPU recipe verification | 195 pytest passed, then 21 affected tests passed after four-edge seam audit. Ruff, both mypy checks, OpenAPI and smoke preflight passed (66 unique sources, 42 train / 24 validation). Frozen DINO patch objective, base UNet LoRA, inverse IP-Adapter and two-stage offline forge. No GPU, weight staging, real generation, promotion or publication. STUDENT_PIN remains None. Recipe pins metadata-only on smoke. Deny known artifact digests and names, require exact local recipe hashes. No canonical artifact digest established for LPC, ConsiStory or StoryDiffusion. Real model and hardware checks remain pending.

## TASK-12 · integration evidence

Integrated c87c2a2 with feat/ui-wave2 4fee012 (includes d070e73 and 02cc9b0). The UI and retired avatar assets match the incoming tree exactly. AI_MEMORY retained both lanes including Antigravity B18/B19 and Codex A14–A16. Frozen api_contract.json matches ef0f506. Mock changes are limited to 64 swatch values. The UI reads the shared mock.

- 958c098 contains only six lines proposing a gallery interaction in web/.reticle/intent/index.json. A15 and 02cc9b0 retire that path. web/tests/studio.spec.ts explicitly checks that the obsolete choices are absent. Retained without replay.
- d602a41 is the nine-file TASK-03 partial. Comparing those nine paths to b11bec3 gives identical api/upload.py, removed duokhata-32.json and tests/test_engine.py. The other six paths are completed versions of palette validation, grading, projection, scene fitting, model routing and framing tests. b11bec3 is an ancestor of c87c2a2. TASK-08 and TASK-10 supersede the old framing. Retained without replay.

Merged checks on c87c2a2 + 4fee012. 195 pytest -W error in 140.52s. Ruff passed, mypy 14 core / 22 ML, OpenAPI OK. CPU preflight 66 unique sources, 42/24 split, remote manifests and metadata only. TypeScript, ESLint, production build, Vitest 30 and Playwright 3 passed. Graphify update once (1121 nodes, 2761 edges). Gitleaks history clean across 59 commits.

Isolated tests/api_smoke.py via loopback 18716, 2 warmups and 20 samples per preset. Health YuNet and cutout true, student false. Asset IDs and colors matched live tables and live matched mock. Server stopped. Measured latency exceeds the avatar and scene limits. No push.

| Preset | TASK-10 p95 ms | Merged p95 ms | Limit ms |
| --- | ---: | ---: | ---: |
| Avatar | 9481.14 | 8786.34 | 2500 |
| Icon | 34.32 | 22.66 | 60 |
| Scene | 1318.49 | 1263.84 | 600 |
CTO_SESSION_GUIDE.md external by design; AI_MEMORY.md authoritative.
