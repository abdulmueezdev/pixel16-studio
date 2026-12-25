# Graph Report - pixel16-studio  (2026-12-25)

## Phase A reading guide

- Start with [AI_MEMORY.md](../AI_MEMORY.md) and the [task index](../.agent/tasks.json). M0 and M4 are independent. M5 needs M3 and M4. M7 needs M5 and M6.
- [OpenAPI](../contracts/api_contract.json) and [mock payloads](../contracts/mock_responses.json) share operation IDs. Read the [blueprint](../docs/ARCHITECTURE.md) and [preset rules](../docs/SYSTEM_SPEC.md) for behavior.
- Code-only scope covers project JSON, the projection engine, local API, decoder and tests. Local runner libraries, skill bundles and Markdown are outside this extract.
- Graphify parsed task keys. A structural pass follows specFilePath, dependencies, explicit file references, OpenAPI paths, schema references and exact operation ID matches in the fixture file. These are data relationships, not runtime calls. Check original dependencies for direction.
- Plain code-only refreshes may omit these JSON links. Recheck the index and contracts against source before committing a refresh.

## Corpus Check
- cluster-only mode — file stats not available

## Summary
- 317 nodes · 584 edges · 13 communities (11 shown, 2 thin omitted)
- Extraction: 98% EXTRACTED · 2% INFERRED · 0% AMBIGUOUS · INFERRED: 9 edges (avg confidence: 0.87)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `061f3638`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- test_engine.py
- Baseline and scaffold
- test_engine.py
- TASK-01.json
- numpy
- TASK-03.json · M3
- TASK-06.json
- main.rs
- TASK-02.json
- TASK-00.json
- test_api.py
- pixel16-decode
- color.py

## God Nodes (most connected - your core abstractions)
1. `convert()` - 20 edges
2. `TASK-03.json · M3` - 20 edges
3. `TASK-04.json · M4` - 19 edges
4. `TASK-05.json · M5` - 19 edges
5. `TASK-07.json · M7` - 18 edges
6. `fixture()` - 16 edges
7. `Failure` - 14 edges
8. `test_framed_calibration()` - 13 edges
9. `prepare()` - 12 edges
10. `collapse()` - 11 edges

## Surprising Connections (you probably didn't know these)
- `process()` --indirect_call--> `adaptive()`  [INFERRED]
  api/main.py → engine/color.py
- `test_recovery()` --uses--> `CutoutUnavailable`  [INFERRED]
  tests/test_framing.py → engine/framing.py
- `test_framed_calibration()` --calls--> `Models`  [EXTRACTED]
  tests/test_framing.py → engine/framing.py
- `convert()` --references--> `post()`  [EXTRACTED]
  api/main.py → tests/test_api.py
- `palettes()` --calls--> `brand()`  [EXTRACTED]
  api/main.py → engine/color.py

## Import Cycles
- None detected.

## Communities (13 total, 2 thin omitted)

### Community 0 - "test_engine.py"
Cohesion: 0.06
Nodes (43): TASK-04.json · M4, acceptanceCriteria, TASK-04 category · feature, dependencies, description, estimatedComplexity, TASK-04 execution · host_only, flows (+35 more)

### Community 1 - "Baseline and scaffold"
Cohesion: 0.09
Nodes (15): convert(), error(), gallery(), health(), palettes(), process(), Studio, bounded() (+7 more)

### Community 2 - "test_engine.py"
Cohesion: 0.15
Nodes (21): convert(), encode(), hex_file(), verify(), collapse(), ssim(), decode(), fixture() (+13 more)

### Community 3 - "TASK-01.json"
Cohesion: 0.12
Nodes (16): acceptanceCriteria, category, dependencies, description, estimatedComplexity, execution, flows, id (+8 more)

### Community 4 - "numpy"
Cohesion: 0.14
Nodes (16): _contain(), _cutout(), CutoutUnavailable, Models, _portrait(), prepare(), render(), _resize() (+8 more)

### Community 5 - "TASK-03.json · M3"
Cohesion: 0.06
Nodes (32): TASK-03.json · M3, acceptanceCriteria, TASK-03 category · integration, dependencies, description, estimatedComplexity, TASK-03 execution · sandbox, flows (+24 more)

### Community 6 - "TASK-06.json"
Cohesion: 0.06
Nodes (31): acceptanceCriteria, category, dependencies, description, estimatedComplexity, execution, flows, id (+23 more)

### Community 8 - "TASK-02.json"
Cohesion: 0.12
Nodes (16): GSD task index, acceptanceCriteria, category, dependencies, description, estimatedComplexity, execution, flows (+8 more)

### Community 9 - "TASK-00.json"
Cohesion: 0.12
Nodes (15): acceptanceCriteria, category, dependencies, description, estimatedComplexity, execution, flows, id (+7 more)

### Community 10 - "test_api.py"
Cohesion: 0.26
Nodes (9): check(), chunk(), image(), post(), test_conversion(), test_inputs(), test_invalid_requests(), test_orientation() (+1 more)

### Community 12 - "color.py"
Cohesion: 0.22
Nodes (9): adaptive(), brand(), linear(), nearest(), oklab(), project(), srgb(), test_bayer() (+1 more)

## Knowledge Gaps
- **7 isolated node(s):** `ConvertRequest schema`, `Health schema`, `LockedId schema`, `Png schema`, `Telemetry schema` (+2 more)
  These have ≤1 connection - possible missing edges. (Counts symbols only; 187 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **2 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `GSD task index` connect `TASK-02.json` to `test_engine.py`, `TASK-01.json`, `TASK-03.json · M3`, `TASK-06.json`, `TASK-00.json`?**
  _High betweenness centrality (0.094) - this node is a cross-community bridge._
- **What connects `ConvertRequest schema`, `Health schema`, `LockedId schema` to the rest of the system?**
  _7 weakly-connected nodes found - possible missing edges._
- **Should `test_engine.py` be split into smaller, more focused modules?**
  _Cohesion score 0.05647840531561462 - nodes in this community are weakly interconnected._
- **Why does `TASK-03.json · M3` connect `TASK-03.json · M3` to `TASK-02.json`, `test_engine.py`, `TASK-06.json`?**
  _High betweenness centrality (0.066) - this node is a cross-community bridge._
- **Should `Baseline and scaffold` be split into smaller, more focused modules?**
  _Cohesion score 0.09230769230769231 - nodes in this community are weakly interconnected._
- **Why does `TASK-04.json · M4` connect `test_engine.py` to `TASK-02.json`, `TASK-03.json · M3`?**
  _High betweenness centrality (0.064) - this node is a cross-community bridge._
- **Should `test_engine.py` be split into smaller, more focused modules?**
  _Cohesion score 0.1492063492063492 - nodes in this community are weakly interconnected._