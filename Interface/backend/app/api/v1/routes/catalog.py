"""Read-only model, patient, and experiment endpoints."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException, Request, Response

from webapp.streamlit_legacy.config import CLASS_NAMES, MODALITIES

from ....schemas import (
    ComparisonResponse,
    HealthResponse,
    ModelsResponse,
    PatientDetail,
    PatientsResponse,
)
from ....services import catalog
from ....services.rendering import render_patient_preview, render_reference_preview

router = APIRouter()


@router.get("/health", response_model=HealthResponse)
def health(request: Request) -> HealthResponse:
    settings = request.app.state.backend_settings
    return HealthResponse(
        status="ok",
        service="NeuroSeg API",
        api_version="v1",
        patient_catalog_available=settings.project.patients_dir.is_dir(),
    )


@router.get("/models", response_model=ModelsResponse)
def models(request: Request) -> ModelsResponse:
    entries = catalog.model_entries(request.app.state.backend_settings.project)
    return ModelsResponse(models=entries)


@router.get("/patients", response_model=PatientsResponse)
def patients(request: Request) -> PatientsResponse:
    try:
        entries = catalog.patient_list(request.app.state.backend_settings.project)
    except FileNotFoundError as exc:
        raise HTTPException(
            status_code=503, detail="Le catalogue de patients n'est pas disponible."
        ) from exc
    return PatientsResponse(patients=entries, total=len(entries))


@router.get("/patients/{patient_id}", response_model=PatientDetail)
def patient(patient_id: str, request: Request) -> PatientDetail:
    try:
        details = catalog.patient_info(
            request.app.state.backend_settings.project, patient_id
        )
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail="Patient indisponible.") from exc
    except (OSError, ValueError) as exc:
        raise HTTPException(
            status_code=422, detail="Le fichier patient local n'est pas conforme."
        ) from exc
    return PatientDetail(**details)


@router.get("/patients/{patient_id}/slices/{slice_index}/preview.png")
def patient_preview(patient_id: str, slice_index: int, request: Request) -> Response:
    try:
        loaded = catalog.load_patient(
            request.app.state.backend_settings.project, patient_id
        )
        content = render_patient_preview(loaded, slice_index)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail="Patient indisponible.") from exc
    except IndexError as exc:
        raise HTTPException(status_code=404, detail="Coupe indisponible.") from exc
    except (OSError, ValueError) as exc:
        raise HTTPException(
            status_code=422, detail="La prévisualisation du patient a échoué."
        ) from exc
    return Response(
        content=content,
        media_type="image/png",
        headers={"Cache-Control": "private, max-age=60"},
    )


@router.get("/patients/{patient_id}/slices/{slice_index}/reference.png")
def patient_reference(
    patient_id: str, slice_index: int, request: Request
) -> Response:
    try:
        loaded = catalog.load_patient(
            request.app.state.backend_settings.project, patient_id
        )
        content = render_reference_preview(loaded, slice_index)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail="Segmentation de référence absente.") from exc
    except IndexError as exc:
        raise HTTPException(status_code=404, detail="Coupe indisponible.") from exc
    except (OSError, ValueError) as exc:
        raise HTTPException(
            status_code=422, detail="La prévisualisation de référence a échoué."
        ) from exc
    return Response(
        content=content,
        media_type="image/png",
        headers={"Cache-Control": "private, max-age=60"},
    )


@router.get("/results/comparison", response_model=ComparisonResponse)
def comparison(request: Request) -> ComparisonResponse:
    try:
        summary = catalog.comparison(
            request.app.state.backend_settings.project
        )
    except (OSError, ValueError) as exc:
        raise HTTPException(
            status_code=503,
            detail="Les résultats expérimentaux ne sont pas disponibles.",
        ) from exc
    return ComparisonResponse(**summary)
