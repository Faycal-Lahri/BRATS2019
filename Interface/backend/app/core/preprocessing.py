"""Load and validate project patients and externally supplied MRI volumes."""

from __future__ import annotations

from dataclasses import dataclass
from io import BytesIO
import hashlib
from pathlib import Path
import tempfile
from typing import Mapping
import zipfile

import numpy as np

if __package__ in {"application.core", "webapp.streamlit_legacy.core"}:
    from ..config import (
        INPUT_CHANNELS,
        INPUT_HEIGHT,
        INPUT_WIDTH,
        MODALITIES,
    )
else:
    from app.settings import (
        INPUT_CHANNELS,
        INPUT_HEIGHT,
        INPUT_WIDTH,
        MODALITIES,
    )

RAW_VOLUME_SHAPE = (240, 240, 155)
SLICE_MARGIN = 1
EXPECTED_NIFTI_AXES = ("L", "P", "S")
EXPECTED_NIFTI_SPACING = (1.0, 1.0, 1.0)


@dataclass
class NiftiReference:
    affine: np.ndarray
    header: object


@dataclass
class PatientData:
    patient_id: str
    images: np.ndarray
    masks: np.ndarray | None = None
    original_shape: tuple[int, int, int] | None = None
    z_start: int = 0
    z_end: int | None = None
    source_format: str = "npz"
    nifti_reference: NiftiReference | None = None
    source_id: str = ""


def _validate_images(images: np.ndarray) -> np.ndarray:
    values = np.asarray(images, dtype=np.float32)
    if values.ndim != 4 or values.shape[1:] != (
        INPUT_HEIGHT,
        INPUT_WIDTH,
        INPUT_CHANNELS,
    ):
        raise ValueError(
            "Images must have shape (Z, 240, 240, 4) in T1, T1ce, T2, FLAIR order; "
            f"received {values.shape}."
        )
    if not 1 <= values.shape[0] <= RAW_VOLUME_SHAPE[2]:
        raise ValueError(
            f"Expected between 1 and {RAW_VOLUME_SHAPE[2]} axial slices; "
            f"received {values.shape[0]}."
        )
    if not np.isfinite(values).all():
        raise ValueError("MRI input contains NaN or infinite values.")
    if not np.any(values):
        raise ValueError("All four MRI modalities are empty.")
    return np.ascontiguousarray(values)


def _validate_masks(masks: np.ndarray | None, expected_shape: tuple[int, ...]):
    if masks is None:
        return None
    labels = np.asarray(masks)
    if labels.shape != expected_shape:
        raise ValueError(
            f"Reference mask shape {labels.shape} does not match images {expected_shape}."
        )
    if (
        not np.issubdtype(labels.dtype, np.number)
        or not np.isfinite(labels).all()
        or not np.equal(labels, np.floor(labels)).all()
    ):
        raise ValueError("Reference mask must contain finite integer labels.")
    if not set(np.unique(labels).tolist()).issubset({0, 1, 2, 3}):
        raise ValueError("Preprocessed masks must use only labels 0, 1, 2, and 3.")
    return labels.astype(np.uint8, copy=False)


def _archive_scalar(archive, key: str, default: int) -> int:
    if key not in archive.files:
        return default
    value = np.asarray(archive[key])
    if value.size != 1:
        raise ValueError(f"NPZ metadata '{key}' must be a scalar.")
    return int(value.item())


def _archive_original_shape(archive) -> tuple[int, int, int] | None:
    if "original_shape" not in archive.files:
        return None
    shape = np.asarray(archive["original_shape"])
    if shape.shape != (3,) or not np.issubdtype(shape.dtype, np.integer):
        raise ValueError("NPZ original_shape metadata must contain three integers.")
    result = tuple(int(value) for value in shape)
    if any(value <= 0 for value in result):
        raise ValueError("NPZ original_shape values must be positive.")
    return result


