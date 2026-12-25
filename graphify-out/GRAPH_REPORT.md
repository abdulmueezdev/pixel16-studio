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
- 242 nodes · 422 edges · 9 communities
- Extraction: 99% EXTRACTED · 1% INFERRED · 0% AMBIGUOUS · INFERRED: 5 edges (avg confidence: 0.87)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `90643f02`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- test_engine.py
- Baseline and scaffold
- Deterministic projection
- TASK-01.json
- numpy
- Registration and Studio
- TASK-03.json · M3
- Colab distillation
- TASK-05.json · M5

## God Nodes (most connected - your core abstractions)
1. `convert()` - 20 edges
2. `TASK-03.json · M3` - 20 edges
3. `TASK-04.json · M4` - 19 edges
4. `TASK-05.json · M5` - 19 edges
5. `TASK-07.json · M7` - 18 edges
6. `fixture()` - 13 edges
7. `test_framed_calibration()` - 13 edges
8. `prepare()` - 12 edges
9. `ssim()` - 11 edges
10. `collapse()` - 11 edges

## Surprising Connections (you probably didn't know these)
- `test_recovery()` --uses--> `CutoutUnavailable`  [INFERRED]
  tests/test_framing.py → engine/framing.py
- `test_framed_calibration()` --calls--> `Models`  [EXTRACTED]
  tests/test_framing.py → engine/framing.py
- `test_tables()` --calls--> `convert()`  [EXTRACTED]
  tests/test_engine.py → engine/export.py
- `test_corruption()` --calls--> `verify()`  [EXTRACTED]
  tests/test_engine.py → engine/export.py
- `measure()` --calls--> `ssim()`  [EXTRACTED]
  tests/test_framing.py → engine/spatial.py

## Import Cycles
- None detected.

## Communities (9 total, 0 thin omitted)

### Community 0 - "test_engine.py"
Cohesion: 0.18
Nodes (18): convert(), hex_file(), verify(), ssim(), decode(), fixture(), options(), test_adaptive() (+10 more)

### Community 1 - "Baseline and scaffold"
Cohesion: 0.10
Nodes (27): Pixel16 API v1.0.0, POST /api/v1/convert · convert, GET /api/v1/health · health, GET /api/v1/palettes · listPalettes, GET /api/v1/avatars/predefined · listPredefinedAvatars, Avatar schema, Conversion schema, ConvertRequest schema (+19 more)

### Community 2 - "Deterministic projection"
Cohesion: 0.12
Nodes (14): adaptive(), brand(), linear(), nearest(), oklab(), project(), srgb(), encode() (+6 more)

### Community 3 - "TASK-01.json"
Cohesion: 0.06
Nodes (32): GSD task index, acceptanceCriteria, category, dependencies, description, estimatedComplexity, execution, flows (+24 more)

### Community 4 - "numpy"
Cohesion: 0.17
Nodes (14): _contain(), _cutout(), CutoutUnavailable, Models, _portrait(), prepare(), render(), _resize() (+6 more)

### Community 5 - "Registration and Studio"
Cohesion: 0.12
Nodes (15): acceptanceCriteria, category, dependencies, description, estimatedComplexity, execution, flows, id (+7 more)

### Community 6 - "TASK-03.json · M3"
Cohesion: 0.06
Nodes (31): TASK-03.json · M3, acceptanceCriteria, TASK-03 category · integration, dependencies, description, estimatedComplexity, TASK-03 execution · sandbox, flows (+23 more)

### Community 7 - "Colab distillation"
Cohesion: 0.12
Nodes (16): TASK-04.json · M4, acceptanceCriteria, TASK-04 category · feature, dependencies, description, estimatedComplexity, TASK-04 execution · host_only, flows (+8 more)

### Community 8 - "TASK-05.json · M5"
Cohesion: 0.06
Nodes (32): TASK-05.json · M5, acceptanceCriteria, TASK-05 category · e2e, dependencies, description, estimatedComplexity, TASK-05 execution · host_only, flows (+24 more)

## Knowledge Gaps
- **6 isolated node(s):** `ConvertRequest schema`, `Health schema`, `LockedId schema`, `Png schema`, `Telemetry schema` (+1 more)
  These have ≤1 connection - possible missing edges. (Counts symbols only; 154 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `GSD task index` connect `TASK-01.json` to `TASK-05.json · M5`, `Registration and Studio`, `TASK-03.json · M3`, `Colab distillation`?**
  _High betweenness centrality (0.161) - this node is a cross-community bridge._
- **What connects `ConvertRequest schema`, `Health schema`, `LockedId schema` to the rest of the system?**
  _6 weakly-connected nodes found - possible missing edges._
- **Should `Baseline and scaffold` be split into smaller, more focused modules?**
  _Cohesion score 0.09686609686609686 - nodes in this community are weakly interconnected._
- **Why does `TASK-03.json · M3` connect `TASK-03.json · M3` to `TASK-05.json · M5`, `Baseline and scaffold`, `TASK-01.json`, `Registration and Studio`?**
  _High betweenness centrality (0.113) - this node is a cross-community bridge._
- **Should `Deterministic projection` be split into smaller, more focused modules?**
  _Cohesion score 0.11764705882352941 - nodes in this community are weakly interconnected._
- **Why does `TASK-04.json · M4` connect `Colab distillation` to `TASK-05.json · M5`, `Baseline and scaffold`, `TASK-01.json`?**
  _High betweenness centrality (0.110) - this node is a cross-community bridge._
- **Should `TASK-01.json` be split into smaller, more focused modules?**
  _Cohesion score 0.06060606060606061 - nodes in this community are weakly interconnected._