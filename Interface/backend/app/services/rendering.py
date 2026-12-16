"""Small PNG previews for MRI slices and predicted masks."""

from __future__ import annotations

from io import BytesIO

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from webapp.streamlit_legacy.core.preprocessing import PatientData

_CLASS_COLORS = {
    0: (18, 24, 38, 0),
    1: (236, 72, 81, 210),
    2: (34, 197, 149, 210),
    3: (250, 204, 21, 220),
}
_MODALITIES = ("T1", "T1ce", "T2", "FLAIR")


def _grayscale(values: np.ndarray) -> Image.Image:
    image = np.asarray(values, dtype=np.float32)
    low, high = np.percentile(image, (1, 99))
    if not np.isfinite(low) or not np.isfinite(high) or high <= low:
        pixels = np.zeros(image.shape, dtype=np.uint8)
    else:
        pixels = np.clip((image - low) * (255.0 / (high - low)), 0, 255).astype(
            np.uint8
        )
    return Image.fromarray(pixels, mode="L").convert("RGB")


def _label_image(labels: np.ndarray) -> Image.Image:
    rgba = np.zeros((*labels.shape, 4), dtype=np.uint8)
    for label, color in _CLASS_COLORS.items():
        rgba[labels == label] = color
    return Image.fromarray(rgba, mode="RGBA")


def _png_bytes(image: Image.Image) -> bytes:
    output = BytesIO()
    image.save(output, format="PNG", optimize=True)
    return output.getvalue()


def render_patient_preview(patient: PatientData, slice_index: int) -> bytes:
    if slice_index < 0 or slice_index >= patient.images.shape[0]:
        raise IndexError("La coupe demandée est hors limites.")
    canvas = Image.new("RGB", (480, 520), "#111827")
    draw = ImageDraw.Draw(canvas)
    font = ImageFont.load_default()
    image = patient.images[slice_index]
    for channel, modality in enumerate(_MODALITIES):
        x = (channel % 2) * 240
        y = (channel // 2) * 260
        tile = _grayscale(image[:, :, channel])
        canvas.paste(tile, (x, y + 20))
        draw.text((x + 8, y + 5), modality, font=font, fill="#ffffff")
    draw.text(
        (8, 504),
        f"Coupe axiale {slice_index + patient.z_start}",
        font=font,
        fill="#dbe4f0",
    )
    return _png_bytes(canvas)


def render_reference_preview(patient: PatientData, slice_index: int) -> bytes:
    if patient.masks is None:
        raise FileNotFoundError("Aucune segmentation de référence n'est disponible.")
    if slice_index < 0 or slice_index >= patient.images.shape[0]:
        raise IndexError("La coupe demandée est hors limites.")
    reference = _label_image(patient.masks[slice_index])
    return _png_bytes(reference.resize((480, 480), Image.Resampling.NEAREST))


def render_prediction_preview(
    patient: PatientData, prediction: np.ndarray, slice_index: int
) -> bytes:
    if slice_index < 0 or slice_index >= patient.images.shape[0]:
        raise IndexError("La coupe demandée est hors limites.")
    if prediction.shape != patient.images.shape[:3]:
        raise ValueError("La prédiction ne correspond pas au patient.")

    flair = _grayscale(patient.images[slice_index, :, :, 3]).resize((320, 320))
    labels = prediction[slice_index]
    colored = _label_image(labels).resize((320, 320), Image.Resampling.NEAREST)
    overlay = Image.alpha_composite(flair.convert("RGBA"), colored).convert("RGB")
    canvas = Image.new("RGB", (960, 360), "#111827")
    draw = ImageDraw.Draw(canvas)
    font = ImageFont.load_default()
    for column, (title, tile) in enumerate(
        (("IRM FLAIR", flair), ("Segmentation prédite", colored), ("Superposition", overlay))
    ):
        x = column * 320
        draw.text((x + 8, 8), title, font=font, fill="#ffffff")
        canvas.paste(tile.convert("RGB"), (x, 32))
    draw.text(
        (8, 344),
        f"Coupe axiale {slice_index + patient.z_start}",
        font=font,
        fill="#dbe4f0",
    )
    return _png_bytes(canvas)