def load_internal_patient(path: Path) -> PatientData:
    path = Path(path)
    if not path.is_file() or path.suffix.lower() != ".npz":
        raise FileNotFoundError(f"Preprocessed patient NPZ not found: {path}")
    stat = path.stat()
    try:
        archive_file = np.load(path, allow_pickle=False)
        with archive_file as archive:
            missing = {"images", "masks"}.difference(archive.files)
            if missing:
                raise ValueError(f"Patient archive is missing keys: {sorted(missing)}")
            images = _validate_images(archive["images"])
            masks = _validate_masks(archive["masks"], images.shape[:3])
            original_shape = _archive_original_shape(archive)
            z_start = _archive_scalar(archive, "z_start", 0)
            z_end = _archive_scalar(archive, "z_end", z_start + images.shape[0])
            patient_id = path.stem
            if "patient_id" in archive.files:
                value = np.asarray(archive["patient_id"])
                if value.size == 1:
                    patient_id = str(value.item())
    except zipfile.BadZipFile as exc:
        raise ValueError(f"Patient NPZ archive is corrupt: {path.name}") from exc

    _validate_crop_metadata(original_shape, z_start, z_end, images.shape[0])
    return PatientData(
        patient_id=patient_id,
        images=images,
        masks=masks,
        original_shape=original_shape,
        z_start=z_start,
        z_end=z_end,
        source_format="npz",
        source_id=f"{path.resolve()}:{stat.st_mtime_ns}:{stat.st_size}",
    )


def load_external_npz(content: bytes, filename: str) -> PatientData:
    if not filename.lower().endswith(".npz"):
        raise ValueError("Upload one NPZ archive containing preprocessed images.")
    try:
        archive_file = np.load(BytesIO(content), allow_pickle=False)
        with archive_file as archive:
            if "images" not in archive.files:
                raise ValueError("External NPZ must contain an 'images' array.")
            images = _validate_images(archive["images"])
            masks = (
                _validate_masks(archive["masks"], images.shape[:3])
                if "masks" in archive.files
                else None
            )
            original_shape = _archive_original_shape(archive)
            z_start = _archive_scalar(archive, "z_start", 0)
            z_end = _archive_scalar(archive, "z_end", z_start + images.shape[0])
            patient_id = Path(filename).stem
            if "patient_id" in archive.files:
                value = np.asarray(archive["patient_id"])
                if value.size == 1:
                    patient_id = str(value.item())
    except zipfile.BadZipFile as exc:
        raise ValueError(f"External NPZ archive is corrupt: {filename}") from exc
    _validate_crop_metadata(original_shape, z_start, z_end, images.shape[0])
    return PatientData(
        patient_id=patient_id,
        images=images,
        masks=masks,
        original_shape=original_shape,
        z_start=z_start,
        z_end=z_end,
        source_format="npz",
        source_id=hashlib.sha256(content).hexdigest(),
    )


def _validate_crop_metadata(
    original_shape: tuple[int, int, int] | None,
    z_start: int,
    z_end: int,
    number_of_slices: int,
) -> None:
    if z_start < 0 or z_end <= z_start or z_end - z_start != number_of_slices:
        raise ValueError("Crop metadata is inconsistent with the number of slices.")
    if original_shape is not None:
        if original_shape[:2] != (INPUT_HEIGHT, INPUT_WIDTH):
            raise ValueError("Original shape metadata is incompatible with model input.")
        if z_end > original_shape[2]:
            raise ValueError("Crop metadata exceeds the original volume depth.")


def normalize_volume(volume: np.ndarray) -> np.ndarray:
    """Match the project's Z-score normalization over non-zero voxels."""
    values = np.asarray(volume, dtype=np.float32)
    if values.ndim != 3 or not np.isfinite(values).all():
        raise ValueError("Each raw MRI modality must be a finite 3D volume.")
    brain_mask = values != 0
    brain_values = values[brain_mask]
    if brain_values.size == 0:
        raise ValueError("MRI volume contains no non-zero brain voxels.")
    mean = float(brain_values.mean())
    std = float(brain_values.std())
    if not np.isfinite(std) or std == 0:
        raise ValueError("MRI volume has zero variance; Z-score normalization is undefined.")
    normalized = np.zeros_like(values, dtype=np.float32)
    normalized[brain_mask] = (brain_values - mean) / std
    return normalized


def _remap_reference_mask(mask: np.ndarray) -> np.ndarray:
    values = np.asarray(mask)
    if not np.isfinite(values).all() or not np.equal(values, np.floor(values)).all():
        raise ValueError("Reference segmentation must contain finite integer labels.")
    unique = set(np.unique(values).tolist())
    if unique.issubset({0, 1, 2, 4}):
        remapped = values.astype(np.uint8, copy=True)
        remapped[values == 4] = 3
        return remapped
    if unique.issubset({0, 1, 2, 3}):
        return values.astype(np.uint8, copy=True)
    raise ValueError(
        f"Unexpected BraTS reference labels {sorted(unique)}; expected 0, 1, 2, 3 or 4."
    )


