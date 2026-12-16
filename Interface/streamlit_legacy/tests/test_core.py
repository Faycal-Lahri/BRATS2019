import unittest
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import numpy as np
from unittest.mock import patch

from core.inference import predict_volume
from core.metrics import evaluate_segmentation
from core.postprocessing import prediction_download, restore_full_volume
from core.preprocessing import (
    NiftiReference,
    PatientData,
    _validate_nifti_training_geometry,
    load_external_npz,
    load_nifti_uploads,
    normalize_volume,
    preprocess_raw_modalities,
)


class CoreTests(unittest.TestCase):
    def test_normalization_preserves_zero_background(self):
        volume = np.zeros((2, 2, 2), dtype=np.float32)
        volume[0, 0, 0] = 2
        volume[0, 0, 1] = 4
        volume[1, 0, 0] = 6
        normalized = normalize_volume(volume)
        self.assertEqual(normalized[1, 1, 1], 0)
        self.assertAlmostEqual(float(normalized[0, 0, 0]), -1.2247449, places=5)
        self.assertAlmostEqual(float(normalized[0, 0, 1]), 0.0, places=6)

    def test_npz_contract_rejects_bad_dimensions(self):
        import io

        buffer = io.BytesIO()
        np.savez_compressed(
            buffer,
            images=np.zeros((2, 12, 12, 4), dtype=np.float32),
        )
        with self.assertRaisesRegex(ValueError, "240, 240, 4"):
            load_external_npz(buffer.getvalue(), "patient.npz")

    def test_npz_contract_rejects_wrapped_or_unknown_mask_labels(self):
        import io

        images = np.zeros((1, 240, 240, 4), dtype=np.float32)
        images[0, 0, 0, 0] = 1
        masks = np.zeros((1, 240, 240), dtype=np.uint16)
        masks[0, 0, 1] = 256
        buffer = io.BytesIO()
        np.savez_compressed(buffer, images=images, masks=masks)
        with self.assertRaisesRegex(ValueError, "labels 0, 1, 2, and 3"):
            load_external_npz(buffer.getvalue(), "patient.npz")

    def test_inference_uses_argmax_over_model_logits(self):
        class FakeModel:
            def __call__(self, batch, training=False):
                output = np.zeros((len(batch), 240, 240, 4), dtype=np.float32)
                output[..., 2] = 1.0
                return output

        images = np.ones((3, 240, 240, 4), dtype=np.float32)
        prediction = predict_volume(images, FakeModel(), batch_size=2)
        self.assertEqual(prediction.shape, (3, 240, 240))
        self.assertEqual(set(np.unique(prediction).tolist()), {2})

    def test_metrics_and_volume_restoration(self):
        reference = np.array([[[0, 1], [2, 3]]], dtype=np.uint8)
        prediction = reference.copy()
        metrics = evaluate_segmentation(reference, prediction)
        self.assertEqual(metrics["Accuracy"], 1.0)
        self.assertEqual(metrics["Dice_WT"], 1.0)

        images = np.zeros((1, 2, 2, 4), dtype=np.float32)
        patient = PatientData(
            patient_id="test",
            images=images,
            original_shape=(2, 2, 3),
            z_start=1,
            z_end=2,
        )
        restored = restore_full_volume(np.array([[[1, 2], [3, 0]]]), patient)
        self.assertEqual(restored.shape, (2, 2, 3))
        np.testing.assert_array_equal(restored[:, :, 1], np.array([[1, 2], [3, 0]]))
        self.assertEqual(int(restored.sum()), 6)

    def test_raw_preprocessing_matches_channel_order_and_label_mapping(self):
        shape = (240, 240, 5)
        volumes = {}
        for index, modality in enumerate(("T1", "T1ce", "T2", "FLAIR"), start=1):
            volume = np.zeros(shape, dtype=np.float32)
            for z in range(1, 4):
                volume[10:12, 10:12, z] = (
                    index * 10 + z + np.arange(4, dtype=np.float32).reshape(2, 2)
                )
            volumes[modality] = volume
        segmentation = np.zeros(shape, dtype=np.uint8)
        segmentation[10, 10, 2] = 4

        with patch("core.preprocessing.RAW_VOLUME_SHAPE", shape):
            patient = preprocess_raw_modalities(
                volumes,
                patient_id="external",
                source_format="npy",
                reference_mask=segmentation,
            )

        self.assertEqual(patient.images.shape, (5, 240, 240, 4))
        self.assertEqual(patient.z_start, 0)
        self.assertEqual(patient.z_end, 5)
        self.assertEqual(int(patient.masks[2, 10, 10]), 3)
        for channel, modality in ((0, "T1"), (3, "FLAIR")):
            values = volumes[modality][volumes[modality] != 0]
            expected = (
                volumes[modality][10, 10, 2] - values.mean()
            ) / values.std()
            self.assertAlmostEqual(
                float(patient.images[2, 10, 10, channel]),
                float(expected),
                places=6,
            )

    def test_nifti_export_retains_affine_and_full_volume_coordinates(self):
        import gzip
        import nibabel as nib

        affine = np.diag([1.0, 1.0, 1.0, 1.0])
        reference = nib.Nifti1Image(np.zeros((240, 240, 3), dtype=np.int16), affine)
        patient = PatientData(
            patient_id="external",
            images=np.zeros((1, 240, 240, 4), dtype=np.float32),
            original_shape=(240, 240, 3),
            z_start=1,
            z_end=2,
            source_format="nifti",
            nifti_reference=NiftiReference(affine, reference.header.copy()),
        )
        prediction = np.ones((1, 240, 240), dtype=np.uint8)
        content, filename, _ = prediction_download(prediction, patient)
        result = nib.Nifti1Image.from_bytes(gzip.decompress(content))
        restored = np.asarray(result.dataobj)
        self.assertTrue(filename.endswith(".nii.gz"))
        np.testing.assert_array_equal(result.affine, affine)
        self.assertEqual(restored.shape, (240, 240, 3))
        self.assertEqual(int(restored[:, :, 1].sum()), 240 * 240)
        self.assertEqual(int(restored[:, :, 0].sum()), 0)

    def test_nifti_import_requires_brats_training_orientation(self):
        import nibabel as nib

        header = nib.Nifti1Header()
        header.set_data_shape((5, 5, 5))
        header.set_zooms((1.0, 1.0, 1.0))
        header.set_xyzt_units("mm")
        training_affine = np.diag([-1.0, -1.0, 1.0, 1.0])
        _validate_nifti_training_geometry(training_affine, header, "T1")

        incompatible_affine = np.diag([1.0, 1.0, 1.0, 1.0])
        with self.assertRaisesRegex(ValueError, "orientation"):
            _validate_nifti_training_geometry(incompatible_affine, header, "T1")

    def test_nifti_upload_preprocessing_accepts_aligned_training_grid(self):
        import nibabel as nib

        class MemoryUpload:
            def __init__(self, name, content):
                self.name = name
                self.content = content

            def getvalue(self):
                return self.content

        shape = (5, 5, 5)
        affine = np.diag([-1.0, -1.0, 1.0, 1.0])
        uploads = {}
        for channel, modality in enumerate(("T1", "T1ce", "T2", "FLAIR"), start=1):
            volume = np.zeros(shape, dtype=np.float32)
            volume[1:3, 1:3, 1:4] = (
                channel * 10
                + np.arange(12, dtype=np.float32).reshape(2, 2, 3)
            )
            image = nib.Nifti1Image(volume, affine)
            image.header.set_xyzt_units("mm")
            uploads[modality] = MemoryUpload(
                f"patient_{modality}.nii", image.to_bytes()
            )

        with (
            patch("core.preprocessing.RAW_VOLUME_SHAPE", shape),
            patch("core.preprocessing.INPUT_HEIGHT", shape[0]),
            patch("core.preprocessing.INPUT_WIDTH", shape[1]),
        ):
            patient = load_nifti_uploads(uploads)

        self.assertEqual(patient.images.shape, (5, 5, 5, 4))
        self.assertEqual(patient.source_format, "nifti")
        self.assertEqual(patient.patient_id, "patient")
        self.assertEqual(patient.nifti_reference.affine.shape, (4, 4))


if __name__ == "__main__":
    unittest.main()
