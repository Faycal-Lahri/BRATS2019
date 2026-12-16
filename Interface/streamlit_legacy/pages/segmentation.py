from pathlib import Path
import hashlib

import numpy as np
import streamlit as st

from components.charts import METRIC_LABELS
from components.header import render_header
from components.image_viewer import render_modality_grid, render_prediction_views
from config import get_settings
from core.inference import predict_volume
from core.metrics import evaluate_segmentation
from core.model_loader import load_keras_model
from core.postprocessing import prediction_download
from core.preprocessing import (
    PatientData,
    load_external_npz,
    load_internal_patient,
    load_nifti_uploads,
    load_numpy_uploads,
)
from core.results import available_patient_ids, load_comparison_metrics


@st.cache_resource(show_spinner=False)
def _cached_model(path: str, modified_ns: int):
    return load_keras_model(Path(path))


@st.cache_data(max_entries=8, show_spinner=False)
def _cached_project_patient(path: str, modified_ns: int) -> PatientData:
    return load_internal_patient(Path(path))


def _upload_data(settings) -> PatientData | None:
    mode = st.radio(
        "Format d'import",
        ("Archive NPZ prétraitée", "Volumes NIfTI", "Volumes NumPy"),
        horizontal=True,
        key="external_upload_type",
    )
    if mode == "Archive NPZ prétraitée":
        uploaded = st.file_uploader(
            "Sélectionner une archive NPZ",
            type=["npz"],
            help="L'archive doit contenir les images prétraitées de forme (Z, 240, 240, 4).",
            key="external_npz",
        )
        if uploaded is None:
            return None
        content = uploaded.getvalue()
        try:
            patient = load_external_npz(content, uploaded.name)
        except (OSError, ValueError, RuntimeError) as exc:
            st.error(f"Archive non valide : {exc}")
            return None
        patient.source_id = hashlib.sha256(content).hexdigest()
        return patient

    suffixes = ["nii", "nii.gz"] if mode == "Volumes NIfTI" else ["npy"]
    uploads = {}
    columns = st.columns(4)
    for column, modality in zip(columns, ("T1", "T1ce", "T2", "FLAIR")):
        with column:
            uploads[modality] = st.file_uploader(
                modality,
                type=suffixes,
                key=f"external_{mode}_{modality}",
            )
    segmentation_upload = st.file_uploader(
        "Masque de référence (facultatif)",
        type=suffixes,
        key=f"external_{mode}_segmentation",
    )
    if any(uploads[modality] is None for modality in uploads):
        return None

    try:
        if mode == "Volumes NIfTI":
            patient = load_nifti_uploads(uploads, segmentation_upload)
        else:
            patient = load_numpy_uploads(uploads, segmentation_upload)
    except (OSError, ValueError, RuntimeError) as exc:
        st.error(f"Volumes non valides : {exc}")
        return None

    hasher = hashlib.sha256()
    for modality in ("T1", "T1ce", "T2", "FLAIR"):
        hasher.update(uploads[modality].getvalue())
    if segmentation_upload is not None:
        hasher.update(segmentation_upload.getvalue())
    patient.source_id = hasher.hexdigest()
    return patient


def _project_patient(settings) -> PatientData | None:
    try:
        identifiers = available_patient_ids(settings.patients_dir)
    except FileNotFoundError as exc:
        st.error(str(exc))
        return None
    if not identifiers:
        st.error(f"Aucun patient NPZ prétraité trouvé dans {settings.patients_dir}.")
        return None
    patient_id = st.selectbox("Patient de la cohorte", identifiers)
    path = settings.patients_dir / f"{patient_id}.npz"
    try:
        patient = _cached_project_patient(
            str(path.resolve()), path.stat().st_mtime_ns
        )
    except (OSError, ValueError) as exc:
        st.error(f"Impossible de charger le patient : {exc}")
        return None
    patient.source_id = f"{path.resolve()}:{path.stat().st_mtime_ns}"
    return patient


def _default_slice(patient: PatientData) -> int:
    if patient.masks is None:
        return len(patient.images) // 2
    tumor_slices = np.count_nonzero(patient.masks, axis=(1, 2))
    return int(np.argmax(tumor_slices)) if np.any(tumor_slices) else len(patient.images) // 2


def _model_description(model_name: str, settings) -> str:
    if model_name == "CNN 2D":
        return "Réseau convolutionnel de référence · entrée 240 × 240 × 4."
    try:
        rows = load_comparison_metrics(settings)
    except (FileNotFoundError, ValueError):
        return "Encodeur-décodeur 2D avec connexions de saut."
    improvements = sum(row["U-Net 2D"] > row["CNN 2D"] for row in rows)
    return (
        "Encodeur-décodeur 2D avec connexions de saut. "
        "Dans les résultats moyens disponibles, ses scores sont supérieurs sur "
        f"{improvements}/{len(rows)} métriques. Cela ne préjuge pas du résultat "
        "sur un cas individuel ou externe."
    )


