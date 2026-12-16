import streamlit as st

from components.cards import render_model_card, render_stat_cards
from components.charts import comparison_chart
from components.header import render_header
from config import MODALITIES, get_settings
from core.results import (
    available_patient_ids,
    load_comparison_metrics,
    read_patient_ids,
)


def _count(path):
    if not path.is_file():
        return "Non disponible"
    return str(len(read_patient_ids(path)))


def render() -> None:
    settings = get_settings()
    render_header(
        "NeuroSeg",
        "Un espace clair pour explorer les données, comparer les modèles et examiner les segmentations BraTS 2019.",
        "PLATEFORME D'EXPLORATION · BRATS 2019",
    )

    st.markdown(
        """
        <div class="hero-card">
          <div class="hero-kicker">IRM MULTIMODALES · SEGMENTATION 2D</div>
          <div class="hero-copy">
            Quatre séquences complémentaires, deux modèles entraînés et un parcours
            d'analyse conçu pour rendre chaque étape lisible.
          </div>
          <div class="hero-note">Les checkpoints sont utilisés tels quels · aucun réentraînement n'est lancé.</div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    st.link_button(
        "Ouvrir l'espace de segmentation",
        "/segmentation",
        type="primary",
        help="Choisir un patient et lancer l'inférence avec un modèle existant.",
    )

    model_count = sum(path.is_file() for path in (settings.cnn_model, settings.unet_model))
    try:
        total_patients = str(len(available_patient_ids(settings.patients_dir)))
    except FileNotFoundError:
        total_patients = "Non disponible"
    counts = [
        ("Patients prétraités", total_patients, "Nombre de fichiers NPZ disponibles"),
        ("Entraînement", _count(settings.train_csv), None),
        ("Validation", _count(settings.validation_csv), None),
        ("Test", _count(settings.test_csv), None),
        ("Modèles sauvegardés", f"{model_count}/2", "Checkpoints présents dans le projet"),
        ("Modalités IRM", str(len(MODALITIES)), "T1, T1ce, T2 et FLAIR"),
    ]
    st.subheader("Le projet en un coup d'œil")
    render_stat_cards(counts)

    st.subheader("Modèles disponibles")
    first, second = st.columns(2)
    with first:
        render_model_card(
            "CNN 2D",
            "Architecture convolutionnelle de référence, appliquée indépendamment à chaque coupe.",
            ["4 modalités", "4 classes", "Entrée 240 × 240"],
            settings.cnn_model.is_file(),
        )
    with second:
        render_model_card(
            "U-Net 2D",
            "Encodeur-décodeur avec connexions de saut pour préserver les détails anatomiques.",
            ["4 modalités", "4 classes", "Entrée 240 × 240"],
            settings.unet_model.is_file(),
        )

    st.subheader("Repères de performance")
    try:
        metrics = load_comparison_metrics(settings)
    except (FileNotFoundError, ValueError) as exc:
        st.warning(f"Résultats expérimentaux indisponibles : {exc}")
    else:
        selected = [
            row
            for row in metrics
            if row["metric"] in ("Accuracy", "Dice_WT", "Dice_TC", "Dice_ET")
        ]
        st.plotly_chart(
            comparison_chart(
                selected,
                ("Accuracy", "Dice_WT", "Dice_TC", "Dice_ET"),
                "Moyennes mesurées sur le jeu de test",
            ),
            width="stretch",
            config={"displayModeBar": False},
        )

    st.caption(
        "Les résultats affichés proviennent des CSV d'expérimentation du projet. "
        "Ils décrivent les expériences réalisées et ne constituent pas une validation clinique."
    )
