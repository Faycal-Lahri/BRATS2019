"""Segmentation metrics matching the project evaluation regions."""

from __future__ import annotations

import numpy as np


REGION_LABELS = {
    "WT": (1, 2, 3),
    "TC": (1, 3),
    "ET": (3,),
}


def evaluate_segmentation(reference: np.ndarray, prediction: np.ndarray) -> dict[str, float]:
    truth = np.asarray(reference)
    predicted = np.asarray(prediction)
    if truth.shape != predicted.shape:
        raise ValueError(
            f"Reference shape {truth.shape} and prediction shape "
            f"{predicted.shape} differ."
        )
    if truth.size == 0:
        raise ValueError("Cannot evaluate an empty segmentation.")
    if not np.isin(truth, [0, 1, 2, 3]).all():
        raise ValueError("Reference mask contains labels outside 0-3.")
    if not np.isin(predicted, [0, 1, 2, 3]).all():
        raise ValueError("Prediction contains labels outside 0-3.")

    metrics = {"Accuracy": float(np.mean(truth == predicted))}
    for region, labels in REGION_LABELS.items():
        true_region = np.isin(truth, labels)
        predicted_region = np.isin(predicted, labels)
        true_positive = int(np.count_nonzero(true_region & predicted_region))
        false_positive = int(np.count_nonzero(~true_region & predicted_region))
        false_negative = int(np.count_nonzero(true_region & ~predicted_region))
        dice_denominator = 2 * true_positive + false_positive + false_negative
        iou_denominator = true_positive + false_positive + false_negative
        sensitivity_denominator = true_positive + false_negative
        metrics[f"Dice_{region}"] = (
            1.0 if dice_denominator == 0 else 2 * true_positive / dice_denominator
        )
        metrics[f"IoU_{region}"] = (
            1.0 if iou_denominator == 0 else true_positive / iou_denominator
        )
        metrics[f"Sensitivity_{region}"] = (
            float("nan")
            if sensitivity_denominator == 0
            else true_positive / sensitivity_denominator
        )
    return metrics
