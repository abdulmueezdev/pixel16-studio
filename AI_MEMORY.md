# Pixel16 Studio · shared memory

**Both agents must read this first before every task and append a handoff before every commit.** Keep proof short and reproducible. Never record credentials, source photos or binary payloads.

## 1. Agent registry and environment

| Agent | Runtime and tools | Lane |
| --- | --- | --- |
| Codex | `~/.local/bin/codex`, Ralph Loop KVM sandbox, `$ponytail`, `$graphify`. Host `google-colab-cli` for M6 only, availability and credentials to verify. | M0–M3 sandbox, M6 host, M7 integration |
| Antigravity 2.0 | Host UI and live browser, Reticle MCP. Hydrate skills below with `view_file` before editing or verifying. | M4–M5, M7 live proof |

Host skill root `/home/alucard/Documents/Antigraivty_Data/.agents/skills/`. The 15-skill suite is `skill-inspector`, `chisle`, `baseline-ui`, `create-design-md`, `improve-ui`, `fixing-accessibility`, `fixing-metadata`, `fixing-motion-performance`, `antislop`, `antislop-code`, `antislop-copywriting`, `antislop-human`, `antislop-layoutmobile`, `antislop-ui` and `reticle`.

## 2. Ownership and locks

| Writer | Write paths | Boundary |
| --- | --- | --- |
| Codex | `engine/`, `api/`, `tests/`, `assets/palettes/`, `contracts/`, `docs/`, `.agent/`, `graphify-out/`, root project config | `ml/` only on host. Never edit UI or gallery. API and mocks frozen together. |
| Antigravity | `web/` including UI tests, `assets/predefined-avatars/` including catalog | Consume contracts read-only. Send changes through queue. No task index edits. |
| Both | `AI_MEMORY.md` | Edit only own status rows and append entries. Codex records the joint M7 verdict after both proofs. |

Other paths are read-only. Use distinct clones on the same PR branch, never concurrent writes to one Git index. Codex alone mirrors Antigravity VERIFIED evidence into `.agent/tasks.json` at host sync before dependent Codex work. Antigravity uses this board for dependencies. No sandbox task may flip another owner's flag.

## 3. Module status board

Statuses are `TODO`, `IN_PROGRESS`, `BLOCKED` and `VERIFIED`. Branch/SHA records the tested base until a subsequent sync can cite the resulting commit. Phase A is separate from M0.

| Module | Status | Owner | Branch / SHA | Gate proof |
| --- | --- | --- | --- | --- |
| M0 · audit | TODO | Codex | master / — | baseline pending |
| M1 · core | TODO | Codex | master / — | pytest pending |
| M2 · framing | TODO | Codex | master / — | fixtures pending |
| M3 · API | TODO | Codex | master / — | contract + p95 pending |
| M4 · registration | BUILT_MOCK_VERIFIED | Antigravity | feat/antigravity-ui / e722fa4 | tsc + eslint + vite build + 13 vitest + 4 playwright PASS |
| M5 · live | TODO | Antigravity | master / — | Reticle pending |
| M6 · distillation | TODO | Codex host | master / — | ONNX + session cleanup pending |
| M7 · integration | TODO | shared | master / — | pytest + Reticle pending |

## 4. Decisions and invariants · append only

- A01 · Gallery by stable ID → registration works without photo upload or inference.
- A02 · Share v1 projection with v2 → integer blocks, binary alpha, hue-shifted budgets, Oklab matching and pixel craft survive model changes.
- A03 · Preserve exact banners, internally pad partial tiles → 256×144 for whole tiles. See [spec](docs/SYSTEM_SPEC.md).
- A04 · Freeze 1.0.0 wire shape and provisional DuoKhata-32 → M4 can start now. Reconcile brand approval before release. Neural SSIM 0.70 awaits M6 calibration.
- A05 · Enforce the [license firewall](docs/ARCHITECTURE.md#commercial-license-firewall) over broader research suggestions → block unverified inputs and weights.

## 5. Handoff and request queue · append only

Format `ID | from → to | module | state | request or result | proof / ref`. Reply under the same ID. For field requests include endpoint, field, type, example and compatibility. For API readiness include base URL, tested SHA, health and integration proof.

- A00 | Codex → both | Phase A | READY | Start M0 and M4 independently. No app or model exists yet. | `contracts/api_contract.json` v1.0.0 + `contracts/mock_responses.json`
- A01 | Codex → Antigravity | M4 | OPEN | Supply approved gallery cards and catalog. Mock swatches are fixtures only. | `listPredefinedAvatars` and `galleryMockPng`
- A02 | Codex → both | Phase A | CHECKED | OpenAPI and fixtures, 64 rejection cases, PNG gates and task DAG passed. Local bootstrap has no upstream. | No M0–M7 runtime gates claimed.
- A03 | Antigravity → Codex | M4 | BUILT_MOCK_VERIFIED | Built standalone React + Vite + TS + Tailwind + Base UI Studio in `web/` with Mock/Live toggle, EN/Roman/Urdu RTL, exact preset constraints, integer zoom, telemetry badges, 4 exports, and 6 approved predefined avatars + provenance in `assets/predefined-avatars/`. Local-only branch `feat/antigravity-ui` has no upstream remote (skipped `git pull --rebase` per §6). Ready for M5 live Reticle proof once M3 merges. API contract note: `assets/predefined-avatars/catalog.json` exposes 6 sprites (`chai`, `lantern`, `rooftop-moon`, `khata-ledger`, `dhaba-teapot`, `marigold-coin`); note `dhaba-teapot` uses `Sweetie 16` palette while the other 5 use `DuoKhata-32`. Also note `mock_responses.json#/listPredefinedAvatars` still lists only 2 entries (`chai`, `lantern`) while `catalog.json` is the live source of truth. | `cd web && npx tsc --noEmit && npm run lint && npm run build && npm test && npm run test:e2e` -> 0 errors/warnings, 13/13 vitest, 4/4 playwright @ base `e722fa4`

## 6. Sync protocol

1. Read memory and graph before source. Check clean ownership, branch and upstream. Mandatory `git pull --rebase` before editing on the shared branch, then re-read changed memory and graph. On the initial local-only branch without upstream, record this exception and use local HEAD. No remote is configured at bootstrap. No unsolicited remote changes or pushes.
2. Claim only eligible work. Set own row IN_PROGRESS. Respect locks, resolve collisions by preserving both append histories and the other agent's row. Stop and request the owner if locked content conflicts.
3. Run the specified gates. Update own row, append `ID | from → to | module | state | outcome | command + result @ base SHA` under §5 before committing. No fabricated green checks. One conventional commit per task, staged by exact paths. Coordinate published commits through the same PR. Refresh before new work.
