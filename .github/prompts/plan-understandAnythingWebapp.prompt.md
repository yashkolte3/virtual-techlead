## Plan: Understand-Anything → React + FastAPI Webapp

Convert the Understand-Anything Claude Code plugin into a standalone full-stack webapp. The plugin analyzes codebases via a 7-phase multi-agent pipeline producing interactive knowledge graphs. We replicate **all 6 use-cases** (understand, chat, diff, explain, onboard, dashboard) with a React (Vite) frontend + Python FastAPI backend. Code ingestion starts as zip upload, architected to extend to git clone, GitHub API, etc.

**Key architecture decisions:**
- **Tree-sitter for structural analysis** — extracts functions, classes, imports, call graphs locally without LLM calls. LLM is reserved only for summarization, architecture reasoning, and tour generation.
- **LangGraph** for the multi-agent analysis pipeline — typed state graph with checkpointing, parallel fan-out, and human-in-the-loop support.
- **Modern, cinematic UI** — glassmorphism, fluid animations (Framer Motion), theme engine with multiple presets, dark/light modes.
- **Full project storage** — extracted source files, knowledge graphs, analysis runs, and diff overlays persisted in DB + filesystem.

---

### Phase 1: Foundation & Project Scaffold

**Step 1.1 — Monorepo structure**
- `backend/` — Python FastAPI
- `frontend/` — React + Vite + TypeScript
- `docker-compose.yml`, root `README.md`

**Step 1.2 — Backend scaffold** (`backend/app/`)
- `main.py` — FastAPI app with CORS, lifespan
- `config.py` — Pydantic Settings (DB_URL, LLM_PROVIDER, LLM_API_KEY, SECRET_KEY, DEV_MODE)
- `database.py` — SQLAlchemy async engine (SQLite default, PostgreSQL optional)
- `models/` — ORM models
- `schemas/` — Pydantic request/response models
- `api/` — Route modules (projects, graph, chat, diff, explain, onboard, auth)
- `services/` — Business logic
- `analysis/` — LangGraph-based multi-agent pipeline
- `agents/` — LangGraph agent nodes (scanner, analyzer, architect, tour-builder, reviewer)
- `parsers/` — Tree-sitter static analysis (language-specific parsers)
- `llm/` — Provider abstraction (OpenAI, Anthropic, Ollama)
- `auth/` — JWT auth (skippable in dev)
- `core/` — Graph validation, search engine
- `storage/` — File storage manager (local filesystem, S3-ready interface)

**Step 1.3 — Frontend scaffold** (*parallel with 1.2*)
- Vite + React 18 + TypeScript + TailwindCSS v4
- **Framer Motion** for fluid page transitions, micro-interactions, and graph animations
- React Flow, Zustand, Fuse.js, dagre — same viz stack as original
- **Radix UI** primitives for accessible, unstyled components (dialogs, dropdowns, tooltips)
- React Router for multi-page app with animated route transitions
- `src/pages/`, `src/components/`, `src/store/`, `src/api/`, `src/types/`, `src/themes/`

---

### Phase 2: Data Model & Core Types

