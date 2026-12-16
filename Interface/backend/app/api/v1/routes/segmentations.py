"""Segmentation task creation, status, preview, and download endpoints."""

from __future__ import annotations

from dataclasses import dataclass
from io import BytesIO
from urllib.parse import quote

from fastapi import APIRouter, File, Form, HTTPException, Request, Response, UploadFile
from starlette.responses import StreamingResponse

from webapp.streamlit_legacy.core.preprocessing import load_nifti_uploads

from ....schemas import JobError, JobResponse
from ....services.catalog import MODEL_NAMES, load_patient
from ....services.jobs import JobCapacityError, JobManager
from ....services.rendering import (
    render_patient_preview,
    render_prediction_preview,
    render_reference_preview,
)

router = APIRouter()


@dataclass(frozen=True)
class _MemoryUpload:
    name: str
    content: bytes

    def getvalue(self) -> bytes:
        return self.content


async def _read_limited(upload: UploadFile, limit: int) -> bytes:
    chunks = []
    total = 0
    while True:
        chunk = await upload.read(1024 * 1024)
        if not chunk:
            break
        total += len(chunk)
        if total > limit:
            raise HTTPException(
                status_code=413,
                detail=f"Le fichier dépasse la limite de {limit // (1024 * 1024)} Mio.",
            )
        chunks.append(chunk)
    return b"".join(chunks)


def _job_response(job) -> JobResponse:
    return JobResponse(
        job_id=job.job_id,
        status=job.status,
        progress=job.progress,
        model_id=job.model_id,
        source_patient_id=job.patient.patient_id,
        created_at=job.created_at,
        updated_at=job.updated_at,
        slice_count=int(job.patient.images.shape[0]),
        z_start=job.patient.z_start,
        z_end=job.patient.z_end,
        reference_available=job.patient.masks is not None,
        metrics=job.metrics,
        class_counts=job.class_counts,
        error=(
            JobError(code=job.error_code, message=job.error_message)
            if job.error_code and job.error_message
            else None
        ),
        download_url=(
            f"/api/v1/segmentations/{job.job_id}/download"
            if job.status == "succeeded"
            else None
        ),
    )


@router.post(
    "/segmentations",
    response_model=JobResponse,
    status_code=202,
    name="create_segmentation",
)
async def create_segmentation(
    request: Request,
    model_id: str = Form(...),
    patient_id: str | None = Form(default=None),
    t1: UploadFile | None = File(default=None),
    t1ce: UploadFile | None = File(default=None),
    t2: UploadFile | None = File(default=None),
    flair: UploadFile | None = File(default=None),
    reference: UploadFile | None = File(default=None),
) -> JobResponse:
    settings = request.app.state.backend_settings
    manager: JobManager = request.app.state.job_manager
    if model_id not in MODEL_NAMES:
        raise HTTPException(status_code=422, detail="Modèle inconnu.")
    if not settings.project.model_path(MODEL_NAMES[model_id]).is_file():
        raise HTTPException(
            status_code=503, detail="Le checkpoint demandé n'est pas disponible."
        )

    modality_uploads = {"T1": t1, "T1ce": t1ce, "T2": t2, "FLAIR": flair}
    uploads = [*modality_uploads.values(), reference]
    if patient_id and any(upload is not None for upload in uploads):
        raise HTTPException(
            status_code=422,
            detail="Choisissez un patient interne ou des volumes NIfTI, pas les deux.",
        )
    if not patient_id and any(upload is None for upload in modality_uploads.values()):
        raise HTTPException(
            status_code=422,
            detail="Fournissez un patient interne ou les quatre modalités NIfTI.",
        )

    try:
        if patient_id:
            loaded_patient = load_patient(settings.project, patient_id)
        else:
            file_limit = settings.max_upload_file_bytes
            total_limit = settings.max_upload_total_bytes
            total_size = 0
            memory_uploads = {}
            try:
                for modality, upload in modality_uploads.items():
                    if upload is None:
                        continue
                    content = await _read_limited(upload, file_limit)
                    total_size += len(content)
                    if total_size > total_limit:
                        raise HTTPException(
                            status_code=413,
                            detail="La taille totale des fichiers dépasse la limite autorisée.",
                        )
                    memory_uploads[modality] = _MemoryUpload(
                        name=upload.filename or f"{modality}.nii",
                        content=content,
                    )
                if reference is not None:
                    content = await _read_limited(reference, file_limit)
                    total_size += len(content)
                    if total_size > total_limit:
                        raise HTTPException(
                            status_code=413,
                            detail="La taille totale des fichiers dépasse la limite autorisée.",
                        )
                    memory_reference = _MemoryUpload(
                        name=reference.filename or "reference.nii",
                        content=content,
                    )
                else:
                    memory_reference = None
            finally:
                for upload in uploads:
                    if upload is not None:
                        await upload.close()
            loaded_patient = load_nifti_uploads(
                memory_uploads, segmentation_upload=memory_reference
            )
    except HTTPException:
        raise
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail="Patient indisponible.") from exc
    except (OSError, ValueError, RuntimeError) as exc:
        raise HTTPException(
            status_code=422,
            detail=f"Les données fournies ne sont pas compatibles : {exc}",
        ) from exc

    try:
        job = manager.submit(loaded_patient, model_id)
    except JobCapacityError as exc:
        raise HTTPException(
            status_code=429,
            detail="La file d'inférence est pleine. Réessayez lorsque la tâche en cours sera terminée.",
        ) from exc
    return _job_response(job)


