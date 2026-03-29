# Virtual TechLead

Turn any codebase into an interactive knowledge graph you can explore, search, and ask questions about.

Built with **React (Vite) + Python FastAPI**, inspired by [Understand-Anything](https://github.com/Lum1104/Understand-Anything).

## Quick Start

### Backend
```bash
cd backend
python -m venv .venv
.venv\Scripts\activate  # Windows
pip install -r requirements.txt
uvicorn app.main:app --reload
```

### Frontend
```bash
cd frontend
npm install
npm run dev
```

### Docker
```bash
docker-compose up
```

## Architecture
- **Backend**: FastAPI, SQLAlchemy, LangGraph, tree-sitter, LangChain
- **Frontend**: React 18, Vite, TypeScript, TailwindCSS v4, React Flow, Zustand, Framer Motion
- **Analysis Pipeline**: 7-phase LangGraph state graph with tree-sitter structural extraction + LLM reasoning

## Environment Variables

| Variable | Default | Description |
|----------|---------|-------------|
| `DEV_MODE` | `false` | Skip auth in development |
| `DATABASE_URL` | `sqlite+aiosqlite:///./data/app.db` | Database connection string |
| `LLM_PROVIDER` | `openai` | `openai` or `anthropic` |
| `LLM_API_KEY` | - | API key for the LLM provider |
| `LLM_MODEL` | `gpt-4o-mini` | Model name |
| `SECRET_KEY` | `change-me` | JWT signing secret |

## Project Structure

```
backend/
  app/
    agents/         # LangGraph analysis pipeline
    api/            # FastAPI routers
    auth/           # JWT + dependencies
    core/           # Graph validation, search engine
    llm/            # LLM provider abstraction
    models/         # SQLAlchemy ORM
    parsers/        # Tree-sitter analyzer, import resolver
    schemas/        # Pydantic models
    services/       # Business logic
    storage/        # File storage backend
  tests/            # Pytest test suite (107+ tests)
frontend/
  src/
    api/            # Axios API client
    components/     # React components (GraphView, Sidebar, etc.)
    pages/          # Route pages
    stores/         # Zustand state stores
    theme/          # Theme engine (5 presets)
    types/          # TypeScript type definitions
```