def _render_results(
    patient: PatientData,
    predictions: np.ndarray,
    slice_index: int,
    model_name: str,
) -> None:
    st.subheader("Résultat de segmentation")
    region = st.selectbox(
        "Région à visualiser",
        ("Toutes les classes", "WT · Tumeur entière", "TC · Cœur tumoral", "ET · Tumeur rehaussée"),
        key=f"region_{patient.source_id}_{model_name}",
    )
    region_key = {
        "WT · Tumeur entière": "WT",
        "TC · Cœur tumoral": "TC",
        "ET · Tumeur rehaussée": "ET",
    }.get(region)
    render_prediction_views(
        patient.images[slice_index],
        predictions[slice_index],
        slice_index + patient.z_start,
        region_key,
    )

    counts = np.bincount(predictions.reshape(-1), minlength=4)
    st.markdown("#### Répartition des classes prédites")
    columns = st.columns(4)
    for column, label, name in zip(
        columns, range(4), ("Fond", "NCR/NET", "Œdème (ED)", "Tumeur rehaussée (ET)")
    ):
        column.metric(name, f"{int(counts[label]):,}".replace(",", " "))

    if patient.masks is not None:
        st.markdown("#### Mesures sur ce volume")
        metrics = evaluate_segmentation(patient.masks, predictions)
        st.dataframe(
            [
                {"Métrique": METRIC_LABELS.get(name, name), "Valeur": value}
                for name, value in metrics.items()
            ],
            hide_index=True,
            width="stretch",
            column_config={"Valeur": st.column_config.NumberColumn(format="%.4f")},
        )
        st.caption(
            "Mesures calculées par rapport à la segmentation de référence fournie. "
            "Elles ne constituent pas une validation clinique."
        )
    else:
        st.info(
            "Aucun masque de référence n'est disponible pour cette entrée ; "
            "aucune métrique patient n'est calculée."
        )

    try:
        content, filename, mime = prediction_download(predictions, patient)
    except (OSError, RuntimeError, ValueError) as exc:
        st.error(f"Export indisponible : {exc}")
    else:
        st.download_button(
            "Télécharger la segmentation prédite",
            data=content,
            file_name=filename,
            mime=mime,
            type="primary",
        )


def render() -> None:
    settings = get_settings()
    render_header(
        "Espace de segmentation",
        "Choisissez une cohorte ou importez des volumes compatibles, puis examinez les sorties du modèle.",
        "ANALYSE INTERACTIVE",
    )

    st.markdown(
        """
        <div class="workflow-steps">
          <div class="workflow-step active"><strong>1</strong> Données</div>
          <div class="workflow-step"><strong>2</strong> Modalités</div>
          <div class="workflow-step"><strong>3</strong> Segmentation</div>
          <div class="workflow-step"><strong>4</strong> Résultats</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.markdown('<div class="section-kicker">01 · CONFIGURER L’ANALYSE</div>', unsafe_allow_html=True)
    model_name = st.selectbox("Modèle de segmentation", ("U-Net 2D", "CNN 2D"))
    st.caption(_model_description(model_name, settings))
    st.info(
        "Démonstration expérimentale uniquement — les prédictions ne sont pas un diagnostic médical."
    )

    source = st.radio(
        "Source des données",
        ("Patient de la cohorte prétraitée", "Importer des volumes"),
        horizontal=True,
    )
    if source == "Patient de la cohorte prétraitée":
        patient = _project_patient(settings)
    else:
        with st.expander("Formats et contraintes d'import", expanded=True):
            st.write(
                "Un NPZ doit déjà contenir des images prêtes pour le modèle. Pour "
                "NIfTI/NumPy, fournissez quatre volumes 3D co-enregistrés de forme "
                "(240, 240, 155), dans l'ordre T1, T1ce, T2, FLAIR. Aucune correction "
                "de géométrie, aucun recalage ni rééchantillonnage n'est appliqué."
            )
        patient = _upload_data(settings)

    if patient is None:
        with st.container(border=True):
            st.markdown("#### Ajoutez un jeu de données pour commencer")
            st.write(
                "Choisissez un patient prétraité de la cohorte ou importez les quatre "
                "modalités requises. Une segmentation de référence est facultative."
            )
        return

    st.caption(
        f"Patient : {patient.patient_id} · Volume traité : {patient.images.shape} · "
        "Canaux : T1, T1ce, T2, FLAIR"
    )
    slice_index = st.slider(
        "Explorer une coupe axiale",
        min_value=0,
        max_value=len(patient.images) - 1,
        value=_default_slice(patient),
        key=f"slice_{patient.source_id}",
    )
    st.markdown('<div class="section-kicker">02 · EXPLORER LES MODALITÉS</div>', unsafe_allow_html=True)
    render_modality_grid(patient.images, slice_index)

    model_path = settings.model_path(model_name)
    if not model_path.is_file():
        st.error(f"Checkpoint du modèle introuvable : {model_path}")
    run_clicked = st.button(
        "Lancer la segmentation",
        type="primary",
        disabled=not model_path.is_file(),
        width="stretch",
    )
    result_key = (patient.source_id, model_name)
    if run_clicked:
        progress_bar = st.progress(0, text="Chargement du modèle et préparation…")
        try:
            modified_ns = model_path.stat().st_mtime_ns
            model = _cached_model(str(model_path.resolve()), modified_ns)
            predictions = predict_volume(
                patient.images,
                model,
                batch_size=2,
                progress=lambda value: progress_bar.progress(
                    value, text=f"Segmentation en cours : {value:.0%}"
                ),
            )
        except (FileNotFoundError, OSError, RuntimeError, ValueError) as exc:
            st.error(f"La segmentation a échoué : {exc}")
        else:
            st.session_state["neuroseg_prediction"] = {
                "key": result_key,
                "prediction": predictions,
            }
            progress_bar.progress(1.0, text="Inférence terminée.")

    saved = st.session_state.get("neuroseg_prediction")
    if saved is not None and saved.get("key") == result_key:
        _render_results(
            patient,
            saved["prediction"],
            slice_index,
            model_name,
        )