**Step 2.1 — Knowledge Graph Pydantic models** (porting from the plugin's `types.ts` + `schema.ts`)
- `GraphNode` — id, type (file/function/class/module/concept), name, file_path, line_range, summary, tags, complexity, language_notes
- `GraphEdge` — source, target, type (18 types in 5 categories: structural, behavioral, data-flow, dependencies, semantic), direction, description, weight
- `Layer`, `TourStep`, `ProjectMeta`, `KnowledgeGraph`

**Step 2.2 — SQLAlchemy models**
- `User` — id, email, hashed_password
- `Project` — id, name, description, user_id, status (pending/analyzing/ready/failed)
- `AnalysisRun` — id, project_id, status, current_phase, progress, error_message
- `KnowledgeGraphRecord` — id, project_id, graph_data (JSON), version
- `DiffOverlay` — id, project_id, changed_node_ids, affected_node_ids

**Step 2.3 — Graph validation** (porting from `schema.ts`: `sanitizeGraph` → `normalizeGraph` → `autoFixGraph` → `validateGraph`)
- 4-tier validation: sanitize nulls, resolve LLM type aliases, auto-fix defaults, validate individual elements with referential integrity
- All alias maps ported: NODE_TYPE_ALIASES, EDGE_TYPE_ALIASES, COMPLEXITY_ALIASES, DIRECTION_ALIASES

**Step 2.4 — Frontend TypeScript types** — same shapes as original plugin

---

### Phase 3: LLM + Agentic Framework

**Step 3.1 — LLM provider interface**
- ABC `LLMProvider` with `generate()` and `generate_structured()` methods
- Implementations: `OpenAIProvider`, `AnthropicProvider`, `OllamaProvider`
- Factory pattern: `get_llm_provider(config)`
- Integrates with LangChain's `BaseChatModel` interface so LangGraph nodes can use any provider

**Step 3.2 — LangGraph agent definitions** (*parallel with 3.1*)
- Define a `StateGraph` with typed `AnalysisState` (project context, file inventory, nodes, edges, layers, tour, issues)
- Agent nodes wired into the graph:
  - `scanner_node` — Phase 1 (file discovery + tree-sitter structural extraction)
  - `analyzer_node` — Phase 2 (fan-out: parallel batch analysis via `Send()` API)
  - `assembler_node` — Phase 3 (merge & deduplicate)
  - `architect_node` — Phase 4 (layer detection)
  - `tour_node` — Phase 5 (tour generation)
  - `reviewer_node` — Phase 6 (validation + auto-fix)
  - `save_node` — Phase 7 (persist to DB)
- Conditional edges for incremental vs full analysis, `--review` flag routing
- Built-in **checkpointing** via `MemorySaver` (dev) / `PostgresSaver` (prod) — enables resume-on-failure and progress tracking
- **Fan-out parallelism** for Phase 2 file batches using LangGraph's `Send()` primitive

**Step 3.3 — Prompt templates**
- Port all 5 agent prompts as Jinja2 templates stored in `backend/app/agents/prompts/`
- Language/framework context injection system (addendum .md files)
- Each prompt template is a standalone file, easily editable without code changes

**Step 3.4 — Tree-sitter static analysis** (*parallel with 3.1-3.3*)
- `backend/app/parsers/` — tree-sitter-based structural extraction
- `tree_sitter_analyzer.py` — core analyzer: parse file → extract functions, classes, imports, exports, call sites
- Language configs (`parsers/languages/`) — per-language tree-sitter queries:
  - **Python**: function_definition, class_definition, import_statement, import_from_statement
  - **TypeScript/JavaScript**: function_declaration, class_declaration, import_statement, call_expression
  - **Java**: method_declaration, class_declaration, import_declaration
  - **Go**: function_declaration, type_declaration, import_spec
  - **Rust**: function_item, impl_item, use_declaration
  - Extensible: add a new `.scm` query file per language
- `import_resolver.py` — resolve relative imports to project-internal file paths
- `fingerprint.py` — hash structural signatures for incremental change detection
- **What tree-sitter handles** (no LLM needed): function/class extraction, import/export mapping, line ranges, call graph edges, structural node creation
- **What LLM handles** (requires reasoning): summaries, complexity assessment, language notes, architecture layers, tour narratives, concept nodes

---

### Phase 4: Analysis Pipeline

**Step 4.1 — File ingestion** (*depends on Phase 1*)
- Zip upload → extract to `data/projects/{id}/`
- File discovery with gitignore rules, language/framework detection
- `IngestionProvider` interface for future extensions (git clone, GitHub API)

**Step 4.2 — LangGraph pipeline** (*depends on 3.2, 3.4, 2.3*)

The analysis pipeline is a **LangGraph StateGraph** with checkpointing. Each phase is a node in the graph.

| Phase | Node | What it does | LLM? | Tree-sitter? |
|-------|------|------|:---:|:---:|
| 0 | `preflight_node` | Gather project context (README, manifest, dir tree, entry point), determine full vs incremental | — | — |
| 1 | `scanner_node` | Discover files, detect languages/frameworks. **Tree-sitter** extracts structural data (functions, classes, imports) for all files. Build import map. | — | **Yes** |
| 2 | `analyzer_node` | Fan-out via `Send()`: parallel batches (20-30 files, up to 5 concurrent). Tree-sitter provides structure; **LLM generates summaries, complexity, tags, language notes, concept nodes**. | **Yes** | Pre-computed |
| 3 | `assembler_node` | Merge batches, deduplicate nodes/edges, remove dangling refs | — | — |
| 4 | `architect_node` | **LLM** identifies architectural layers with language/framework context injection | **Yes** | — |
| 5 | `tour_node` | **LLM** generates guided walkthrough steps | **Yes** | — |
| 6 | `reviewer_node` | Deterministic graph validation + auto-fix. Optional LLM review via `--review` flag (conditional edge). | Optional | — |
| 7 | `save_node` | Persist to DB, generate fingerprints, store source files, report summary | — | — |

**LLM cost savings**: Tree-sitter handles all structural extraction (functions, classes, imports, edges) locally. LLM is only called for: summaries (~1 call per batch), architecture (~1 call), tour (~1 call), and optional review. This reduces LLM calls by ~70-80% compared to LLM-only analysis.

**Step 4.3 — Progress tracking**
- SSE endpoint for real-time pipeline progress
- LangGraph checkpointing provides natural progress snapshots at each node transition
- Phase status stored in `AnalysisRun` record
- Frontend progress bar with per-phase indicators, file count, estimated time

**Step 4.4 — Project storage**
- **Source files**: Extracted project files stored at `data/projects/{project_id}/source/` — retained for code viewer, re-analysis, and explain features
- **Knowledge graphs**: Stored in DB (`KnowledgeGraphRecord.graph_data` JSON column) + cached as `data/projects/{project_id}/knowledge-graph.json`
- **Analysis artifacts**: Intermediate results at `data/projects/{project_id}/intermediate/` — cleaned up after successful run, retained on failure for debugging
- **Fingerprints**: `data/projects/{project_id}/fingerprints.json` — structural hashes for incremental change detection
- **Diff overlays**: Stored in DB (`DiffOverlay` model) for dashboard visualization
- **Storage interface**: `StorageBackend` ABC with `LocalStorageBackend` (default) and `S3StorageBackend` (configurable) for cloud deployment
- **Cleanup policy**: Configurable retention (keep last N analysis runs, auto-delete intermediate files after 24h)

---

### Phase 5: API Layer

**Step 5.1 — Auth** `POST /auth/register`, `POST /auth/login`, `GET /auth/me` — JWT, skipped in DEV_MODE

**Step 5.2 — Projects** (*parallel with 5.3-5.7*)
- `CRUD /projects` + `POST /projects/{id}/upload` (triggers pipeline) + `POST /projects/{id}/reanalyze`

**Step 5.3 — Knowledge Graph**
- `GET /projects/{id}/graph` — full graph
- `GET /projects/{id}/graph/nodes`, `/edges`, `/layers`, `/tour` — filtered views
- `GET /projects/{id}/graph/search?q=&mode=fuzzy|semantic`

**Step 5.4 — Chat** `POST /projects/{id}/chat` — port `context-builder.ts` logic: search graph → expand 1-hop → format prompt → LLM answer

**Step 5.5 — Diff** `POST /projects/{id}/diff` — port `diff-analyzer.ts` logic: map files → find affected nodes → layers → risk assessment

**Step 5.6 — Explain** `POST /projects/{id}/explain` — port `explain-builder.ts` logic: find target node → children → connected → layer → LLM deep-dive

**Step 5.7 — Onboard** `POST /projects/{id}/onboard` — generate markdown guide from graph (layers, tour, complexity hotspots)

**Step 5.8 — Analysis progress** `GET /projects/{id}/analysis/status` + SSE stream

---

### Phase 6: Frontend Implementation

**Step 6.1 — Design system & theme engine**
- **Theme engine** (`src/themes/`):
  - CSS custom properties-based theming (colors, radii, shadows, spacing)
  - Built-in presets: `midnight` (dark, deep blues), `aurora` (dark, emerald/purple gradients), `daylight` (clean light), `sunset` (warm amber/coral), `monochrome` (minimal grayscale)
  - User-customizable accent color picker (HSL-based)
  - Persisted to localStorage + synced with backend user preferences
  - `ThemeProvider` context wraps entire app; `ThemePicker` component with live preview
- **Design language**:
  - **Glassmorphism**: backdrop-blur panels, semi-transparent surfaces with subtle borders
  - **Depth layering**: layered cards with elevated shadows, subtle noise texture overlays
  - **Typography**: Inter for UI, JetBrains Mono for code — crisp, modern, readable
  - **Color system**: semantic tokens (`--color-surface`, `--color-accent`, `--color-text-primary`, `--color-border-subtle`) mapped per theme preset
  - **Spacing scale**: consistent 4px grid (Tailwind default)

**Step 6.2 — Animations & micro-interactions** (Framer Motion throughout)
- **Page transitions**: smooth crossfade + slide between routes (`AnimatePresence`)
- **Graph animations**: nodes spring into position on load, edges animate along path, hover glow effect on nodes
- **Panel transitions**: sidebar slides in/out, code viewer slides up with spring physics
- **Upload flow**: drag-and-drop zone with pulse animation, progress ring with percentage, confetti burst on completion
- **Tour mode**: spotlight effect on highlighted nodes, smooth camera pan between tour steps
- **Search**: results dropdown with staggered fade-in, matched text highlight animation
- **Skeleton loading**: shimmer gradient animation on all data-dependent components
- **Button/interactive feedback**: scale-on-press, ripple effects, tooltip fade-in

**Step 6.3 — App shell & routing**
- `/` Projects list → `/projects/:id` Dashboard → `/projects/:id/chat` Chat → `/projects/:id/diff` Diff → etc.
- Global layout: collapsible sidebar nav with icons + labels, top bar with breadcrumb + theme picker + user avatar
- Auth pages hidden in dev mode
- Responsive: sidebar collapses to icon-only on smaller screens

**Step 6.4 — Projects page**
- Card grid layout with project thumbnails (mini-graph preview)
- Status badges with color-coded pills (analyzing = pulsing blue, ready = green, failed = red)
- Upload: full-page drag-and-drop zone with animated border, or click-to-browse
- Analysis progress: multi-step progress bar with phase labels, elapsed time, animated transitions between phases
- Delete with confirmation modal (Radix AlertDialog)

**Step 6.5 — Dashboard** (*core feature, depends on 5.3*) — Port ALL dashboard components with upgraded visuals:
- **GraphView**: React Flow + dagre layout, overview/layer-detail modes, diff overlay highlighting, tour highlighting, focus mode. **New**: animated edge drawing, node entrance animations, smooth zoom/pan with momentum, minimap with glass effect
- **CustomNode**: rounded cards with type icon, complexity badge (color gradient), hover elevation + glow, selected state ring animation
- **LayerClusterNode**: frosted-glass group containers with gradient header bar, collapse/expand animation
- **PortalNode**: pulsing connection indicators for cross-layer refs
- **NodeInfo**: glass-panel sidebar with tabbed sections (Overview, Code, Edges, Notes), animated transitions between tabs
- **SearchBar**: `⌘K` command palette style — centered modal with fuzzy results, keyboard navigation, mode toggle chips
- **CodeViewer**: slide-up panel with syntax highlighting (Shiki), line numbers, highlighted line ranges
- **LayerLegend**: floating pill bar with color swatches, click to filter, active state animation
- **LearnPanel**: tour card with step counter, progress dots, prev/next with slide animation, language lesson expandable
- **PersonaSelector**: segmented control with animated active indicator
- **DiffToggle**, **ProjectOverview**, **ThemePicker**, **Breadcrumb**, **WarningBanner**, **KeyboardShortcutsHelp** — all with consistent glass styling and motion

**Step 6.6 — Zustand store** (*parallel with 6.5*) — Port from original: graph, selection, search, navigation, tour, persona, diff, focus, code viewer, history stack. Add: projects, auth, analysis progress, **theme state**

**Step 6.7 — Chat page**
- Conversational UI with message bubbles (user = right-aligned, AI = left with avatar)
- Graph context panel alongside: shows relevant nodes/edges referenced in the answer
- Clickable node references inline — navigate to dashboard on click
- Streaming response with typing indicator animation
- Message history persisted per project

**Step 6.8 — Diff page**
- Input: text area for changed file list, or paste git ref
- Output: changed/affected components as interactive cards, layer impact diagram, risk assessment badge
- "View in Dashboard" button applies diff overlay with animated highlight transition

**Step 6.9 — Explain page** — path input with autocomplete from graph nodes, deep-dive explanation with connected component mini-graph, linked nodes

**Step 6.10 — Onboard page** — generate + live markdown preview (split pane) + download as .md

---

### Phase 7: Polish & Production

**Step 7.1** — Error handling, loading skeletons (shimmer), retry logic, toast notifications
**Step 7.2** — Docker setup (backend, frontend, postgres)
**Step 7.3** — Tests (pytest backend, vitest frontend)
**Step 7.4** — Lighthouse audit for performance, accessibility compliance (WCAG 2.1 AA)

---

### Key Files

**Backend** (key files):
- `backend/app/main.py`, `config.py`, `database.py`
- `backend/app/models/{user,project}.py`
- `backend/app/schemas/{graph,project,auth}.py`
- `backend/app/api/{auth,projects,graph,chat,diff,explain,onboard}.py`
- `backend/app/services/{project,graph,chat,diff,explain,onboard}_service.py`
- `backend/app/agents/{graph_builder.py,nodes/scanner.py,nodes/analyzer.py,nodes/architect.py,nodes/tour.py,nodes/reviewer.py,nodes/save.py,state.py}` — LangGraph pipeline
- `backend/app/parsers/{tree_sitter_analyzer.py,import_resolver.py,fingerprint.py,languages/*.scm}` — Tree-sitter
- `backend/app/core/{graph_validation,search_engine}.py`
- `backend/app/llm/{base,openai_provider,anthropic_provider,ollama_provider,factory}.py`
- `backend/app/storage/{base.py,local.py,s3.py}` — File storage backends
- `backend/app/auth/{jwt,dependencies}.py`

**Frontend** (key files):
- `frontend/src/App.tsx`, `main.tsx`
- `frontend/src/pages/{Projects,Upload,Dashboard,Chat,Diff,Explain,Onboard,Login}Page.tsx`
- `frontend/src/components/{GraphView,CustomNode,NodeInfo,SearchBar,CodeViewer,LayerLegend,LearnPanel,PersonaSelector,DiffToggle,ThemePicker,...}.tsx`
- `frontend/src/store/{dashboard,projects,auth,theme}.ts`
- `frontend/src/themes/{index.ts,presets/midnight.ts,presets/aurora.ts,presets/daylight.ts,presets/sunset.ts,presets/monochrome.ts}`
- `frontend/src/api/client.ts`
- `frontend/src/types/graph.ts`

---

### Verification
1. `pytest backend/tests/` — graph validation, search, diff, context builders
2. `pytest backend/tests/api/` — all API endpoints return correct responses
3. `cd frontend && npm run build` — zero TypeScript errors
4. **E2E smoke test**: Upload zip → analysis completes → dashboard renders → search works → chat returns answers
5. **Dev mode**: Start without auth → runs without login
6. `docker-compose up` → both services communicate

---

### Decisions
- **Reuse ideas, not code**: Python backend is fully new; frontend React components follow same patterns adapted for API-driven data (vs. file-system in plugin)
- **Tree-sitter in V1**: All structural extraction (functions, classes, imports, call graphs, edges) handled by tree-sitter locally — LLM reserved for reasoning tasks only (summaries, architecture, tours). Estimated ~70-80% LLM cost reduction vs. LLM-only approach.
- **LangGraph for agents**: Typed state graph with checkpointing, fan-out parallelism, conditional routing, and resume-on-failure. Replaces custom task orchestration with a battle-tested framework.
- **Modern UI with theme engine**: Glassmorphism design, Framer Motion animations, 5 built-in theme presets, HSL accent customization. Eye-catching and professional.
- **Full project storage**: Source files, knowledge graphs, fingerprints, and analysis artifacts all persisted. `StorageBackend` interface supports local filesystem (default) and S3 (cloud). Configurable retention policies.
- **Incremental analysis**: Supported via tree-sitter fingerprinting. Upload new zip → detect structural changes → re-analyze only those files.
- **Background tasks**: FastAPI BackgroundTasks initially; Celery adapter for scale. LangGraph checkpointing enables resume-on-failure.
- **All 6 plugin use-cases covered**: understand, understand-chat, understand-diff, understand-explain, understand-onboard, understand-dashboard
