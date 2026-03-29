# Virtual TechLead — Software Design Overview

A short explainer on how Virtual TechLead ingests a codebase, builds a Knowledge Graph, and powers its developer-facing features.

---

## 1. System Context

```mermaid
C4Context
    title System Context — Virtual TechLead

    Person(dev, "Developer", "Uploads a project and asks questions about it")

    System(vtl, "Virtual TechLead", "Analyzes codebases, builds a Knowledge Graph, and provides AI-powered insights")

    System_Ext(llm, "LLM Provider", "OpenAI / Anthropic — generates summaries, layers, tours, and answers")
    SystemDb_Ext(fs, "File System", "Stores uploaded project source files")
    SystemDb_Ext(db, "SQLite / PostgreSQL", "Persists projects, analysis runs, and knowledge graphs")

    Rel(dev, vtl, "Upload project, Chat, Explain, Diff, Onboard")
    Rel(vtl, llm, "Prompt / Complete")
    Rel(vtl, fs, "Read / Write source files")
    Rel(vtl, db, "CRUD")
```

### Actors & Systems at a Glance

| Component | Role |
|-----------|------|
| **Developer** | Uploads a project `.zip`, then uses Chat, Explain, Onboard, or Diff |
| **Virtual TechLead** | FastAPI backend + React frontend |
| **LLM Provider** | Generates summaries, architectural layers, guided tours, and chat answers |
| **File System** | `data/projects/{id}/` — stores uploaded source files |
| **Database** | Stores `Project`, `AnalysisRun`, `KnowledgeGraphRecord`, `DiffOverlay` |

---

## 2. Data Ingestion — The Analysis Pipeline

When a developer uploads a project, an 8-step LangGraph pipeline converts raw source code into a validated **Knowledge Graph**.

```mermaid
flowchart TD
    Upload["Developer uploads .zip"]
    Upload --> Scan

    subgraph Pipeline["Analysis Pipeline (LangGraph)"]
        direction TB
        Scan["① Scan\nWalk directory tree, read files\n→ file_paths, file_contents"]
        Analyze["② Analyze\nTree-sitter extracts functions,\nclasses, imports\n→ file_analyses, import_edges"]
        Summarize["③ Summarize ☁️ LLM\nGenerate summary, tags,\ncomplexity per component\n→ node_summaries"]
        Assemble["④ Assemble\nBuild nodes + edges\n(contains, imports, inherits)\n→ raw_graph"]
        Architect["⑤ Architecture ☁️ LLM\nGroup files into logical layers\n→ layers"]
        Tour["⑥ Tour ☁️ LLM\nCreate guided onboarding path\n→ tour_steps"]
        Review["⑦ Review\n4-tier validation:\nsanitize → normalize → auto-fix → validate\n→ validated_graph"]
        Save["⑧ Save\nPersist to DB"]

        Scan --> Analyze --> Summarize --> Assemble --> Architect --> Tour --> Review --> Save
    end

    Save --> DB[(Database)]
    Save --> Ready["Project status = READY"]

    style Pipeline fill:#f0f4ff,stroke:#4a6fa5
    style Scan fill:#e8f5e9
    style Analyze fill:#e8f5e9
    style Summarize fill:#fff3e0
    style Assemble fill:#e8f5e9
    style Architect fill:#fff3e0
    style Tour fill:#fff3e0
    style Review fill:#e8f5e9
    style Save fill:#e8f5e9
```

> **Legend:** Green = local processing &nbsp;|&nbsp; Orange = requires LLM call

### What Each Step Produces

| Step | Input | Output | How |
|------|-------|--------|-----|
| **Scan** | Project directory | `file_paths`, `file_contents` | Recursive walk, skip `node_modules`/`.git`/etc., read files < 1 MB |
| **Analyze** | `file_contents` | `file_analyses`, `import_edges` | Tree-sitter parses Python/JS/TS → functions, classes, imports; import resolver maps edges |
| **Summarize** | `file_analyses` | `node_summaries` | LLM batches of 10 components → summary + tags + complexity |
| **Assemble** | analyses + summaries | `raw_graph` (nodes, edges) | Creates file/class/function nodes; contains/imports/inherits edges |
| **Architecture** | `raw_graph` | `layers` | LLM groups files into logical layers (fallback: keyword heuristics) |
| **Tour** | graph + layers | `tour_steps` | LLM creates 3–8 onboarding steps (fallback: entry-point heuristic) |
| **Review** | raw graph + layers + tour | `validated_graph` | 4-tier validation: sanitize → normalize → auto-fix → validate |
| **Save** | `validated_graph` | DB record | Writes `KnowledgeGraphRecord`; sets Project status to READY |

---

## 3. The Knowledge Graph — What Gets Stored

The validated graph is a single JSON blob persisted in the `KnowledgeGraphRecord` table:

```mermaid
erDiagram
    KnowledgeGraph {
        object project "name, description, languages, frameworks"
    }
    GraphNode {
        string id
        string name
        enum type "file | class | function"
        string file_path
        string summary
        string[] tags
        enum complexity "simple | moderate | complex"
        int[] line_range
    }
    GraphEdge {
        string source
        string target
        enum type "contains | imports | inherits"
        float weight
    }
    Layer {
        string id
        string name
        string description
        string[] node_ids
    }
    TourStep {
        int order
        string title
        string description
        string[] node_ids
    }

    KnowledgeGraph ||--o{ GraphNode : "nodes"
    KnowledgeGraph ||--o{ GraphEdge : "edges"
    KnowledgeGraph ||--o{ Layer : "layers"
    KnowledgeGraph ||--o{ TourStep : "tour"
```

