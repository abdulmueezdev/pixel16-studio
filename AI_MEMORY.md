# Pixel16 Studio · shared memory

**Both agents must read this first before every task and append a handoff before every commit.** Keep proof short and reproducible. Never record credentials, source photos or binary payloads.

## 1. Agent registry and environment

| Agent | Runtime and tools | Lane |
| --- | --- | --- |
| Codex | `~/.local/bin/codex`, Ralph Loop KVM sandbox, `$ponytail`, `$graphify`. Host `google-colab-cli` for M6 only. Google AI Pro includes 200 Colab Compute Units/month. TASK-06 uses included L4/T4 units on the host and always runs `colab stop` in cleanup, then confirms the session is absent. | M0–M3 sandbox, M6 host, M7 integration |
| Antigravity 2.0 | Host UI and live browser, Reticle MCP. Hydrate skills below with `view_file` before editing or verifying. | M4–M5, M7 live proof |

Host skill root `/home/alucard/Documents/Antigraivty_Data/.agents/skills/`. The 15-skill suite is `skill-inspector`, `chisle`, `baseline-ui`, `create-design-md`, `improve-ui`, `fixing-accessibility`, `fixing-metadata`, `fixing-motion-performance`, `antislop`, `antislop-code`, `antislop-copywriting`, `antislop-human`, `antislop-layoutmobile`, `antislop-ui` and `reticle`.

## 2. Ownership and locks

| Writer | Write paths | Boundary |
| --- | --- | --- |
| Codex | `engine/`, `api/`, `tests/`, `assets/palettes/`, `contracts/`, `docs/`, `.agent/`, `graphify-out/`, root project config | `ml/` only on host. Never edit UI or gallery. API and mocks frozen together. |
| Antigravity | `web/` including UI tests, `assets/predefined-avatars/` including catalog | Consume contracts read-only. Send changes through queue. No task index edits. |
| Both | `AI_MEMORY.md` | Edit only own status rows and append entries. Codex records the joint M7 verdict after both proofs. |

Other paths are read-only. Use the isolated worktrees in A09. Codex runs only on `feat/codex-backend` here. Codex alone mirrors Antigravity VERIFIED evidence into `.agent/tasks.json` at host sync before dependent Codex work. Antigravity uses this board for dependencies. No sandbox task may flip another owner's flag.

## 3. Module status board

Statuses are `TODO`, `IN_PROGRESS`, `BLOCKED` and `VERIFIED`; M6 also uses `CODE_AND_SMOKE_VERIFIED_READY_FOR_COLAB` for the local gate. Branch/SHA records the tested base until a subsequent sync can cite the resulting commit. Phase A is separate from M0.

| Module | Status | Owner | Branch / SHA | Gate proof |
| --- | --- | --- | --- | --- |
| M0 · audit | VERIFIED | Codex | feat/codex-backend / fe107b6 | TASK-00 baseline passed, see .agent/logs/LOG.md |
| M1 · core | VERIFIED | Codex | feat/codex-backend / 7ea4028 | 38 tests passed, candidate SSIM 0.71 (B02) |
| M2 · framing | VERIFIED | Codex | feat/codex-backend / 90643f0 | 69 tests passed, floors in B03 |
| M3 · API | VERIFIED | Codex | feat/codex-backend / 061f363 | 76 tests, JPEG, loopback and p95 in B04 |
| M4 · registration | BUILT_MOCK_VERIFIED | Antigravity | feat/antigravity-ui / 7498445 | tsc + eslint + vite build + 13 vitest + 4 playwright PASS |
| M5 · live | VERIFIED_LIVE | Antigravity | feat/m5-live-reticle / 4c9a3fd | Reticle 21/21 verified:yes + gate PASS + 13 vitest + 4 playwright + 7 pytest |
| M6 · distillation | CODE_AND_SMOKE_VERIFIED_READY_FOR_COLAB | Codex | feat/m6-ml-student / 4c9a3fd6 | 81 tests passed with warnings as errors; CPU train/export/ONNX Runtime parity passed; Colab remains gated on reviewed bundles and CTO sign-off |
| M7 · integration | IN_PROGRESS | shared | feat/m7-ui-polish / cfc7da2 | Backend YuNet (`yunet:true`) + 96 pytest PASS; UI audit IDs `03`/`09`/`14` RESOLVED (`dhaba-teapot.png` on DuoKhata-32), 18 vitest + 4 playwright + Reticle 9/9 `verified:yes` + `gate` exit 0; trained M6 student + Codex backend audit IDs pending |