def preprocess_raw_modalities(
    volumes: Mapping[str, np.ndarray],
    patient_id: str,
    source_format: str,
    nifti_reference: NiftiReference | None = None,
    reference_mask: np.ndarray | None = None,
) -> PatientData:
    if set(volumes) != set(MODALITIES):
        missing = sorted(set(MODALITIES).difference(volumes))
        raise ValueError(f"All four modalities are required; missing: {missing}.")

    checked = {}
    for modality in MODALITIES:
        volume = np.asarray(volumes[modality], dtype=np.float32)
        if volume.shape != RAW_VOLUME_SHAPE:
            raise ValueError(
                f"{modality} must have BraTS raw shape {RAW_VOLUME_SHAPE}; "
                f"received {volume.shape}."
            )
        if not np.isfinite(volume).all():
            raise ValueError(f"{modality} contains NaN or infinite values.")
        checked[modality] = volume

    if reference_mask is not None and np.asarray(reference_mask).shape != RAW_VOLUME_SHAPE:
        raise ValueError(
            f"Reference segmentation must have shape {RAW_VOLUME_SHAPE}."
        )

    brain_mask = np.zeros(RAW_VOLUME_SHAPE, dtype=bool)
    for modality in MODALITIES:
        brain_mask |= checked[modality] != 0
    present_slices = np.flatnonzero(np.any(brain_mask, axis=(0, 1)))
    if present_slices.size == 0:
        raise ValueError("No non-empty axial slices were found in the four modalities.")
    z_start = max(int(present_slices[0]) - SLICE_MARGIN, 0)
    z_end = min(
        int(present_slices[-1]) + SLICE_MARGIN + 1,
        RAW_VOLUME_SHAPE[2],
    )

    channels = []
    for modality in MODALITIES:
        normalized = normalize_volume(checked[modality])
        channels.append(
            np.transpose(normalized[:, :, z_start:z_end], (2, 0, 1))
        )
    images = _validate_images(np.stack(channels, axis=-1))

    masks = None
    if reference_mask is not None:
        remapped = _remap_reference_mask(reference_mask)
        masks = np.transpose(
            remapped[:, :, z_start:z_end], (2, 0, 1)
        ).astype(np.uint8, copy=False)

    return PatientData(
        patient_id=patient_id,
        images=images,
        masks=masks,
        original_shape=RAW_VOLUME_SHAPE,
        z_start=z_start,
        z_end=z_end,
        source_format=source_format,
        nifti_reference=nifti_reference,
    )


def _uploaded_bytes(upload) -> bytes:
    if isinstance(upload, bytes):
        return upload
    if hasattr(upload, "getvalue"):
        return upload.getvalue()
    raise ValueError("Uploaded file content is unavailable.")


def _uploaded_name(upload) -> str:
    return str(getattr(upload, "name", ""))


def _read_nifti_upload(upload):
    filename = _uploaded_name(upload).lower()
    if not filename.endswith((".nii", ".nii.gz")):
        raise ValueError("NIfTI modalities must use .nii or .nii.gz files.")
    try:
        import nibabel as nib
    except ImportError as exc:
        raise RuntimeError(
            "Install the application dependencies to load NIfTI files (nibabel)."
        ) from exc

    name = Path(_uploaded_name(upload)).name or "volume.nii"
    with tempfile.TemporaryDirectory(prefix="neuroseg_") as folder:
        path = Path(folder) / name
        path.write_bytes(_uploaded_bytes(upload))
        try:
            image = nib.load(str(path), mmap=False)
        except (nib.filebasedimages.ImageFileError, OSError, ValueError) as exc:
            raise ValueError(f"Could not read uploaded NIfTI volume {name}.") from exc
        if tuple(image.shape) != RAW_VOLUME_SHAPE:
            raise ValueError(
                f"NIfTI volume {name} must have training shape {RAW_VOLUME_SHAPE}, "
                f"not {image.shape}."
            )
        data_type = np.dtype(image.get_data_dtype())
        if not (
            np.issubdtype(data_type, np.integer)
            or np.issubdtype(data_type, np.floating)
        ):
            raise ValueError(f"NIfTI volume {name} must use a real numeric data type.")
        if data_type.itemsize > 8:
            raise ValueError(f"NIfTI volume {name} uses an unsupported data type.")
        affine = np.asarray(image.affine).copy()
        if not np.isfinite(affine).all():
            raise ValueError(f"NIfTI volume {name} has a non-finite affine.")
        volume = image.get_fdata(dtype=np.float32)
        return volume, affine, image.header.copy()


