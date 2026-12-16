"""Restore predictions to source geometry and create safe downloads."""

from __future__ import annotations

from io import BytesIO
import gzip

import numpy as np

if __package__ in {"application.core", "webapp.streamlit_legacy.core"}:
    from .preprocessing import PatientData
else:
    from app.core.preprocessing import PatientData


def restore_full_volume(
    predictions: np.ndarray, patient: PatientData
) -> np.ndarray:
    mask = np.asarray(predictions, dtype=np.uint8)
    if mask.shape != patient.images.shape[:3]:
        raise ValueError("Prediction shape does not match the loaded patient.")
    if patient.original_shape is None:
        return mask.copy()

    expected_depth = patient.z_end - patient.z_start
    if expected_depth != mask.shape[0]:
        raise ValueError("Prediction slices do not match the saved crop metadata.")
    volume = np.zeros(patient.original_shape, dtype=np.uint8)
    volume[:, :, patient.z_start : patient.z_end] = np.transpose(mask, (1, 2, 0))
    return volume


def prediction_download(
    predictions: np.ndarray, patient: PatientData
) -> tuple[bytes, str, str]:
    full_volume = restore_full_volume(predictions, patient)
    safe_id = "".join(
        character if character.isalnum() or character in "-_" else "_"
        for character in patient.patient_id
    )
    if patient.nifti_reference is not None:
        try:
            import nibabel as nib
        except ImportError as exc:
            raise RuntimeError("NIfTI export requires nibabel.") from exc
        image = nib.Nifti1Image(
            full_volume,
            patient.nifti_reference.affine,
            header=patient.nifti_reference.header.copy(),
        )
        image.set_data_dtype(np.uint8)
        return (
            gzip.compress(image.to_bytes(), mtime=0),
            f"{safe_id}_segmentation.nii.gz",
            "application/gzip",
        )

    buffer = BytesIO()
    np.savez_compressed(
        buffer,
        segmentation=full_volume,
        prediction_cropped=np.asarray(predictions, dtype=np.uint8),
        patient_id=np.asarray(patient.patient_id),
        z_start=np.asarray(patient.z_start, dtype=np.int32),
        z_end=np.asarray(patient.z_end, dtype=np.int32),
        original_shape=np.asarray(
            patient.original_shape or (), dtype=np.int32
        ),
    )
    return (
        buffer.getvalue(),
        f"{safe_id}_segmentation.npz",
        "application/zip",
    )
