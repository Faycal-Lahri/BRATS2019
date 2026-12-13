"""Centralized paths and model input contract for NeuroSeg."""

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
    candidates.extend((Path(__file__).resolve().parents[1], Path.cwd().resolve()))

    visited = set()
    for candidate in candidates:
        for parent in (candidate, *candidate.parents):
            resolved = parent.resolve()
            if resolved in visited:
                continue
            visited.add(resolved)
            if (resolved / "config" / "config.yaml").is_file():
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
    config_path = root / "config" / "config.yaml"
    project_config = json.loads(config_path.read_text(encoding="utf-8"))
    paths = project_config.get("paths", {})

    processed_data = root / paths.get("processed_data", "BRATS2019_Project/processed_data")
    splits = root / paths.get(
        "splits", "BRATS2019_Project/processed_data/splits"
    )
    return AppSettings(
        project_root=root,
        patients_dir=_path_from_env(
            "NEUROSEG_PATIENTS_DIR", processed_data / "patients"
        ),
        train_csv=splits / "train_patients.csv",
        validation_csv=splits / "validation_patients.csv",
        test_csv=splits / "test_patients.csv",
        cnn_model=_path_from_env(
            "NEUROSEG_CNN_MODEL", root / "checkpoints" / "cnn" / "best_cnn.keras"
        ),
        unet_model=_path_from_env(
            "NEUROSEG_UNET_MODEL", root / "checkpoints" / "unet" / "best_unet.keras"
        ),
        cnn_summary=root / "results" / "cnn" / "cnn_test_summary.csv",
        unet_summary=root / "results" / "unet" / "unet_test_summary.csv",
        comparison_csv=root
        / "results"
        / "comparison"
        / "comparaison_metriques_globales.csv",
        common_patients_csv=root
        / "results"
        / "comparison"
        / "patients_communs.csv",
        output_dir=Path(__file__).resolve().parent / "outputs",
    )