---

## 4. How Each Feature Uses the Knowledge Graph

Once the pipeline completes, five features consume the stored graph:

```mermaid
flowchart LR
    KG[("Knowledge\nGraph")]

    Chat["💬 Chat"]
    Explain["🔍 Explain"]
    Onboard["🎓 Onboard"]
    Diff["📊 Diff"]
    GraphViz["🗺️ Graph Viz"]

    KG --> Chat
    KG --> Explain
    KG --> Onboard
    KG --> Diff
    KG --> GraphViz

    style KG fill:#dbeafe,stroke:#2563eb,stroke-width:2px
```

### 4.1 Chat — Ask questions about the codebase

```mermaid
flowchart LR
    Q["User question"] --> Search["Fuzzy search\n(top 15 nodes)"]
    Search --> Expand["1-hop neighbor\nexpansion"]
    Expand --> Context["Build context:\nnodes + edges + layers"]
    Context --> LLM["☁️ LLM answers\nusing context"]
    LLM --> A["Answer +\nrelevant nodes"]
```

**Reads:** nodes, edges, layers, project metadata  
**Endpoint:** `POST /{project_id}/chat`

### 4.2 Explain — Deep-dive on a single component

```mermaid
flowchart LR
    Path["File or function path"] --> Match["Find target node\n(file:function syntax)"]
    Match --> Children["Collect children\n(contains edges)"]
    Children --> Neighbors["1-hop connected\nnodes"]
    Neighbors --> LLM["☁️ LLM explains\ncomponent role"]
    LLM --> E["Explanation +\nrelated nodes"]
```

**Reads:** nodes, edges, layers  
**Endpoint:** `POST /{project_id}/explain`

### 4.3 Onboard — Generate a developer onboarding guide

```mermaid
flowchart LR
    Proj["Project metadata"] --> Stats["Compute stats\n(files, classes, functions)"]
    Stats --> Layers["List layers +\ntop 10 files each"]
    Layers --> TourMD["Format tour steps"]
    TourMD --> Hot["Highlight complexity\nhotspots"]
    Hot --> MD["Markdown guide"]
```

**Reads:** project, nodes, layers, tour  
**Endpoint:** `POST /{project_id}/onboard`  
*No LLM call at query time — tour was pre-generated during ingestion.*

### 4.4 Diff — Assess impact of file changes

```mermaid
flowchart LR
    Files["Changed file list"] --> Map["Map files → node IDs"]
    Map --> Contains["Include child nodes\n(contains edges)"]
    Contains --> Ripple["1-hop neighbor\ntraversal"]
    Ripple --> LayerImpact["Cross-layer\nimpact check"]
    LayerImpact --> Risk["Risk summary:\nblast radius, complexity,\ncross-layer span"]
```

**Reads:** nodes, edges, layers  
**Endpoint:** `POST /{project_id}/diff`

### 4.5 Graph Visualization — Browse the graph in the UI

**Reads:** full graph (nodes, edges, layers, tour)  
**Endpoints:** `GET /{project_id}/graph`, filtered queries for nodes/edges/layers/tour, fuzzy search  
The React frontend renders this with **React Flow**.

---

## 5. End-to-End Data Flow Summary

```mermaid
flowchart TB
    Dev((Developer)) -->|"Upload .zip"| API["Projects API"]
    API -->|"Store files"| FS[("File System\ndata/projects/{id}/")]
    API -->|"Trigger"| Pipeline["Analysis Pipeline"]

    Pipeline -->|"Read source"| FS
    Pipeline -->|"☁️ Summarize, Architect, Tour"| LLM["LLM Provider"]
    Pipeline -->|"Persist validated graph"| DB[("Database")]

    DB -->|"Load graph"| Features

    subgraph Features["Query-Time Features"]
        direction TB
        Chat["Chat — Q&A with context"]
        Explain["Explain — component deep-dive"]
        Onboard["Onboard — markdown guide"]
        Diff["Diff — change impact"]
        Graph["Graph — visual explorer"]
    end

    Features -->|"☁️ (Chat & Explain only)"| LLM
    Features -->|"JSON responses"| Dev

    style Pipeline fill:#f0f4ff,stroke:#4a6fa5
    style Features fill:#f0fdf4,stroke:#16a34a
```

---

## Key Takeaways

1. **Ingestion is a one-time, 8-step pipeline** that converts source code into a structured Knowledge Graph using tree-sitter (local parsing) and LLM calls (summaries, layers, tour).
2. **The Knowledge Graph** is the single source of truth — a JSON blob of nodes, edges, layers, and tour steps stored in the database.
3. **All five features** (Chat, Explain, Onboard, Diff, Graph Viz) read from the same graph at query time; only Chat and Explain make additional LLM calls.
4. **Graph validation** (4-tier: sanitize → normalize → auto-fix → validate) ensures data quality before storage.
5. **Heuristic fallbacks** in the Architect and Tour steps guarantee the pipeline completes even when LLM calls fail.
