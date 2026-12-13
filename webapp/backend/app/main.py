"""FastAPI application factory."""

from __future__ import annotations

from contextlib import asynccontextmanager
import logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .api.v1.router import router as v1_router
from .middleware import RequestBodyLimitMiddleware
from .services.jobs import JobManager
from .settings import BackendSettings, get_backend_settings

logger = logging.getLogger(__name__)


def create_app(
    settings: BackendSettings | None = None,
    job_manager: JobManager | None = None,
):
    runtime_settings = settings or get_backend_settings()
    manager = job_manager or JobManager(
        runtime_settings.project,
        max_retained_jobs=runtime_settings.max_retained_jobs,
    )

    @asynccontextmanager
    async def lifespan(_: FastAPI):
        yield
        manager.shutdown()

    api = FastAPI(
        title="NeuroSeg API",
        description="API locale pour l'exploration et la segmentation BraTS 2019.",
        version="1.0.0",
        openapi_url="/api/v1/openapi.json",
        docs_url="/api/v1/docs",
        redoc_url=None,
        lifespan=lifespan,
    )
    api.state.backend_settings = runtime_settings
    api.state.job_manager = manager
    api.add_middleware(
        CORSMiddleware,
        allow_origins=list(runtime_settings.cors_origins),
        allow_credentials=False,
        allow_methods=["GET", "POST"],
        allow_headers=["Content-Type", "Accept"],
    )
    api.include_router(v1_router)
    return RequestBodyLimitMiddleware(
        api, max_body_bytes=runtime_settings.max_upload_total_bytes
    )


app = create_app()
