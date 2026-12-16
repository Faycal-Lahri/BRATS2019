"""Read experiment summaries and patient splits from project artifacts."""

from __future__ import annotations

import csv
import math
from pathlib import Path

if __package__ in {"application.core", "webapp.streamlit_legacy.core"}:
    from ..config import AppSettings
else:
    from app.settings import AppSettings

METRICS = (
    "Accuracy",
    "Dice_WT",
    "Dice_TC",
    "Dice_ET",
    "IoU_WT",
    "IoU_TC",
    "IoU_ET",
    "Sensitivity_WT",
    "Sensitivity_TC",
    "Sensitivity_ET",
)


def _read_rows(path: Path) -> list[dict[str, str]]:
    if not path.is_file():
        raise FileNotFoundError(f"Result file not found: {path}")
    with path.open("r", encoding="utf-8-sig", newline="") as file:
        return list(csv.DictReader(file))


def _parse_metric(value: str, path: Path, metric: str) -> float:
    try:
        result = float(value)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"Invalid value for {metric} in {path}: {value!r}") from exc
    if not math.isfinite(result):
        raise ValueError(f"Non-finite value for {metric} in {path}.")
    return result


def load_comparison_metrics(settings: AppSettings) -> list[dict[str, float | str]]:
    if settings.comparison_csv.is_file():
        rows = _read_rows(settings.comparison_csv)
        result = []
        for row in rows:
            metric = row.get("Métrique") or row.get("Metric")
            if not metric:
                raise ValueError(
                    f"Metric column is missing from {settings.comparison_csv}."
                )
            cnn_value = row.get("CNN 2D") or row.get("CNN")
            unet_value = row.get("U-Net 2D") or row.get("U-Net")
            if cnn_value is None or unet_value is None:
                raise ValueError(
                    f"Model columns are missing from {settings.comparison_csv}."
                )
            result.append(
                {
                    "metric": metric,
                    "CNN 2D": _parse_metric(
                        cnn_value, settings.comparison_csv, metric
                    ),
                    "U-Net 2D": _parse_metric(
                        unet_value, settings.comparison_csv, metric
                    ),
                }
            )
    else:
        cnn = _read_summary(settings.cnn_summary)
        unet = _read_summary(settings.unet_summary)
        result = [
            {"metric": name, "CNN 2D": cnn[name], "U-Net 2D": unet[name]}
            for name in METRICS
            if name in cnn and name in unet
        ]

    values = {row["metric"] for row in result}
    missing = set(METRICS).difference(values)
    if missing:
        raise ValueError(
            f"Comparison results are missing metrics: {', '.join(sorted(missing))}."
        )
    return [next(row for row in result if row["metric"] == name) for name in METRICS]


def _read_summary(path: Path) -> dict[str, float]:
    values = {}
    for row in _read_rows(path):
        metric = row.get("Metric") or row.get("metric")
        value = row.get("Mean") or row.get("mean") or row.get("value")
        if metric and value is not None:
            values[metric] = _parse_metric(value, path, metric)
    return values


def read_patient_ids(path: Path) -> list[str]:
    rows = _read_rows(path)
    if not rows or "patient_id" not in rows[0]:
        raise ValueError(f"Patient split CSV must have a patient_id column: {path}")
    identifiers = [row["patient_id"].strip() for row in rows]
    if any(not identifier for identifier in identifiers):
        raise ValueError(f"Patient split contains an empty patient_id: {path}")
    if len(set(identifiers)) != len(identifiers):
        raise ValueError(f"Patient split contains duplicate patient IDs: {path}")
    return identifiers


def available_patient_ids(patients_dir: Path) -> list[str]:
    if not patients_dir.is_dir():
        raise FileNotFoundError(f"Preprocessed patient folder not found: {patients_dir}")
    return sorted(path.stem for path in patients_dir.glob("*.npz"))


def test_patient_count(settings: AppSettings) -> int:
    if settings.common_patients_csv.is_file():
        return len(read_patient_ids(settings.common_patients_csv))
    if settings.test_csv.is_file():
        return len(read_patient_ids(settings.test_csv))
    return 0