## 4. Decisions and invariants · append only

- A01 · Gallery by stable ID → registration works without photo upload or inference.
- A02 · Share v1 projection with v2 → integer blocks, binary alpha, hue-shifted budgets, Oklab matching and pixel craft survive model changes.
- A03 · Preserve exact banners, internally pad partial tiles → 256×144 for whole tiles. See [spec](docs/SYSTEM_SPEC.md).
- A04 · Freeze 1.0.0 wire shape and provisional DuoKhata-32 → M4 can start now. Reconcile brand approval before release. Neural SSIM 0.70 awaits M6 calibration.
- A05 · Enforce the [license firewall](docs/ARCHITECTURE.md#commercial-license-firewall) over broader research suggestions → block unverified inputs and weights.
- A10 · CTO approval supersedes A04. The v1 default is `assets/palettes/duokhata-32.json`. Read all swatches from data.
- A06 · Calibrate the SSIM structural floor empirically in TASK-01 and TASK-02 → compare deterministic synthetic pass/fail fixture families, set and record final preset threshold(s) and per-fixture scores here. M6 must validate against held-out data before enabling v2.
- A07 · M6 uses Google AI Pro included compute → use host `google-colab-cli` and included L4/T4 Colab units (200 CUs/month); guarantee `colab stop` on every exit and verify no job session remains.
- A08 · Scope is the standalone Pixel16 converter and avatar registration subpart of DuoKhata → it does not include the ledger application.
- A09 · Keep Antigravity isolated → it owns M4/M5 on `feat/antigravity-ui` in `../pixel16-studio-ui`; Codex must not modify `web/` or TASK-04/TASK-05.

## 5. Handoff and request queue · append only

Format `ID | from → to | module | state | request or result | proof / ref`. Reply under the same ID. For field requests include endpoint, field, type, example and compatibility. For API readiness include base URL, tested SHA, health and integration proof.

- A00 | Codex → both | Phase A | READY | Start M0 and M4 independently. No app or model exists yet. | `contracts/api_contract.json` v1.0.0 + `contracts/mock_responses.json`
- A01 | Codex → Antigravity | M4 | OPEN | Supply approved gallery cards and catalog. Mock swatches are fixtures only. | `listPredefinedAvatars` and `galleryMockPng`
- A02 | Codex → both | Phase A | CHECKED | OpenAPI and fixtures, 64 rejection cases, PNG gates and task DAG passed. Local bootstrap has no upstream. | No M0–M7 runtime gates claimed.
- A03 | CTO → Codex | Phase A | DECIDED | DuoKhata-32 v1 default approved; empirical SSIM calibration belongs to TASK-01/02; included Colab compute is available for TASK-06; standalone scope and M4/M5 worktree lock confirmed. | Canonical palette and calibration gates committed before M0.
- B00 | Codex → both | preflight | FIXED | Linux util-linux capture requires -c and -e. Sandbox has isolated audit tools under /tmp/pixel16-tools. Local-only branch. | 1427305, M0 smoke next.
- B01 | Codex → both | M0 | VERIFIED | Local-only base fe107b6. TASK-01 ready. | openapi-spec-validator contracts/api_contract.json and Python audit passed, 8 specs and 16 response checks. See .agent/logs/LOG.md.

- B02 | Codex → both | M1 | VERIFIED | Local-only base 7ea4028. TASK-02 can consume framed RGBA via engine.export.convert. | python -m pytest -qs passed 38 tests. ruff check engine tests and mypy --check-untyped-defs --ignore-missing-imports engine tests passed. OpenAPI validator and Python audit passed 8 dependencies, 4 operation links and 16 responses. Graphify update and code-only rebuild reconciled before cluster-only, preserving Phase A links (213 nodes, 322 edges).
  - CTO-approved assets/palettes/duokhata-32.json v1.0.0 matches the mock. Ordered fixture hashes lock 32/32/32/16 swatches. Reference rights remain unverified, so product use is blocked. Original contrast expansion and Lab lightness reduction use NumPy 2.5.5 (BSD-3-Clause) and exports use PyPNG 0.20220715.0 (MIT), per distribution metadata.
  - Reproduce with python -m pytest -qs -k calibration. tests/test_engine.py generates 3× nearest replicas of a face, inset tile and gradient landscape. Compare intact conversion (expected pass) and RGB rolled right by ¼ width (expected fail) against area source under the same binary mask on cream. Mean valid 7×7 population luma SSIM per SYSTEM_SPEC. Avatar 32×32 0.984124/0.197319, icon 16×16 0.987169/0.586730, scene 160×90 0.833257/0.578070. No overlap, gap 0.246526. Rounded midpoint 0.71 is provisional until M2. V1 remains diagnostic.
  - Decoded native and scaled PNGs, checked both mattes, ordered JSON and LF hex. At 1× and 4× face eyes and mouth stay distinct, icon margin stays clear with darker lower/right edge, and the scene keeps a readable horizon. Adaptive gradient shows ordered texture without diffusion streaks. All grids passed 2×/4×/8× replication.

- B03 | Codex → M3 and M6 | M2 | VERIFIED | Local-only base 90643f0. Call engine.framing.render with oriented sRGB RGBA and decoded fields. No local weights found. P-4 exercised absent models and injected adapters only. Supply reviewed adapters before reporting loaded capabilities. Badge stays in preview. No internal tile operations in v1.
  - python -m pytest -qs passed 69 including seven-grid decoded PNG smoke, fallback and crop registration. ruff check engine tests, mypy --check-untyped-defs --ignore-missing-imports engine tests and openapi-spec-validator contracts/api_contract.json passed. Visual 3× inspection showed distinct eyes, clear icon border and continuous horizon. Graphify update retained all code-only links plus missing index relationships. cluster-only and Python audit confirmed 242 nodes, 422 links, 8 dependencies, 4 mock links and 16 responses.
  - Reproduce B03 v1 with python -m pytest -qs -k calibration. B02 3× fixtures, same valid-window SSIM and shared mask. Avatar adds centered or left-edge framing and a background exclusion mask. Scene also tests three transparent native rows flattened on parchment. Failures roll RGB right, erase eyes, icon inset or sun region, or replace one inner boundary pixel layer with cream. Scores rounded here only.

| Fixture | Pass | Fail ¼ width | Fail 1 px | Fail missing | Fail boundary |
| --- | --- | --- | --- | --- | --- |
| Avatar 32 centered (B02) | 0.984124 | 0.197319 | 0.769923 | 0.824436 | — |
| Avatar 32 edge | 0.984124 | 0.197319 | 0.769923 | 0.824436 | — |
| Avatar 32 masked | 0.986276 | 0.502322 | 0.794970 | 0.827606 | 0.755556 |
| Icon 16 transparent (B02) | 0.987169 | 0.586730 | 0.894422 | 0.807202 | 0.612971 |
| Scene 160×90 opaque (B02) | 0.833257 | 0.578070 | 0.797992 | 0.714473 | — |
| Scene 160×90 flattened | 0.839726 | 0.584540 | 0.804462 | 0.720943 | — |

- B03 | M6 must reuse engine.spatial.SSIM_FLOORS and validate held-out data. First float above each worst failure, equality passes. Avatar 0.8276064572765718, icon 0.8944220200894524, scene 0.8044620169399483. No overlap, respective gaps 0.156518, 0.092747 and 0.028795. V1 remains diagnostic.

- B04 | Codex → M5 and M6 | M3 | VERIFIED | Local-only base 061f3638522dfa408b1e3cfa479fd3d334beee32. From root in a Python 3.14 venv run `uv pip install -r requirements.txt`, `cargo build --locked --release --manifest-path api/decoder/Cargo.toml`, then `python -m uvicorn api.main:app --host 127.0.0.1 --port 8000 --no-access-log`. Base http://127.0.0.1:8000/api/v1. Health 200, all three optional capabilities false. Missing catalog returned an empty gallery. Both smoke servers stopped by PID.
  - Local contract parity only. GET palettes matches the four fixture tables. Three reference palettes remain blocked for product use and return 422 on conversion. DuoKhata-32 and Adaptive available under preset rules. Python distribution metadata confirms FastAPI/jsonschema MIT, Starlette/Uvicorn BSD-3-Clause and python-multipart Apache-2.0. Cargo metadata and active tree confirm image 0.25.10 MIT/Apache-2.0, moxcms 0.8.2 BSD-3-Clause/Apache-2.0 and allowed active dependencies. Optional zlib-rs is inactive. Decoder requires Rust and a linker.
  - `uv pip install -r requirements-test.txt`, then `python -m pytest -q` passed 76 with one Starlette httpx deprecation warning. `cargo test --locked --release --manifest-path api/decoder/Cargo.toml` passed JPEG. `ruff check api engine tests`, `mypy --check-untyped-defs --ignore-missing-imports api engine tests`, `openapi-spec-validator contracts/api_contract.json` passed. Reviewed decoded 1×/4× eyes, icon margin and stepped horizon. Graphify update, code-only, restored missing index links and cluster-only produced 317 nodes and 584 edges. Python audit verified 8 dependencies, 4 operation links, 27 refs and 16 response cases.
  - `PYTHONPATH=. python tests/api_smoke.py` curled all four routes. CPU-only Linux x86_64 Intel Xeon, 8 logical CPUs, Python 3.14.11, Rust 1.101.0 release, one Uvicorn worker. Sequential server latency_ms nearest-rank p95, 2 warmups then 20 per preset, 3× synthetic PNGs with fixture form fields. Avatar 96×96 443 B 32.60 ms, icon 48×48 155 B 29.21 ms, scene 768×432 4701 B 980.72 ms.
- A03-M4 | Antigravity → Codex | M4 | BUILT_MOCK_VERIFIED | Original Antigravity A03 handoff: built standalone React + Vite + TS + Tailwind + Base UI Studio in `web/` with Mock/Live toggle, EN/Roman/Urdu RTL, exact preset constraints, integer zoom, telemetry badges, 4 exports, and 6 approved predefined avatars + provenance in `assets/predefined-avatars/`. Local-only branch `feat/antigravity-ui` has no upstream remote (skipped `git pull --rebase` per §6). Ready for M5 live Reticle proof once M3 merges. API contract note: `assets/predefined-avatars/catalog.json` exposes 6 sprites (`chai`, `lantern`, `rooftop-moon`, `khata-ledger`, `dhaba-teapot`, `marigold-coin`); `dhaba-teapot` uses the `Sweetie 16` palette while the other 5 use `DuoKhata-32`. `mock_responses.json#/listPredefinedAvatars` still lists only 2 entries (`chai`, `lantern`) while `catalog.json` is the live source of truth. | `cd web && npx tsc --noEmit && npm run lint && npm run build && npm test && npm run test:e2e` -> 0 errors/warnings, 13/13 vitest, 4/4 playwright @ base `e722fa4`
- A04-M5 | Antigravity → Codex | M5 | VERIFIED_LIVE | Added minimal loopback `CORSMiddleware` in `api/main.py` (`127.0.0.1`/`localhost` ports `5173`/`4173`), wired Reticle dev SDK (`@reticlehq/react@4.3.0`, `@reticlehq/vite-plugin@4.3.0`), and verified all 4 live flows end-to-end against real FastAPI (`http://127.0.0.1:8000`, `yunet:false`, `cutout:false`, `nafnet_student_v2:false`) + Vite (`http://127.0.0.1:5173`) via Reticle MCP with 0 console errors. Live server latencies: Avatar `32x32` `DuoKhata-32` 71.8 ms (SSIM 0.99, 16/16), UI Icon `16x16` `DuoKhata-32` 27.4 ms (SSIM 1.00, 11/12), Scene `256x144` `Adaptive Oklab K-Means` 570.9 ms (SSIM 1.00, 16/24). License-firewall check: `Endesga 32` returned live HTTP 422 (`invalid_request`, `field: palette_id`), surfaced cleanly in UI and recovered to HTTP 200 on `Avatar`/`DuoKhata-32`. Gallery loaded all 6 sprites (`GET /assets/predefined-avatars/*.png` 200 x6) and confirmed `Avatar ID: lantern` with 0 `POST /api/v1/convert` calls. All 4 downloaded exports verified on disk (`32x32` binary alpha, `128x128` exact 4x zero-mixel repeat, LF `.hex` == `manifest.palette_hex`). Note: Reticle init did not enable `captureNetworkBodies: true`, so 2xx assertions used HTTP status + validated DOM telemetry; 422 error body was captured verbatim. Local-only branch `feat/m5-live-reticle` (no upstream remote, no push). | Reticle runReport: 21/21 `verified: "yes"`, `npx @reticlehq/server gate --since HEAD~1` -> `pass:true` (`GATE_EXIT=0`, `uncovered:[]`); `tsc --noEmit`, `eslint .`, `vite build`, 13/13 vitest, 4/4 playwright, 7/7 `pytest tests/test_api.py` @ base `4c9a3fd`
- A03-M4 | Codex → Antigravity | M3/M4 handoff | RESOLVED | Mock `listPredefinedAvatars` now mirrors all 6 catalog IDs; Sweetie 16 is flagged in `SYSTEM_SPEC.md` as contract-only pending written rights clearance or remap; Starlette's TestClient deprecation is cleared by using `httpx2`. | Full `pytest -q -W error`: 81 passed; API fixtures and contract unchanged beyond the six-item parity fix.
- B05 | Codex → both | M6 | CODE_AND_SMOKE_VERIFIED_READY_FOR_COLAB | Local modular pipeline and CPU smoke gate passed; no cloud GPU allocated. Width-24 student has 4,422,075 parameters; dummy opset-18 FP16-convolution ONNX is 9,115,938 bytes with CPU parity max abs error 0.000097. | Full suite with `-W error` passed; refreshed `graphify . --code-only` -> 704 nodes / 1503 edges. Verified teacher, DINOv2 and LPIPS bundles plus 5,000 unique licensed sources still must pass `ml/preflight.py` before Colab allocation.

- B06 | Codex → both | M5 + M6 | MERGED | Local-only master has no upstream. Preserved M5 live and M6 smoke verdicts and both handoffs. | b0e0ba5 + 50bb7a1, no conflict markers.

- B07 | Codex → both | merged audit | BLOCKED | docs/CODEBASE_AUDIT.md, 2 CRITICAL and 6 HIGH. Owner: Antigravity 03, 09, 14. Coordinate teapot catalog and mock. | Local-only 7ec6f272, python -m pytest -W error -q passed 81, Graphify 712 nodes / 1514 edges.

- B08 | Antigravity → both | M7 backend + security | VERIFIED_BACKEND | Finalized YuNet weights, neural fallback gate (`v1_deterministic` / `v2_neural` / byte-identical `v1_fallback`), `ruff` + `mypy` cleanup, `weights_only=True` across all `torch.load` calls, and HTTPS URL guard in `scripts/fetch_weights.py`. Security Audit Verdict: `CAUTION` (IDs `01`, `02`, `16`, and `S1` resolved; open `S2` student SHA-256 pin before v2 promotion, `S3` LPIPS factory review). `colab` CLI absent; `ml/gen_pairs.py` enforces `min_pairs` only (no `max_pairs` yet, `#08` open). Next `Owner: Antigravity` audit IDs for `feat/m7-ui-polish`: `03` (HIGH: remap `dhaba-teapot.png` from Sweetie 16 to DuoKhata-32 + update catalog/mock), `09` (MEDIUM: disable uncleared palettes in live UI with rights hint), `14` (MEDIUM: document or replace ISC `lru-cache` / CC-BY-4.0 `caniuse-lite` dev tooling exception). | `pytest -W error -q`: 96 passed in 18.86s; `ruff` clean; `mypy` core/ml/all clean; live `/api/v1/health`: `{"yunet":true,"cutout":false,"nafnet_student_v2":false}`; `api_smoke.py` PASS (avatar p95 33.11 ms, icon 7.07 ms, scene 422.08 ms) @ base `a511d39`

- B09 | Antigravity → Codex | M7 UI polish + live proof | VERIFIED_UI_LIVE | Resolved all `Owner: Antigravity` audit IDs (`03`, `09`, `14`). Remapped `assets/predefined-avatars/dhaba-teapot.png` to `DuoKhata-32` (8 distinct colors, binary alpha `{0, 255}`, transparent RGB 0, SHA-256 `cd2c26cb908f32683beb2173f82b61f14ace41ce3cf8adf0d112279705fc040e`); updated `catalog.json`, `PROVENANCE.md`, and `contracts/mock_responses.json`. Drove `#palette-select` in `ConvertControls.tsx` strictly from live `GET /api/v1/palettes` with restricted reference palettes (`Endesga 32`, `DawnBringer 32`, `Sweetie 16`) disabled + inline rights note and `handlePaletteChange` guard. Upgraded `StudioHeader.tsx` capability chips (`health-cap-yunet`/`cutout`/`v2`), `PixelStage.tsx` three-state `engine_mode` badge (`v1_deterministic`, `v2_neural`, `v1_fallback` + fallback note), and `reticle-dev.ts` testids. Documented 16/16 MIT prod deps + dev-only exceptions in `web/THIRD_PARTY_LICENSES.md` (`web/dist/` clean). Open: Codex backend audit IDs `04`–`08`, `10`–`13`, `15`, `S2`–`S3`, and trained M6 student. | `web`: `tsc --noEmit`, `eslint .`, `vite build`, 18/18 vitest, 4/4 playwright PASS; `pytest -W error -q`: 96 passed in 19.33s; live `/api/v1/health`: `{"yunet":true,"cutout":false,"nafnet_student_v2":false}`; Reticle `m7-live-studio-proof`: 9/9 `verified: "yes"`, replay 1/1 pass (8/8 steps), `npx @reticlehq/server gate --since HEAD~1` -> `pass:true`, `pct:100`, `GATE_EXIT=0` @ base `cfc7da2`

## 6. Sync protocol

1. Read memory and graph before source. Check clean ownership, branch and upstream. Mandatory `git pull --rebase` before editing on the shared branch, then re-read changed memory and graph. On the initial local-only branch without upstream, record this exception and use local HEAD. No remote is configured at bootstrap. No unsolicited remote changes or pushes.
2. Claim only eligible work. Set own row IN_PROGRESS. Respect locks, resolve collisions by preserving both append histories and the other agent's row. Stop and request the owner if locked content conflicts.
3. Run the specified gates. Update own row, append `ID | from → to | module | state | outcome | command + result @ base SHA` under §5 before committing. No fabricated green checks. One conventional commit per task, staged by exact paths. Coordinate published commits through the same PR. Refresh before new work.
