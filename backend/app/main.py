"""FastAPI application entrypoint."""

from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.database import init_db


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup / shutdown lifecycle."""
    # Ensure data directories exist
    Path(settings.DATA_DIR).mkdir(parents=True, exist_ok=True)
    Path(settings.projects_dir).mkdir(parents=True, exist_ok=True)
    await init_db()
    yield


app = FastAPI(
    title=settings.APP_NAME,
    version="0.1.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# --- Register routers ---
from app.api.auth import router as auth_router  # noqa: E402
from app.api.projects import router as projects_router  # noqa: E402
from app.api.graph import router as graph_router  # noqa: E402
from app.api.chat import router as chat_router  # noqa: E402
from app.api.diff import router as diff_router  # noqa: E402
from app.api.explain import router as explain_router  # noqa: E402
from app.api.onboard import router as onboard_router  # noqa: E402

app.include_router(auth_router, prefix="/api/auth", tags=["auth"])
app.include_router(projects_router, prefix="/api/projects", tags=["projects"])
app.include_router(graph_router, prefix="/api/projects", tags=["graph"])
app.include_router(chat_router, prefix="/api/projects", tags=["chat"])
app.include_router(diff_router, prefix="/api/projects", tags=["diff"])
app.include_router(explain_router, prefix="/api/projects", tags=["explain"])
app.include_router(onboard_router, prefix="/api/projects", tags=["onboard"])


@app.get("/api/health")
async def health():
    return {"status": "ok", "app": settings.APP_NAME}
