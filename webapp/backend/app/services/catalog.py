"""Read-only access to the project patient and experiment catalogues."""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from webapp.streamlit_legacy.config import AppSettings, CLASS_NAMES, MODALITIES
from webapp.streamlit_legacy.core.preprocessing import PatientData, load_internal_patient
from webapp.streamlit_legacy.core.results import (
    available_patient_ids,
    load_comparison_metrics,
    read_patient_ids,
    test_patient_count,
)


MODEL_NAMES = {"cnn_2d": "CNN 2D", "unet_2d": "U-Net 2D"}
MODEL_PARAMETERS = {"cnn_2d": 44_484, "unet_2d": 1_945_716}


def model_entries(settings: AppSettings) -> list[dict[str, object]]:
    return [
        {
            "id": model_id,
            "name": name,
            "available": settings.model_path(name).is_file(),
            "input_shape": (240, 240, 4),
            "output_classes": 4,
            "parameters": MODEL_PARAMETERS[model_id],
        }
        for model_id, name in MODEL_NAMES.items()
    ]


def _split_lookup(settings: AppSettings) -> dict[str, str]:
    result: dict[str, str] = {}
    for split, path in (
        ("train", settings.train_csv),
        ("validation", settings.validation_csv),
        ("test", settings.test_csv),
    ):
        if path.is_file():
            result.update({patient_id: split for patient_id in read_patient_ids(path)})
    return result


def patient_ids(settings: AppSettings) -> list[str]:
    return available_patient_ids(settings.patients_dir)


def patient_path(settings: AppSettings, patient_id: str) -> Path:
    if patient_id not in set(patient_ids(settings)):
        raise FileNotFoundError(f"Patient « {patient_id} » indisponible.")
    path = (settings.patients_dir / f"{patient_id}.npz").resolve()
    if path.parent != settings.patients_dir.resolve() or not path.is_file():
        raise FileNotFoundError(f"Patient « {patient_id} » indisponible.")
    return path


def load_patient(settings: AppSettings, patient_id: str) -> PatientData:
    path = patient_path(settings, patient_id)
    stat = path.stat()
    return _load_patient_cached(str(path), stat.st_mtime_ns, stat.st_size)


@lru_cache(maxsize=1)
def _load_patient_cached(path: str, modified_ns: int, size: int) -> PatientData:
    return load_internal_patient(Path(path))


def patient_info(settings: AppSettings, patient_id: str) -> dict[str, object]:
    patient = load_patient(settings, patient_id)
    return {
        "patient_id": patient.patient_id,
        "slice_count": int(patient.images.shape[0]),
        "image_shape": tuple(int(value) for value in patient.images.shape),
        "reference_available": patient.masks is not None,
        "z_start": patient.z_start,
        "z_end": patient.z_end,
        "split": _split_lookup(settings).get(patient_id),
        "modalities": MODALITIES,
        "labels": CLASS_NAMES,
    }


def patient_list(settings: AppSettings) -> list[dict[str, object]]:
    splits = _split_lookup(settings)
    result = []
    for patient_id in patient_ids(settings):
        result.append(
            {
                "patient_id": patient_id,
                "split": splits.get(patient_id),
            }
        )
    return result


def comparison(settings: AppSettings) -> dict[str, object]:
    rows = load_comparison_metrics(settings)
    return {
        "test_patient_count": test_patient_count(settings),
        "metrics": [
            {
                "metric": str(row["metric"]),
                "cnn_2d": float(row["CNN 2D"]),
                "unet_2d": float(row["U-Net 2D"]),
            }
            for row in rows
        ],
    }
