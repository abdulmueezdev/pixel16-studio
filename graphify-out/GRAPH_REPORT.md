# Graph Report - pixel16-studio  (2026-12-25)

## Phase A reading guide

- Start with [AI_MEMORY.md](../AI_MEMORY.md) and the [task index](../.agent/tasks.json). M0 and M4 are independent. M5 needs M3 and M4. M7 needs M5 and M6.
- [OpenAPI](../contracts/api_contract.json) and [mock payloads](../contracts/mock_responses.json) share operation IDs. Read the [blueprint](../docs/ARCHITECTURE.md) and [preset rules](../docs/SYSTEM_SPEC.md) for behavior.
- Code-only scope covers project JSON, the projection engine and its Python tests. Local runner libraries, skill bundles and Markdown are outside this extract.
- Graphify parsed task keys. A structural pass follows specFilePath, dependencies, explicit file references, OpenAPI paths, schema references and exact operation ID matches in the fixture file. These are data relationships, not runtime calls. Check original dependencies for direction.
- Plain code-only refreshes may omit these JSON links. Recheck the index and contracts against source before committing a refresh.

## Corpus Check
- cluster-only mode — file stats not available

## Summary
- 213 nodes · 322 edges · 11 communities
- Extraction: 100% EXTRACTED · 0% INFERRED · 0% AMBIGUOUS · INFERRED: 1 edges (avg confidence: 0.85)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `7ea4028b`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- test_engine.py
- Baseline and scaffold
- Deterministic projection
- Framing and presets
- FastAPI integration
- Registration and Studio
- Live Reticle verification
- Colab distillation
- Student recovery
- TASK-06.json
- TASK-07.json · M7

## God Nodes (most connected - your core abstractions)
1. `TASK-03.json · M3` - 20 edges
2. `TASK-04.json · M4` - 19 edges
3. `TASK-05.json · M5` - 19 edges
4. `TASK-07.json · M7` - 18 edges
5. `convert()` - 16 edges
6. `project()` - 10 edges
7. `test_exports()` - 9 edges
8. `collapse()` - 9 edges
9. `verify()` - 8 edges
10. `ssim()` - 8 edges

## Surprising Connections (you probably didn't know these)
- `test_corruption()` --calls--> `verify()`  [EXTRACTED]
  tests/test_engine.py → engine/export.py
- `fixture()` --calls--> `brand()`  [EXTRACTED]
  tests/test_engine.py → engine/color.py
- `test_exports()` --calls--> `brand()`  [EXTRACTED]
  tests/test_engine.py → engine/color.py
- `test_tables()` --calls--> `brand()`  [EXTRACTED]
  tests/test_engine.py → engine/color.py
- `TASK-03.json · M3` --references--> `Pixel16 API v1.0.0`  [EXTRACTED]
  .agent/tasks/TASK-03.json → contracts/api_contract.json

## Import Cycles
- None detected.

## Communities (11 total, 0 thin omitted)

### Community 0 - "test_engine.py"
Cohesion: 0.13
Nodes (19): convert(), encode(), hex_file(), verify(), area(), collapse(), ssim(), decode() (+11 more)

### Community 1 - "Baseline and scaffold"
Cohesion: 0.10
Nodes (27): Pixel16 API v1.0.0, POST /api/v1/convert · convert, GET /api/v1/health · health, GET /api/v1/palettes · listPalettes, GET /api/v1/avatars/predefined · listPredefinedAvatars, Avatar schema, Conversion schema, ConvertRequest schema (+19 more)

### Community 2 - "Deterministic projection"
Cohesion: 0.22
Nodes (9): adaptive(), brand(), linear(), nearest(), oklab(), project(), srgb(), test_bayer() (+1 more)

### Community 3 - "Framing and presets"
Cohesion: 0.12
Nodes (16): GSD task index, acceptanceCriteria, category, dependencies, description, estimatedComplexity, execution, flows (+8 more)

### Community 4 - "FastAPI integration"
Cohesion: 0.12
Nodes (16): acceptanceCriteria, category, dependencies, description, estimatedComplexity, execution, flows, id (+8 more)

### Community 5 - "Registration and Studio"
Cohesion: 0.12
Nodes (15): acceptanceCriteria, category, dependencies, description, estimatedComplexity, execution, flows, id (+7 more)

### Community 6 - "Live Reticle verification"
Cohesion: 0.12
Nodes (16): TASK-03.json · M3, acceptanceCriteria, TASK-03 category · integration, dependencies, description, estimatedComplexity, TASK-03 execution · sandbox, flows (+8 more)

### Community 7 - "Colab distillation"
Cohesion: 0.12
Nodes (16): TASK-04.json · M4, acceptanceCriteria, TASK-04 category · feature, dependencies, description, estimatedComplexity, TASK-04 execution · host_only, flows (+8 more)

### Community 8 - "Student recovery"
Cohesion: 0.12
Nodes (16): TASK-05.json · M5, acceptanceCriteria, TASK-05 category · e2e, dependencies, description, estimatedComplexity, TASK-05 execution · host_only, flows (+8 more)

### Community 9 - "TASK-06.json"
Cohesion: 0.12
Nodes (15): acceptanceCriteria, category, dependencies, description, estimatedComplexity, execution, flows, id (+7 more)

### Community 10 - "TASK-07.json · M7"
Cohesion: 0.12
Nodes (16): TASK-07.json · M7, acceptanceCriteria, TASK-07 category · assembly, dependencies, description, estimatedComplexity, TASK-07 execution · host_only, flows (+8 more)

## Knowledge Gaps
- **6 isolated node(s):** `ConvertRequest schema`, `Health schema`, `LockedId schema`, `Png schema`, `Telemetry schema` (+1 more)
  These have ≤1 connection - possible missing edges. (Counts symbols only; 147 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `GSD task index` connect `Framing and presets` to `FastAPI integration`, `Registration and Studio`, `Live Reticle verification`, `Colab distillation`, `Student recovery`, `TASK-06.json`, `TASK-07.json · M7`?**
  _High betweenness centrality (0.209) - this node is a cross-community bridge._
- **What connects `ConvertRequest schema`, `Health schema`, `LockedId schema` to the rest of the system?**
  _6 weakly-connected nodes found - possible missing edges._
- **Should `test_engine.py` be split into smaller, more focused modules?**
  _Cohesion score 0.13363363363363365 - nodes in this community are weakly interconnected._
- **Why does `TASK-03.json · M3` connect `Live Reticle verification` to `Baseline and scaffold`, `Framing and presets`, `Registration and Studio`, `Student recovery`, `TASK-06.json`?**
  _High betweenness centrality (0.147) - this node is a cross-community bridge._
- **Should `Baseline and scaffold` be split into smaller, more focused modules?**
  _Cohesion score 0.09686609686609686 - nodes in this community are weakly interconnected._
- **Why does `TASK-04.json · M4` connect `Colab distillation` to `Student recovery`, `Baseline and scaffold`, `Framing and presets`?**
  _High betweenness centrality (0.142) - this node is a cross-community bridge._
- **Should `Framing and presets` be split into smaller, more focused modules?**
  _Cohesion score 0.11764705882352941 - nodes in this community are weakly interconnected._