"""Bounded in-process queue for serial TensorFlow inference."""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from datetime import datetime, timezone
from functools import lru_cache
import logging
import threading
from typing import Callable
from uuid import uuid4

import numpy as np

from webapp.streamlit_legacy.config import AppSettings
from webapp.streamlit_legacy.core.inference import predict_volume
from webapp.streamlit_legacy.core.metrics import evaluate_segmentation
from webapp.streamlit_legacy.core.model_loader import load_keras_model
from webapp.streamlit_legacy.core.preprocessing import PatientData
from webapp.streamlit_legacy.core.postprocessing import prediction_download

from .catalog import MODEL_NAMES, MODEL_PARAMETERS

logger = logging.getLogger(__name__)


@lru_cache(maxsize=2)
def _cached_model(path: str, modified_ns: int, size: int):
    return load_keras_model(path)


@dataclass
class SegmentationJob:
    job_id: str
    status: str
    progress: float
    model_id: str
    patient: PatientData
    created_at: datetime
    updated_at: datetime
    prediction: np.ndarray | None = None
    metrics: dict[str, float | None] | None = None
    class_counts: dict[int, int] | None = None
    error_code: str | None = None
    error_message: str | None = None


class JobCapacityError(Exception):
    """Raised when the bounded inference queue is full."""


class JobManager:
    def __init__(
        self,
        settings: AppSettings,
        max_retained_jobs: int = 2,
        model_provider: Callable[[str], object] | None = None,
    ) -> None:
        if max_retained_jobs < 1:
            raise ValueError("max_retained_jobs must be positive.")
        self._settings = settings
        self._max_retained_jobs = max_retained_jobs
        self._model_provider = model_provider or self._load_model
        self._jobs: dict[str, SegmentationJob] = {}
        self._lock = threading.RLock()
        self._executor = ThreadPoolExecutor(
            max_workers=1, thread_name_prefix="neuroseg-inference"
        )

    def _load_model(self, model_id: str):
        name = MODEL_NAMES.get(model_id)
        if name is None:
            raise ValueError(f"Unknown model ID: {model_id}")
        path = self._settings.model_path(name)
        stat = path.stat()
        model = _cached_model(str(path), stat.st_mtime_ns, stat.st_size)
        if model.count_params() != MODEL_PARAMETERS[model_id]:
            raise ValueError(f"{name} checkpoint parameter count is incompatible.")
        return model

    def _prune_completed(self) -> None:
        completed = sorted(
            (
                job
                for job in self._jobs.values()
                if job.status in ("succeeded", "failed")
            ),
            key=lambda job: job.updated_at,
        )
        while len(self._jobs) >= self._max_retained_jobs and completed:
            oldest = completed.pop(0)
            self._jobs.pop(oldest.job_id, None)

    def submit(self, patient: PatientData, model_id: str) -> SegmentationJob:
        if model_id not in MODEL_NAMES:
            raise ValueError(f"Unknown model ID: {model_id}")
        now = datetime.now(timezone.utc)
        with self._lock:
            self._prune_completed()
            if len(self._jobs) >= self._max_retained_jobs:
                raise JobCapacityError("The inference queue is full.")
            job = SegmentationJob(
                job_id=uuid4().hex,
                status="queued",
                progress=0.0,
                model_id=model_id,
                patient=patient,
                created_at=now,
                updated_at=now,
            )
            self._jobs[job.job_id] = job
            self._executor.submit(self._run, job.job_id)
            return job

    def _update_progress(self, job_id: str, progress: float) -> None:
        with self._lock:
            job = self._jobs.get(job_id)
            if job is not None and job.status == "running":
                job.progress = min(max(float(progress), 0.0), 1.0)
                job.updated_at = datetime.now(timezone.utc)

    def _run(self, job_id: str) -> None:
        with self._lock:
            job = self._jobs.get(job_id)
            if job is None:
                return
            job.status = "running"
            job.updated_at = datetime.now(timezone.utc)
            patient = job.patient
            model_id = job.model_id

        try:
            model = self._model_provider(model_id)
            prediction = predict_volume(
                patient.images,
                model,
                progress=lambda value: self._update_progress(job_id, value),
            )
            metrics = None
            if patient.masks is not None:
                measured = evaluate_segmentation(patient.masks, prediction)
                metrics = {
                    name: float(value) if np.isfinite(value) else None
                    for name, value in measured.items()
                }
            labels, counts = np.unique(prediction, return_counts=True)
            class_counts = {int(label): int(count) for label, count in zip(labels, counts)}
            with self._lock:
                job = self._jobs.get(job_id)
                if job is not None:
                    job.prediction = prediction
                    job.metrics = metrics
                    job.class_counts = class_counts
                    job.progress = 1.0
                    job.status = "succeeded"
                    job.updated_at = datetime.now(timezone.utc)
        except Exception:
            logger.exception("Segmentation task %s failed.", job_id)
            with self._lock:
                job = self._jobs.get(job_id)
                if job is not None:
                    job.status = "failed"
                    job.error_code = "INFERENCE_FAILED"
                    job.error_message = (
                        "La segmentation n'a pas pu être terminée. "
                        "Consultez les journaux locaux du backend."
                    )
                    job.updated_at = datetime.now(timezone.utc)

    def get(self, job_id: str) -> SegmentationJob | None:
        with self._lock:
            return self._jobs.get(job_id)

    def download(self, job_id: str) -> tuple[bytes, str, str]:
        with self._lock:
            job = self._jobs.get(job_id)
            if job is None:
                raise KeyError(job_id)
            if job.status != "succeeded" or job.prediction is None:
                raise RuntimeError("The segmentation task has no completed result.")
            prediction = job.prediction
            patient = job.patient
        return prediction_download(prediction, patient)

    def shutdown(self) -> None:
        self._executor.shutdown(wait=False, cancel_futures=True)
