"""Stable JSON response schemas for the versioned API."""

from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict


class APIModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class HealthResponse(APIModel):
    status: Literal["ok"]
    service: str
    api_version: str
    patient_catalog_available: bool


class ModelInfo(APIModel):
    id: str
    name: str
    available: bool
    input_shape: tuple[int, int, int]
    output_classes: int
    parameters: int


class ModelsResponse(APIModel):
    models: list[ModelInfo]


class PatientInfo(APIModel):
    patient_id: str
    slice_count: int
    image_shape: tuple[int, int, int, int]
    reference_available: bool
    z_start: int
    z_end: int
    split: Literal["train", "validation", "test"] | None = None


class PatientListEntry(APIModel):
    patient_id: str
    split: Literal["train", "validation", "test"] | None = None


class PatientsResponse(APIModel):
    patients: list[PatientListEntry]
    total: int


class PatientDetail(PatientInfo):
    modalities: tuple[str, str, str, str]
    labels: dict[int, str]


class ComparisonMetric(APIModel):
    metric: str
    cnn_2d: float
    unet_2d: float


class ComparisonResponse(APIModel):
    test_patient_count: int
    metrics: list[ComparisonMetric]


class JobError(APIModel):
    code: str
    message: str


class JobResponse(APIModel):
    job_id: str
    status: Literal["queued", "running", "succeeded", "failed"]
    progress: float
    model_id: str
    source_patient_id: str
    created_at: datetime
    updated_at: datetime
    slice_count: int
    z_start: int
    z_end: int
    reference_available: bool
    metrics: dict[str, float | None] | None = None
    class_counts: dict[int, int] | None = None
    error: JobError | None = None
    download_url: str | None = None
