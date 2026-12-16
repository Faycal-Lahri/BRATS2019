"""Slice-batched inference with the same logits-to-label convention as training."""

from __future__ import annotations

from collections.abc import Callable

import numpy as np

if __package__ in {"application.core", "webapp.streamlit_legacy.core"}:
    from ..config import (
        INPUT_CHANNELS,
        INPUT_HEIGHT,
        INPUT_WIDTH,
        NUMBER_OF_CLASSES,
    )
else:
    from app.settings import (
        INPUT_CHANNELS,
        INPUT_HEIGHT,
        INPUT_WIDTH,
        NUMBER_OF_CLASSES,
    )


def predict_volume(
    images: np.ndarray,
    model,
    batch_size: int = 2,
    progress: Callable[[float], None] | None = None,
) -> np.ndarray:
    values = np.asarray(images, dtype=np.float32)
    if values.ndim != 4 or values.shape[1:] != (
        INPUT_HEIGHT,
        INPUT_WIDTH,
        INPUT_CHANNELS,
    ):
        raise ValueError(
            "Inference expects preprocessed input of shape (Z, 240, 240, 4)."
        )
    if not np.isfinite(values).all():
        raise ValueError("Inference input contains NaN or infinite values.")
    if batch_size < 1:
        raise ValueError("Inference batch size must be positive.")

    predictions = np.empty(values.shape[:3], dtype=np.uint8)
    total_slices = len(values)
    for start in range(0, total_slices, batch_size):
        end = min(start + batch_size, total_slices)
        output = model(values[start:end], training=False)
        if hasattr(output, "numpy"):
            output = output.numpy()
        logits = np.asarray(output)
        expected = (end - start, INPUT_HEIGHT, INPUT_WIDTH, NUMBER_OF_CLASSES)
        if logits.shape != expected:
            raise ValueError(
                f"Model returned shape {logits.shape}; expected {expected}."
            )
        if not np.isfinite(logits).all():
            raise ValueError("Model output contains NaN or infinite values.")
        predictions[start:end] = np.argmax(logits, axis=-1).astype(np.uint8)
        if progress is not None:
            progress(end / total_slices)

    if not set(np.unique(predictions).tolist()).issubset(
        set(range(NUMBER_OF_CLASSES))
    ):
        raise ValueError("Model prediction contains labels outside 0-3.")
    return predictions
