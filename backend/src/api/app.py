"""FastAPI application factory for AuraVibe API v1 + /app SPA mount."""

from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles

from src.api.errors import register_exception_handlers
from src.api.routes import batches, browser, health, items, likes
from src.api.routes import settings as settings_routes
from src.config import REPO_ROOT, Settings, get_settings
from src.db.base import create_db_engine, create_session_factory, init_db


def create_app(settings: Settings | None = None) -> FastAPI:
    cfg = settings or get_settings()
    engine = create_db_engine(settings=cfg)
    init_db(engine)
    session_factory = create_session_factory(engine)

    app = FastAPI(
        title="AuraVibe API",
        version="0.2.0",
        openapi_url="/openapi.json",
    )
    app.state.settings = cfg
    app.state.engine = engine
    app.state.session_factory = session_factory

    app.add_middleware(
        CORSMiddleware,
        allow_origins=[
            "http://127.0.0.1:5173",
            "http://localhost:5173",
            "http://127.0.0.1:8000",
            "http://localhost:8000",
            "http://127.0.0.1:8765",
            "http://localhost:8765",
        ],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.middleware("http")
    async def disable_browser_cache(request: Request, call_next):
        response = await call_next(request)
        if request.url.path.startswith("/api/"):
            response.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
            response.headers["Pragma"] = "no-cache"
        return response

    register_exception_handlers(app)

    api_prefix = "/api/v1"
    app.include_router(health.router, prefix=api_prefix)
    app.include_router(batches.router, prefix=api_prefix)
    app.include_router(items.router, prefix=api_prefix)
    app.include_router(likes.router, prefix=api_prefix)
    app.include_router(browser.router, prefix=api_prefix)
    app.include_router(settings_routes.router, prefix=api_prefix)

    # Serve React build at /app during Phases 1-4 (promoted to / in Phase 5)
    frontend_dist = REPO_ROOT / "frontend" / "dist"
    assets_dir = frontend_dist / "assets"
    if assets_dir.exists():
        app.mount("/app/assets", StaticFiles(directory=str(assets_dir)), name="app-assets")

    if (frontend_dist / "index.html").exists():
        index_html: Path = frontend_dist / "index.html"

        @app.get("/", include_in_schema=False)
        def redirect_root_to_app() -> RedirectResponse:
            return RedirectResponse(url="/app")

        @app.get("/app", include_in_schema=False)
        @app.get("/app/{full_path:path}", include_in_schema=False)
        def serve_react_app(full_path: str = "") -> FileResponse:
            return FileResponse(index_html)
    else:
        @app.get("/", include_in_schema=False)
        def redirect_root_to_docs() -> RedirectResponse:
            return RedirectResponse(url="/docs")

    return app

