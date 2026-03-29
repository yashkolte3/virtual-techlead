# Architecture Comparison: Virtual TechLead vs Understand Anything

A side-by-side review to identify where our backend aligns with the proven
[Understand Anything](https://github.com/Lum1104/Understand-Anything) (UA) plugin,
where we diverge, and what we should consider adopting.

> **Context:** Our `schemas/graph.py` already states *"Ported from Understand-Anything's types.ts + schema.ts"* — so alignment was intentional. This review checks how far that alignment actually goes.

---

## 1. High-Level Architecture

| Aspect | Understand Anything (UA) | Virtual TechLead (VTL) | Verdict |
|--------|--------------------------|------------------------|---------|
| **Runtime** | Claude Code plugin (TypeScript, runs inside an LLM agent session) | Standalone web app (FastAPI backend + React frontend) | Different deployment models — both valid |
| **Storage** | Flat JSON files in `.understand-anything/` (knowledge-graph.json, meta.json, fingerprints.json) | SQLite/PostgreSQL via SQLAlchemy (KnowledgeGraphRecord table stores graph as JSON blob) | VTL's DB approach is better for multi-user / multi-project |
| **Orchestration** | Claude Code skill system — the LLM itself orchestrates phases via SKILL.md instructions | LangGraph StateGraph — a compiled agentic pipeline with typed state | **Divergence.** UA relies on the host LLM to orchestrate; VTL uses a code-based graph runner |
| **Frontend** | Embedded React dashboard (launched via `/understand-dashboard`) | Full React SPA (React Flow, Zustand, Vite) | Very similar tech stack (React 18, React Flow, TailwindCSS v4, Zustand) |
| **Multi-platform** | Claude Code, Codex, OpenCode, Cursor, Gemini CLI, Pi Agent, Antigravity | Web app — platform agnostic | VTL is self-hosted; UA is an agent plugin |

---

## 2. Knowledge Graph Schema — Near-Identical Core

### Node Types

| UA (13 types) | VTL (5 types) | Gap |
|---------------|---------------|-----|
| `file` | `file` | ✅ Same |
| `function` | `function` | ✅ Same |
| `class` | `class` | ✅ Same |
| `module` | `module` | ✅ Same |
| `concept` | `concept` | ✅ Same |
| `config` | — | ❌ **Missing in VTL** |
| `document` | — | ❌ **Missing in VTL** |
| `service` | — | ❌ **Missing in VTL** |
| `table` | — | ❌ **Missing in VTL** |
| `endpoint` | — | ❌ **Missing in VTL** |
| `pipeline` | — | ❌ **Missing in VTL** |
| `schema` | — | ❌ **Missing in VTL** |
| `resource` | — | ❌ **Missing in VTL** |

**Assessment:** VTL has the original 5 code-centric node types. UA recently expanded to 13 types (v2.0.0) adding 8 non-code types for configs, docs, infrastructure, databases, APIs, etc. This is a UA v2 feature that VTL hasn't adopted yet. It's a nice-to-have but not critical for code-analysis use-cases.

### Edge Types

| UA (26 types, 6 categories) | VTL (18 types, 5 categories) | Gap |
|------------------------------|-------------------------------|-----|
| Structural: `imports`, `exports`, `contains`, `inherits`, `implements` | ✅ Same 5 | — |
| Behavioral: `calls`, `subscribes`, `publishes`, `middleware` | ✅ Same 4 | — |
| Data flow: `reads_from`, `writes_to`, `transforms`, `validates` | ✅ Same 4 | — |
| Dependencies: `depends_on`, `tested_by`, `configures` | ✅ Same 3 | — |
| Semantic: `related`, `similar_to` | ✅ Same 2 | — |
| Infrastructure: `deploys`, `serves`, `provisions`, `triggers` | — | ❌ **Missing in VTL** |
| Schema/Data: `migrates`, `documents`, `routes`, `defines_schema` | — | ❌ **Missing in VTL** |

**Assessment:** VTL has 18 of UA's 26 edge types. The 8 missing are all part of UA's non-code file support (v2.0.0). They pair with the 8 missing node types above. Again, nice-to-have for infrastructure-aware analysis.

### GraphNode Interface — Aligned

```
UA GraphNode                      VTL GraphNode
────────────                      ─────────────
id: string                   ✅   id: str
type: NodeType               ✅   type: NodeType
name: string                 ✅   name: str
filePath?: string            ✅   file_path: str | None
lineRange?: [number, number] ✅   line_range: tuple[int,int] | None
summary: string              ✅   summary: str
tags: string[]               ✅   tags: list[str]
complexity: "simple"|...     ✅   complexity: Complexity
languageNotes?: string       ✅   language_notes: str | None
```

**Identical** — only naming convention differs (camelCase vs snake_case).

### GraphEdge Interface — Aligned

Both have: `source`, `target`, `type`, `direction`, `description?`, `weight`. UA provides edge weight conventions per type; VTL defaults to 0.5. Minor gap.

### Layer, TourStep, ProjectMeta — Aligned

All three structures are identical in both projects.

---

## 3. Analysis Pipeline — Similar Phases, Different Execution

### Pipeline Phases

| Phase | UA | VTL | Notes |
|-------|-----|-----|-------|
| **0. Pre-flight** | Check existing graph, git commit, decide full vs incremental | Create AnalysisRun record, load project | UA's is more sophisticated (git-aware incremental) |
| **1. Scan** | Subagent: project-scanner → scan-result.json | scanner_node: walk dirs, read files | ✅ Equivalent — both discover files and read contents |
| **2. Analyze** | Subagent: file-analyzer (batches of 20-30, 5 concurrent) | analyzer_node: tree-sitter + import resolver | ⚠️ **Key difference** — see below |
| **3. Assemble** | Merge batch JSONs, dedup nodes/edges | assembler_node: build nodes from FileAnalysis | ✅ Equivalent goal |
| **4. Architecture** | Subagent: architecture-analyzer → layers.json | architect_node: LLM + heuristic fallback | ✅ Equivalent |
| **5. Tour** | Subagent: tour-builder → tour.json | tour_node: LLM + heuristic fallback | ✅ Equivalent |
| **6. Review** | Inline JS validation script or LLM graph-reviewer | reviewer_node: 4-tier Python validation | ✅ Equivalent — both do sanitize/normalize/autofix/validate |
| **7. Save** | Write JSON files + fingerprints + cleanup | save_node: persist to DB | ✅ Equivalent |
| — | **Summarize** (done inline during file-analyzer) | **summarizer_node** (separate LLM step) | ⚠️ VTL has an extra dedicated step |

### Key Difference: The Analyze Phase

| | UA | VTL |
|--|-----|-----|
| **Who builds nodes?** | The LLM (file-analyzer subagent) produces GraphNode and GraphEdge objects directly | Tree-sitter locally extracts FileAnalysis → then a separate LLM summarizer step produces summaries |
| **Tree-sitter role** | Core package (`web-tree-sitter`) provides structural analysis to the file-analyzer prompt as context | Primary extraction tool — FileAnalysis is the source of truth for nodes |
| **Import resolution** | Done during Phase 1 scan (importMap), passed to file-analyzer | Done after tree-sitter analysis (import_resolver.py) |
| **Node/edge creation** | LLM generates node JSON (can hallucinate) | Code deterministically creates nodes from parsed AST (reliable) |
| **Batching** | 20-30 files per batch, 5 concurrent subagents | Sequential via LangGraph (one batch at a time) |

**Assessment:** VTL's approach is **more reliable** for node/edge creation (deterministic parsing rather than LLM-generated), but **slower** (sequential). UA's approach is **faster** (parallel batches) but relies on LLM consistency for node structure. Both use tree-sitter; VTL leans on it more heavily.

---

## 4. Validation — Nearly Identical

Both implement the same 4-tier pipeline:

| Tier | UA (schema.ts) | VTL (graph_validation.py) |
|------|-----------------|---------------------------|
| 1. Sanitize | null→[], lowercase enums | null→[], lowercase enums |
| 2. Normalize | NODE_TYPE_ALIASES, EDGE_TYPE_ALIASES | NODE_TYPE_ALIASES, EDGE_TYPE_ALIASES |
| 3. Auto-fix | Default missing fields, coerce types, clamp weights | Default missing fields, coerce types, clamp weights |
| 4. Validate | Zod schema parse, drop broken nodes/edges, referential integrity | Pydantic parse, drop broken nodes/edges, referential integrity |

**Assessment:** The validation logic is a **direct port**. The alias dictionaries, default values, and error handling patterns are nearly 1:1 copies. **This is proven, working code — no reinvention.**

---

## 5. Search Engine

| | UA | VTL |
|--|-----|-----|
| **Library** | Fuse.js (weighted fuzzy search) | rapidfuzz (token-set ratio) |
| **Search keys** | name (0.4), tags (0.3), summary (0.2), languageNotes (0.1) | Composite string: name + tags + summary[:100] |
| **Extended search** | Yes — tokens joined with `\|` (OR) | WRatio with threshold |
| **Type filtering** | Yes | Yes |

**Assessment:** Both do fuzzy search over graph nodes. UA uses Fuse.js with weighted multi-field search; VTL uses rapidfuzz with a single composite string. UA's approach is more granular. Consider adopting weighted field search.

---

## 6. Fingerprinting & Incremental Analysis

| | UA | VTL |
|--|-----|-----|
| **Content hash** | SHA-256 | SHA-256 |
| **Structural fingerprint** | Yes — captures function/class signatures, imports, exports → NONE/COSMETIC/STRUCTURAL classification | Basic — content hash + line count only |
| **Git integration** | `git diff <commit>..HEAD --name-only` to detect changed files | None — no git-aware incremental support |
| **Incremental pipeline** | Full support — only re-analyze structurally changed files, merge into existing graph | None — every analysis is a full rebuild |
| **Staleness check** | `isStale()` compares git commit hash | None |
| **Graph merging** | `mergeGraphUpdate()` replaces nodes for changed files, retains everything else | None |

**Assessment:** This is the **biggest gap**. UA has a well-tested incremental analysis system that avoids re-running the full pipeline on every commit. VTL does a full rebuild every time. For large projects, this is a significant performance and cost difference.

---

## 7. Use-Case Features (Chat, Explain, Diff, Onboard)

| Feature | UA | VTL | Alignment |
|---------|-----|-----|-----------|
| **Chat** | Grep-based search in JSON → LLM answers with graph context | SearchEngine fuzzy search → 1-hop expansion → LLM with context | ✅ Same pattern |
| **Explain** | Grep for node/edges → LLM explanation | Find target node → children + 1-hop → LLM explanation | ✅ Same pattern |
| **Diff** | `git diff` → map to nodes → 1-hop affected → risk assessment → diff-overlay.json | Changed file list → map to nodes → 1-hop → risk summary + DiffOverlay DB record | ✅ Same pattern |
| **Onboard** | Tour-based guide (pre-generated in pipeline) | Markdown guide from project/nodes/layers/tour (no LLM at query time) | ✅ Same pattern |
| **Dashboard** | React + React Flow + Zustand + Dagre layout | React + React Flow + Zustand | ✅ Same stack, VTL missing Dagre |

**Assessment:** All use-case features follow the same architectural pattern. VTL's implementations are closely aligned with UA. The main flow (search/find nodes → expand via edges → build context → LLM answer) is identical.

---

## 8. What VTL is NOT Reinventing (Good Alignment)

These are areas where VTL correctly followed UA's proven patterns:

1. **KnowledgeGraph schema** — direct port of types and interfaces
2. **4-tier validation pipeline** — sanitize→normalize→autofix→validate with same alias dictionaries
3. **Same graph structure** — nodes, edges, layers, tour steps
4. **Same use-case architecture** — chat/explain/diff/onboard all read from a shared knowledge graph
5. **Same frontend tech stack** — React 18, React Flow, TailwindCSS, Zustand
6. **Heuristic fallbacks** — both Architect and Tour nodes fall back to pattern-matching when LLM fails
7. **Edge weight conventions** — same 0-1 scale with similar defaults

---

## 9. What VTL SHOULD Consider Adopting

### Priority 1 — High Impact

| Feature | Why | Effort |
|---------|-----|--------|
| **Incremental analysis** | Avoid full-rebuild cost on every change. UA's `fingerprint.ts` + `staleness.ts` + `mergeGraphUpdate()` are proven patterns. | Medium — port fingerprint comparison + graph merge logic |
| **Parallel batch analysis** | UA runs 5 concurrent file-analyzer batches. VTL runs sequentially. Significant speed gain for large projects. | Medium — add async concurrency to analyzer |
| **Import map in scan phase** | UA pre-resolves imports during scanning (Phase 1) and passes them to file-analyzer. Cleaner separation. | Low — move import resolution earlier in pipeline |

### Priority 2 — Nice to Have

| Feature | Why | Effort |
|---------|-----|--------|
| **8 non-code node types** (config, document, service, table, endpoint, pipeline, schema, resource) | Better representation of config files, docs, infra-as-code, database schemas | Medium — extend NodeType enum + update analyzer/assembler |
| **8 infrastructure edge types** (deploys, serves, provisions, triggers, migrates, documents, routes, defines_schema) | Complete the edge vocabulary for non-code relationships | Low — extend EdgeType enum |
| **Weighted field search** (Fuse.js-style) | More accurate search results than single composite string | Low — adjust SearchEngine to weight fields differently |
| **Diff overlay file** | UA writes a `diff-overlay.json` that the dashboard reads for visual diff highlighting | Low — already have DiffOverlay model, just need dashboard integration |
| **Edge weight conventions per type** | UA defines specific weights: contains=1.0, inherits=0.9, calls=0.8, imports=0.7, etc. | Low — update assembler to set weights by edge type |

### Priority 3 — Different by Design (Skip)

| Feature | Why it's fine to skip |
|---------|----------------------|
| **Flat file storage** | VTL's database approach is better for multi-user scenarios |
| **LLM-as-orchestrator** | VTL's LangGraph is more reliable for a standalone app |
| **LLM-generated nodes** | VTL's deterministic tree-sitter → nodes approach is more reliable |
| **Auto-update on commit** | Relevant for agent plugins, not web apps |

---

## 10. Summary Scorecard

| Area | Alignment | Score |
|------|-----------|-------|
| Graph schema (types) | Direct port, missing v2 non-code types | ⭐⭐⭐⭐ |
| Validation pipeline | Near-identical | ⭐⭐⭐⭐⭐ |
| Pipeline phases | Same 7-phase structure | ⭐⭐⭐⭐ |
| Analysis approach | Different (deterministic vs LLM) — VTL's is arguably better | ⭐⭐⭐⭐ |
| Incremental analysis | Not implemented — biggest gap | ⭐ |
| Search engine | Same concept, different library | ⭐⭐⭐ |
| Use-case features | Same patterns throughout | ⭐⭐⭐⭐⭐ |
| Frontend stack | Nearly identical | ⭐⭐⭐⭐⭐ |
| Concurrency | Missing parallel batch processing | ⭐⭐ |

**Bottom line:** VTL is well-aligned with UA's proven architecture. The core graph schema, validation, and use-case patterns are faithfully ported. The two biggest gaps are **incremental analysis** (avoid full rebuilds) and **parallel batch processing** (speed). Both are additive improvements that don't require rethinking the existing architecture.
