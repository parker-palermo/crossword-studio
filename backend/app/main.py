"""Crossword Studio HTTP application."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app import __version__
from app.api.files import router as files_router
from app.api.routes import router
from app.config import Settings
from app.storage.repository import PuzzleRepository


def create_app(settings: Settings | None = None) -> FastAPI:
    """Create an independently configurable application instance."""
    config = settings if settings is not None else Settings.from_env()

    @asynccontextmanager
    async def lifespan(application: FastAPI) -> AsyncIterator[None]:
        application.state.repository = PuzzleRepository(config.database_path)
        yield

    application = FastAPI(
        title="Crossword Studio API",
        description="Local crossword construction and publishing API.",
        version=__version__,
        lifespan=lifespan,
    )

    application.state.settings = config

    application.add_middleware(
        CORSMiddleware,
        allow_origins=[config.frontend_origin],
        allow_credentials=False,
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE"],
        allow_headers=["Content-Type"],
    )

    @application.get("/api/health")
    def health() -> dict[str, str]:
        return {
            "status": "ok",
            "application": "crossword-studio",
            "version": __version__,
        }

    application.include_router(router)
    application.include_router(files_router)

    return application
