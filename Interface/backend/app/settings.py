"""Backend runtime settings."""

from __future__ import annotations

import os
from dataclasses import dataclass

from Interface.streamlit_legacy.config import AppSettings, get_settings


def _positive_integer(name: str, default: int) -> int:
    value = os.environ.get(name)
    if value is None:
        return default
    try:
        parsed = int(value)
    except ValueError as exc:
        raise ValueError(f"{name} must be a positive integer.") from exc
    if parsed < 1:
        raise ValueError(f"{name} must be a positive integer.")
    return parsed


@dataclass(frozen=True)
class BackendSettings:
    project: AppSettings
    cors_origins: tuple[str, ...]
    max_upload_file_bytes: int
    max_upload_total_bytes: int
    max_retained_jobs: int


def get_backend_settings() -> BackendSettings:
    origins = os.environ.get(
        "NEUROSEG_CORS_ORIGINS",
        "http://127.0.0.1:5173,http://localhost:5173",
    )
    cors_origins = tuple(origin.strip() for origin in origins.split(",") if origin.strip())
    return BackendSettings(
        project=get_settings(),
        cors_origins=cors_origins,
        max_upload_file_bytes=_positive_integer(
            "NEUROSEG_MAX_UPLOAD_FILE_BYTES", 64 * 1024 * 1024
        ),
        max_upload_total_bytes=_positive_integer(
            "NEUROSEG_MAX_UPLOAD_TOTAL_BYTES", 256 * 1024 * 1024
        ),
        max_retained_jobs=_positive_integer("NEUROSEG_MAX_RETAINED_JOBS", 2),
    )
