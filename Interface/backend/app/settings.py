"""Backend runtime settings."""

from __future__ import annotations

import json
import os
from dataclasses import dataclass
from pathlib import Path


MODALITIES = ("T1", "T1ce", "T2", "FLAIR")
INPUT_HEIGHT = 240
INPUT_WIDTH = 240
INPUT_CHANNELS = len(MODALITIES)
NUMBER_OF_CLASSES = 4
CLASS_NAMES = {
    0: "Background",
    1: "NCR/NET",
    2: "ED",
    3: "ET",
}


def _project_root() -> Path:
    override = os.environ.get("NEUROSEG_PROJECT_ROOT")
    candidates = []
    if override:
        candidates.append(Path(override).expanduser())
    candidates.extend((Path(__file__).resolve().parents[2], Path.cwd().resolve()))

    visited = set()
    for candidate in candidates:
        for parent in (candidate, *candidate.parents):
            resolved = parent.resolve()
            if resolved in visited:
                continue
            visited.add(resolved)
            if (resolved / "BRATS2019_Project" / "config" / "config.yaml").is_file():
                return resolved
    raise FileNotFoundError(
        "Project root not found. Set NEUROSEG_PROJECT_ROOT to the BRATS2019 folder."
    )


def _path_from_env(name: str, default: Path) -> Path:
    value = os.environ.get(name)
    if not value:
        return default
    path = Path(value).expanduser()
    return path if path.is_absolute() else (_project_root() / path).resolve()


@dataclass(frozen=True)
class AppSettings:
    project_root: Path
    patients_dir: Path
    train_csv: Path
    validation_csv: Path
    test_csv: Path
    cnn_model: Path
    unet_model: Path
    cnn_summary: Path
    unet_summary: Path
    comparison_csv: Path
    common_patients_csv: Path
    output_dir: Path

    def model_path(self, model_name: str) -> Path:
        if model_name == "CNN 2D":
            return self.cnn_model
        if model_name == "U-Net 2D":
            return self.unet_model
        raise ValueError(f"Unknown model: {model_name}")


def get_settings() -> AppSettings:
    root = _project_root()
    config_path = root / "BRATS2019_Project" / "config" / "config.yaml"
    project_config = json.loads(config_path.read_text(encoding="utf-8"))
    paths = project_config.get("paths", {})

    processed_data = root / paths.get("processed_data", "BRATS2019_Project/processed_data")
    splits = root / paths.get("splits", "BRATS2019_Project/processed_data/splits")
    project_dir = root / "BRATS2019_Project"
    return AppSettings(
        project_root=root,
        patients_dir=_path_from_env("NEUROSEG_PATIENTS_DIR", processed_data / "patients"),
        train_csv=splits / "train_patients.csv",
        validation_csv=splits / "validation_patients.csv",
        test_csv=splits / "test_patients.csv",
        cnn_model=_path_from_env(
            "NEUROSEG_CNN_MODEL", project_dir / "checkpoints" / "cnn" / "best_cnn.keras"
        ),
        unet_model=_path_from_env(
            "NEUROSEG_UNET_MODEL", project_dir / "checkpoints" / "unet" / "best_unet.keras"
        ),
        cnn_summary=project_dir / "results" / "cnn" / "cnn_test_summary.csv",
        unet_summary=project_dir / "results" / "unet" / "unet_test_summary.csv",
        comparison_csv=project_dir
        / "results"
        / "comparison"
        / "comparaison_metriques_globales.csv",
        common_patients_csv=project_dir
        / "results"
        / "comparison"
        / "patients_communs.csv",
        output_dir=Path(__file__).resolve().parents[1] / "outputs",
    )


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