def _validate_nifti_training_geometry(affine: np.ndarray, header, modality: str) -> None:
    import nibabel as nib

    axes = nib.aff2axcodes(affine)
    if axes != EXPECTED_NIFTI_AXES:
        raise ValueError(
            f"{modality} orientation {axes} is incompatible with the training "
            f"orientation {EXPECTED_NIFTI_AXES}."
        )
    if header.get_xyzt_units()[0] != "mm":
        raise ValueError(f"{modality} must use millimetres as its spatial unit.")
    spacing = np.asarray(header.get_zooms()[:3], dtype=np.float64)
    if spacing.shape != (3,) or not np.allclose(
        spacing, EXPECTED_NIFTI_SPACING, rtol=0, atol=1e-4
    ):
        raise ValueError(
            f"{modality} voxel spacing {tuple(spacing)} is incompatible with "
            f"the training spacing {EXPECTED_NIFTI_SPACING} mm."
        )


def load_nifti_uploads(
    uploads: Mapping[str, object],
    segmentation_upload=None,
) -> PatientData:
    if set(uploads) != set(MODALITIES) or any(uploads.get(name) is None for name in MODALITIES):
        raise ValueError("Upload exactly one NIfTI volume for each of T1, T1ce, T2, and FLAIR.")

    volumes = {}
    affine = None
    reference_header = None
    reference_shape = None
    for modality in MODALITIES:
        volume, current_affine, header = _read_nifti_upload(uploads[modality])
        _validate_nifti_training_geometry(current_affine, header, modality)
        if affine is None:
            affine = current_affine
            reference_header = header
            reference_shape = volume.shape
        elif volume.shape != reference_shape or not np.allclose(
            current_affine, affine, rtol=0, atol=1e-4
        ):
            raise ValueError(
                "The four NIfTI modalities must share the same dimensions and affine. "
                f"{modality} is not aligned with T1."
            )
        volumes[modality] = volume

    reference_mask = None
    if segmentation_upload is not None:
        mask, mask_affine, _ = _read_nifti_upload(segmentation_upload)
        if mask.shape != reference_shape or not np.allclose(
            mask_affine, affine, rtol=0, atol=1e-4
        ):
            raise ValueError(
                "Reference NIfTI segmentation must match T1 dimensions and affine."
            )
        reference_mask = mask

    reference = NiftiReference(affine=affine, header=reference_header)
    patient_id = Path(_uploaded_name(uploads["T1"])).name
    for suffix in (".nii.gz", ".nii"):
        if patient_id.lower().endswith(suffix):
            patient_id = patient_id[: -len(suffix)]
            break
    if patient_id.lower().endswith("_t1"):
        patient_id = patient_id[:-3]
    return preprocess_raw_modalities(
        volumes,
        patient_id=patient_id or "External NIfTI patient",
        source_format="nifti",
        nifti_reference=reference,
        reference_mask=reference_mask,
    )


def _read_npy_upload(upload, description: str) -> np.ndarray:
    if not _uploaded_name(upload).lower().endswith(".npy"):
        raise ValueError(f"{description} must use a .npy file.")
    try:
        array = np.load(BytesIO(_uploaded_bytes(upload)), allow_pickle=False)
    except (ValueError, OSError) as exc:
        raise ValueError(f"Could not read {description} as a safe NumPy array.") from exc
    return np.asarray(array)


def load_numpy_uploads(
    uploads: Mapping[str, object],
    segmentation_upload=None,
) -> PatientData:
    if set(uploads) != set(MODALITIES) or any(uploads.get(name) is None for name in MODALITIES):
        raise ValueError("Upload exactly one .npy volume for each of T1, T1ce, T2, and FLAIR.")
    volumes = {
        modality: _read_npy_upload(uploads[modality], modality)
        for modality in MODALITIES
    }
    mask = (
        _read_npy_upload(segmentation_upload, "Reference segmentation")
        if segmentation_upload is not None
        else None
    )
    patient_id = Path(_uploaded_name(uploads["T1"])).stem or "External NumPy patient"
    return preprocess_raw_modalities(
        volumes,
        patient_id=patient_id,
        source_format="npy",
        reference_mask=mask,
    )
