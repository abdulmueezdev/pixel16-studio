# Graph Report - pixel16-studio  (2026-12-25)

## Phase A reading guide

- Start with [AI_MEMORY.md](../AI_MEMORY.md) and the [task index](../.agent/tasks.json). M0 and M4 are independent. M5 needs M3 and M4. M7 needs M5 and M6.
- [OpenAPI](../contracts/api_contract.json) and [mock payloads](../contracts/mock_responses.json) share operation IDs. Read the [blueprint](../docs/ARCHITECTURE.md) and [preset rules](../docs/SYSTEM_SPEC.md) for behavior.
- Code-only scope covers project JSON. No application code exists yet. Local runner libraries, skill bundles and Markdown are outside this extract.
- Graphify parsed task keys. A structural pass follows specFilePath, dependencies, explicit file references, OpenAPI paths, schema references and exact operation ID matches in the fixture file. These are data relationships, not runtime calls. Check original dependencies for direction.
- Plain code-only refreshes may omit these JSON links. Recheck the index and contracts against source before committing a refresh.

## Corpus Check
- 12 files · ~4,478 words
- Verdict: corpus is large enough that graph structure adds value.

## Summary
- 157 nodes · 175 edges · 10 communities
- Extraction: 100% EXTRACTED · 0% INFERRED · 0% AMBIGUOUS
- Token cost: 0 input · 0 output

## Community Hubs (Navigation)
- API and fixtures
- Baseline and scaffold
- Deterministic projection
- Framing and presets
- FastAPI integration
- Registration and Studio
- Live Reticle verification
- Colab distillation
- Student recovery
- Conversion artifacts

## God Nodes (most connected - your core abstractions)
1. `TASK-03.json · M3` - 20 edges
2. `TASK-01.json · M1` - 19 edges
3. `TASK-02.json · M2` - 19 edges
4. `TASK-04.json · M4` - 19 edges
5. `TASK-05.json · M5` - 19 edges
6. `TASK-06.json · M6` - 18 edges
7. `TASK-07.json · M7` - 18 edges
8. `TASK-00.json · M0` - 17 edges
9. `GSD task index` - 8 edges
10. `Pixel16 API v1.0.0` - 7 edges

## Surprising Connections (you probably didn't know these)
- `TASK-01.json · M1` --loads--> `Approved DuoKhata-32 palette`  [EXTRACTED]
  .agent/tasks/TASK-01.json → assets/palettes/duokhata-32.json
- `TASK-02.json · M2` --references--> `Pixel16 API v1.0.0`  [EXTRACTED]
  .agent/tasks/TASK-02.json → contracts/api_contract.json
- `TASK-03.json · M3` --references--> `Pixel16 API v1.0.0`  [EXTRACTED]
  .agent/tasks/TASK-03.json → contracts/api_contract.json
- `TASK-04.json · M4` --references--> `Pixel16 API v1.0.0`  [EXTRACTED]
  .agent/tasks/TASK-04.json → contracts/api_contract.json
- `TASK-04.json · M4` --references--> `Mock responses`  [EXTRACTED]
  .agent/tasks/TASK-04.json → contracts/mock_responses.json

## Import Cycles
- None detected.

## Communities (10 total, 0 thin omitted)

### Community 0 - "API and fixtures"
Cohesion: 0.13
Nodes (20): Pixel16 API v1.0.0, POST /api/v1/convert · convert, GET /api/v1/health · health, GET /api/v1/palettes · listPalettes, GET /api/v1/avatars/predefined · listPredefinedAvatars, Avatar schema, ConvertRequest schema, Error schema (+12 more)

### Community 1 - "Baseline and scaffold"
Cohesion: 0.12
Nodes (17): GSD task index, TASK-00.json · M0, acceptanceCriteria, TASK-00 category · setup, dependencies, description, estimatedComplexity, TASK-00 execution · sandbox (+9 more)

### Community 2 - "Deterministic projection"
Cohesion: 0.12
Nodes (17): TASK-01.json · M1, acceptanceCriteria, TASK-01 category · feature, dependencies, description, estimatedComplexity, TASK-01 execution · sandbox, flows (+9 more)

### Community 3 - "Framing and presets"
Cohesion: 0.12
Nodes (16): TASK-02.json · M2, acceptanceCriteria, TASK-02 category · feature, dependencies, description, estimatedComplexity, TASK-02 execution · sandbox, flows (+8 more)

### Community 4 - "FastAPI integration"
Cohesion: 0.12
Nodes (16): TASK-03.json · M3, acceptanceCriteria, TASK-03 category · integration, dependencies, description, estimatedComplexity, TASK-03 execution · sandbox, flows (+8 more)

### Community 5 - "Registration and Studio"
Cohesion: 0.12
Nodes (16): TASK-04.json · M4, acceptanceCriteria, TASK-04 category · feature, dependencies, description, estimatedComplexity, TASK-04 execution · host_only, flows (+8 more)

### Community 6 - "Live Reticle verification"
Cohesion: 0.12
Nodes (16): TASK-05.json · M5, acceptanceCriteria, TASK-05 category · e2e, dependencies, description, estimatedComplexity, TASK-05 execution · host_only, flows (+8 more)

### Community 7 - "Colab distillation"
Cohesion: 0.12
Nodes (16): TASK-06.json · M6, acceptanceCriteria, TASK-06 category · integration, dependencies, description, estimatedComplexity, TASK-06 execution · host_only, flows (+8 more)

### Community 8 - "Student recovery"
Cohesion: 0.12
Nodes (16): TASK-07.json · M7, acceptanceCriteria, TASK-07 category · assembly, dependencies, description, estimatedComplexity, TASK-07 execution · host_only, flows (+8 more)

### Community 9 - "Conversion artifacts"
Cohesion: 0.33
Nodes (7): Conversion schema, Hex schema, Manifest schema, PaletteHex schema, Palettes schema, Png schema, Telemetry schema

## Knowledge Gaps
- **6 isolated node(s):** `Approved DuoKhata-32 palette`, `LockedId schema`, `Health schema`, `ConvertRequest schema`, `Png schema` (+1 more)
  These have ≤1 connection - possible missing edges. (Counts symbols only; 130 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `GSD task index` connect `Baseline and scaffold` to `Deterministic projection`, `Framing and presets`, `FastAPI integration`, `Registration and Studio`, `Live Reticle verification`, `Colab distillation`, `Student recovery`?**
  _High betweenness centrality (0.386) - this node is a cross-community bridge._
- **What connects `Approved DuoKhata-32 palette`, `LockedId schema`, `Health schema` to the rest of the system?**
  _6 weakly-connected nodes found - possible missing edges._
- **Should `API and fixtures` be split into smaller, more focused modules?**
  _Cohesion score 0.13157894736842105 - nodes in this community are weakly interconnected._
- **Why does `TASK-03.json · M3` connect `FastAPI integration` to `API and fixtures`, `Baseline and scaffold`, `Framing and presets`, `Live Reticle verification`, `Colab distillation`?**
  _High betweenness centrality (0.271) - this node is a cross-community bridge._
- **Should `Baseline and scaffold` be split into smaller, more focused modules?**
  _Cohesion score 0.11764705882352941 - nodes in this community are weakly interconnected._
- **Why does `TASK-04.json · M4` connect `Registration and Studio` to `API and fixtures`, `Baseline and scaffold`, `Live Reticle verification`?**
  _High betweenness centrality (0.263) - this node is a cross-community bridge._
- **Should `Deterministic projection` be split into smaller, more focused modules?**
  _Cohesion score 0.11764705882352941 - nodes in this community are weakly interconnected._
