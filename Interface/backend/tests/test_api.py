import csv
from dataclasses import replace
import gzip
from io import BytesIO
import tempfile
import time
import unittest
from pathlib import Path

import nibabel as nib
import numpy as np
from fastapi.testclient import TestClient

from webapp.backend.app.main import create_app
from webapp.backend.app.services.catalog import load_patient
from webapp.backend.app.services.jobs import JobManager
from webapp.backend.app.settings import BackendSettings
from webapp.streamlit_legacy.config import get_settings
from webapp.streamlit_legacy.core.preprocessing import PatientData


class _FakeModel:
    def __call__(self, batch, training=False):
        output = np.zeros((len(batch), 240, 240, 4), dtype=np.float32)
        output[..., 1] = 1.0
        return output


class BackendAPITests(unittest.TestCase):
    def setUp(self):
        self.temporary_directory = tempfile.TemporaryDirectory(prefix="neuroseg_api_")
        self.root = Path(self.temporary_directory.name)
        self.settings = self._make_settings()

    def tearDown(self):
        self.temporary_directory.cleanup()

    def _make_settings(self, max_upload_total_bytes=1024 * 1024):
        patients_dir = self.root / "patients"
        splits_dir = self.root / "splits"
        models_dir = self.root / "models"
        results_dir = self.root / "results"
        for directory in (patients_dir, splits_dir, models_dir, results_dir):
            directory.mkdir(parents=True, exist_ok=True)

        images = np.zeros((1, 240, 240, 4), dtype=np.float16)
        images[0, 0, 0, 0] = 1.0
        masks = np.zeros((1, 240, 240), dtype=np.uint8)
        np.savez_compressed(
            patients_dir / "patient-a.npz",
            images=images,
            masks=masks,
            patient_id=np.asarray("patient-a"),
            original_shape=np.asarray((240, 240, 1)),
            z_start=np.asarray(0),
            z_end=np.asarray(1),
        )

        for filename, patient_ids in (
            ("train_patients.csv", ["patient-a"]),
            ("patients_communs.csv", ["patient-a"]),
        ):
            with (splits_dir / filename).open("w", encoding="utf-8", newline="") as file:
                writer = csv.writer(file)
                writer.writerow(["patient_id"])
                writer.writerows((patient_id,) for patient_id in patient_ids)

        for filename in ("best_cnn.keras", "best_unet.keras"):
            (models_dir / filename).write_bytes(b"test checkpoint placeholder")

        comparison_csv = results_dir / "comparison.csv"
        with comparison_csv.open("w", encoding="utf-8-sig", newline="") as file:
            writer = csv.writer(file)
            writer.writerow(["Métrique", "CNN 2D", "U-Net 2D"])
            for metric in (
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
            ):
                writer.writerow([metric, 0.5, 0.75])

        project = replace(
            get_settings(),
            project_root=self.root,
            patients_dir=patients_dir,
            train_csv=splits_dir / "train_patients.csv",
            validation_csv=splits_dir / "validation_patients.csv",
            test_csv=splits_dir / "test_patients.csv",
            cnn_model=models_dir / "best_cnn.keras",
            unet_model=models_dir / "best_unet.keras",
            cnn_summary=results_dir / "cnn_summary.csv",
            unet_summary=results_dir / "unet_summary.csv",
            comparison_csv=comparison_csv,
            common_patients_csv=splits_dir / "patients_communs.csv",
            output_dir=self.root / "outputs",
        )
        return BackendSettings(
            project=project,
            cors_origins=("http://localhost:5173",),
            max_upload_file_bytes=1024 * 1024,
            max_upload_total_bytes=max_upload_total_bytes,
            max_retained_jobs=2,
        )

    def test_catalogue_and_comparison_endpoints(self):
        app = create_app(self.settings)
        with TestClient(app) as client:
            self.assertEqual(client.get("/api/v1/health").status_code, 200)

            models = client.get("/api/v1/models").json()["models"]
            self.assertEqual([model["id"] for model in models], ["cnn_2d", "unet_2d"])
            self.assertTrue(all(model["available"] for model in models))

            patients = client.get("/api/v1/patients").json()
            self.assertEqual(patients["total"], 1)
            self.assertEqual(patients["patients"][0]["patient_id"], "patient-a")

            detail = client.get("/api/v1/patients/patient-a").json()
            self.assertEqual(detail["slice_count"], 1)
            self.assertTrue(detail["reference_available"])

            preview = client.get(
                "/api/v1/patients/patient-a/slices/0/preview.png"
            )
            self.assertEqual(preview.status_code, 200)
            self.assertEqual(preview.headers["content-type"], "image/png")
            self.assertTrue(preview.content.startswith(b"\x89PNG"))

            comparison = client.get("/api/v1/results/comparison").json()
            self.assertEqual(comparison["test_patient_count"], 1)
            self.assertEqual(len(comparison["metrics"]), 10)

    def test_patient_path_is_allowlisted(self):
        app = create_app(self.settings)
        with TestClient(app) as client:
            response = client.get("/api/v1/patients/..%2F..%2Fsecret")
        self.assertEqual(response.status_code, 404)

    def test_internal_patient_is_reused_between_requests(self):
        first = load_patient(self.settings.project, "patient-a")
        second = load_patient(self.settings.project, "patient-a")
        self.assertIs(first, second)

    def test_request_body_size_is_rejected_before_upload_processing(self):
        settings = replace(
            self.settings,
            max_upload_total_bytes=128,
        )
        app = create_app(settings)
        files = {
            "t1": ("t1.nii", b"x" * 256, "application/octet-stream"),
            "t1ce": ("t1ce.nii", b"x", "application/octet-stream"),
            "t2": ("t2.nii", b"x", "application/octet-stream"),
            "flair": ("flair.nii", b"x", "application/octet-stream"),
        }
        with TestClient(app) as client:
            response = client.post(
                "/api/v1/segmentations",
                data={"model_id": "cnn_2d"},
                files=files,
            )
        self.assertEqual(response.status_code, 413)

    def test_segmentation_job_status_metrics_preview_and_download(self):
        manager = JobManager(
            self.settings.project,
            model_provider=lambda _: _FakeModel(),
        )
        app = create_app(self.settings, job_manager=manager)
        try:
            with TestClient(app) as client:
                response = client.post(
                    "/api/v1/segmentations",
                    data={"model_id": "cnn_2d", "patient_id": "patient-a"},
                )
                self.assertEqual(response.status_code, 202, response.text)
                job_id = response.json()["job_id"]

                deadline = time.monotonic() + 5
                status = response.json()
                while status["status"] in ("queued", "running"):
                    if time.monotonic() >= deadline:
                        self.fail("Segmentation job did not finish in time.")
                    time.sleep(0.01)
                    status = client.get(f"/api/v1/segmentations/{job_id}").json()

                self.assertEqual(status["status"], "succeeded")
                self.assertEqual(status["progress"], 1.0)
                self.assertEqual(status["class_counts"]["1"], 240 * 240)
                self.assertIsNone(status["metrics"]["Sensitivity_WT"])

                preview = client.get(
                    f"/api/v1/segmentations/{job_id}/slices/0/preview.png"
                )
                self.assertEqual(preview.status_code, 200)
                self.assertTrue(preview.content.startswith(b"\x89PNG"))

                download = client.get(f"/api/v1/segmentations/{job_id}/download")
                self.assertEqual(download.status_code, 200)
                with np.load(BytesIO(download.content), allow_pickle=False) as archive:
                    self.assertEqual(
                        archive["segmentation"].shape, (240, 240, 1)
                    )
                    self.assertEqual(int(archive["segmentation"].sum()), 240 * 240)
        finally:
            manager.shutdown()

    def test_external_nifti_upload_is_preprocessed_and_exported(self):
        manager = JobManager(
            self.settings.project,
            model_provider=lambda _: _FakeModel(),
        )
        app = create_app(self.settings, job_manager=manager)
        affine = np.diag([-1.0, -1.0, 1.0, 1.0])
        modalities = {}
        for index, field in enumerate(("t1", "t1ce", "t2", "flair"), start=1):
            volume = np.zeros((240, 240, 155), dtype=np.int16)
            volume[30:32, 30:32, 10:13] = (
                index * 10 + np.arange(12, dtype=np.int16).reshape(2, 2, 3)
            )
            image = nib.Nifti1Image(volume, affine)
            image.header.set_xyzt_units("mm")
            modalities[field] = (
                f"patient_{field}.nii.gz",
                gzip.compress(image.to_bytes()),
                "application/gzip",
            )
        reference = np.zeros((240, 240, 155), dtype=np.uint8)
        reference[30, 30, 11] = 4
        reference_image = nib.Nifti1Image(reference, affine)
        reference_image.header.set_xyzt_units("mm")
        files = {
            **modalities,
            "reference": (
                "patient_seg.nii.gz",
                gzip.compress(reference_image.to_bytes()),
                "application/gzip",
            ),
        }

        try:
            with TestClient(app) as client:
                response = client.post(
                    "/api/v1/segmentations",
                    data={"model_id": "cnn_2d"},
                    files=files,
                )
                self.assertEqual(response.status_code, 202, response.text)
                self.assertEqual(response.json()["source_patient_id"], "patient")
                job_id = response.json()["job_id"]

                deadline = time.monotonic() + 5
                status = response.json()
                while status["status"] in ("queued", "running"):
                    if time.monotonic() >= deadline:
                        self.fail("Uploaded NIfTI segmentation did not finish in time.")
                    time.sleep(0.01)
                    status = client.get(f"/api/v1/segmentations/{job_id}").json()

                self.assertEqual(status["status"], "succeeded")
                self.assertEqual(status["slice_count"], 5)
                self.assertEqual(status["z_start"], 9)
                self.assertEqual(status["z_end"], 14)

                download = client.get(f"/api/v1/segmentations/{job_id}/download")
                self.assertEqual(download.status_code, 200)
                nifti = nib.Nifti1Image.from_bytes(gzip.decompress(download.content))
                self.assertEqual(nifti.shape, (240, 240, 155))
                np.testing.assert_array_equal(nifti.affine, affine)
        finally:
            manager.shutdown()


if __name__ == "__main__":
    unittest.main()
