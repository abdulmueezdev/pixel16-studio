# Pixel16 Studio · execution map

Standalone 16-bit converter and avatar registration only. The ledger app is out of scope.

Read [memory](../../AI_MEMORY.md) and both Graphify outputs before source. [PRD](PRD.md) covers custom portrait, predefined ID without upload, and studio icons/banners. [Prerequisites](PREREQUISITES.md) and [task index](../tasks.json) govern execution.

- **Sandbox** · M0 → M1 → M2 → M3. One eligible Codex task per invocation. Python engine and FastAPI share the [frozen contract](../../contracts/api_contract.json).
- **UI host** · M4 starts immediately with [mocks](../../contracts/mock_responses.json). M3 + M4 → M5. Antigravity owns React/Vite/Tailwind, gallery and Reticle live proof.
- **ML host** · M3 → M6 independently of M5. Authorized offline Colab only. M5 + M6 → shared host M7. Codex reconciles host evidence. Ralph never executes M4–M7.

Preserve the [five art invariants](../../docs/SYSTEM_SPEC.md), accessibility, privacy, commercial allowlist and two-path registration. Keep v1 available if the student fails. No verification without actual gate evidence.
