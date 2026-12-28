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