@router.get("/segmentations/{job_id}", response_model=JobResponse)
def segmentation_status(job_id: str, request: Request) -> JobResponse:
    job = request.app.state.job_manager.get(job_id)
    if job is None:
        raise HTTPException(status_code=404, detail="Tâche inconnue ou expirée.")
    return _job_response(job)


@router.get("/segmentations/{job_id}/slices/{slice_index}/modalities.png")
def segmentation_modalities_preview(
    job_id: str, slice_index: int, request: Request
) -> Response:
    job = request.app.state.job_manager.get(job_id)
    if job is None:
        raise HTTPException(status_code=404, detail="Tâche inconnue ou expirée.")
    try:
        content = render_patient_preview(job.patient, slice_index)
    except IndexError as exc:
        raise HTTPException(status_code=404, detail="Coupe indisponible.") from exc
    except ValueError as exc:
        raise HTTPException(
            status_code=422, detail="La prévisualisation des modalités a échoué."
        ) from exc
    return Response(
        content=content,
        media_type="image/png",
        headers={"Cache-Control": "private, max-age=60"},
    )


@router.get("/segmentations/{job_id}/slices/{slice_index}/reference.png")
def segmentation_reference_preview(
    job_id: str, slice_index: int, request: Request
) -> Response:
    job = request.app.state.job_manager.get(job_id)
    if job is None:
        raise HTTPException(status_code=404, detail="Tâche inconnue ou expirée.")
    try:
        content = render_reference_preview(job.patient, slice_index)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail="Segmentation de référence absente.") from exc
    except IndexError as exc:
        raise HTTPException(status_code=404, detail="Coupe indisponible.") from exc
    return Response(
        content=content,
        media_type="image/png",
        headers={"Cache-Control": "private, max-age=60"},
    )


@router.get("/segmentations/{job_id}/slices/{slice_index}/preview.png")
def segmentation_preview(
    job_id: str, slice_index: int, request: Request
) -> Response:
    job = request.app.state.job_manager.get(job_id)
    if job is None:
        raise HTTPException(status_code=404, detail="Tâche inconnue ou expirée.")
    if job.status != "succeeded" or job.prediction is None:
        raise HTTPException(status_code=409, detail="La segmentation n'est pas terminée.")
    try:
        content = render_prediction_preview(job.patient, job.prediction, slice_index)
    except IndexError as exc:
        raise HTTPException(status_code=404, detail="Coupe indisponible.") from exc
    except ValueError as exc:
        raise HTTPException(
            status_code=500, detail="La prévisualisation du résultat a échoué."
        ) from exc
    return Response(
        content=content,
        media_type="image/png",
        headers={"Cache-Control": "private, max-age=60"},
    )


@router.get(
    "/segmentations/{job_id}/download",
    name="download_segmentation",
)
def download_segmentation(job_id: str, request: Request) -> StreamingResponse:
    try:
        content, filename, media_type = request.app.state.job_manager.download(job_id)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail="Tâche inconnue ou expirée.") from exc
    except RuntimeError as exc:
        raise HTTPException(status_code=409, detail="La segmentation n'est pas terminée.") from exc
    encoded_filename = quote(filename)
    return StreamingResponse(
        BytesIO(content),
        media_type=media_type,
        headers={
            "Content-Disposition": f"attachment; filename*=UTF-8''{encoded_filename}",
            "Cache-Control": "no-store",
        },
    )
