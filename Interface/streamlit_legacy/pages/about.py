import streamlit as st

from components.header import render_header
from config import MODALITIES


def render() -> None:
    render_header(
        "À propos du projet",
        "Les données, les modèles et les précautions qui encadrent cette démonstration.",
        "REPÈRES SCIENTIFIQUES",
    )

    left, right = st.columns(2, gap="large")
    with left:
        st.markdown(
            """
            <section class="about-card">
              <div class="section-kicker">01 · DONNÉES</div>
              <h3>BraTS 2019</h3>
              <p>
                Une collection de volumes IRM multimodaux accompagnés de masques de
                référence. Chaque séquence apporte un contraste différent pour
                caractériser les tissus cérébraux.
              </p>
              <div class="model-tags">
                <span class="model-tag">T1</span>
                <span class="model-tag">T1ce</span>
                <span class="model-tag">T2</span>
                <span class="model-tag">FLAIR</span>
              </div>
            </section>
            """,
            unsafe_allow_html=True,
        )
    with right:
        st.markdown(
            """
            <section class="about-card">
              <div class="section-kicker">02 · PRÉTRAITEMENT</div>
              <h3>Entrées compatibles</h3>
              <p>
                Les modèles attendent quatre canaux dans l'ordre T1, T1ce, T2, FLAIR.
                Pour les volumes bruts, la normalisation Z-score est calculée sur les
                voxels non nuls, conformément au pipeline du projet.
              </p>
              <div class="model-tags">
                <span class="model-tag">240 × 240 pixels</span>
                <span class="model-tag">Coupes axiales 2D</span>
                <span class="model-tag">Grille BraTS</span>
              </div>
            </section>
            """,
            unsafe_allow_html=True,
        )

    st.subheader("Classes de segmentation")
    labels = st.columns(4, gap="medium")
    label_cards = (
        ("0", "Fond", "Tissu hors des régions tumorales", "label-background"),
        ("1", "NCR/NET", "Nécrose et tumeur non rehaussée", "label-ncr"),
        ("2", "Œdème · ED", "Région œdémateuse", "label-ed"),
        ("3", "Tumeur · ET", "Tumeur rehaussée", "label-et"),
    )
    for column, (value, title, description, class_name) in zip(labels, label_cards):
        with column:
            st.markdown(
                f"""
                <div class="label-card">
                  <span class="label-badge {class_name}">{value}</span>
                  <strong>{title}</strong>
                  <p>{description}</p>
                </div>
                """,
                unsafe_allow_html=True,
            )

    st.subheader("Régions évaluées")
    regions = st.columns(3, gap="medium")
    for column, (name, description, formula) in zip(
        regions,
        (
            ("WT · Whole Tumor", "Ensemble de la tumeur", "NCR/NET + ED + ET"),
            ("TC · Tumor Core", "Cœur tumoral", "NCR/NET + ET"),
            ("ET · Enhancing Tumor", "Tumeur rehaussée", "ET uniquement"),
        ),
    ):
        with column:
            st.markdown(
                f"""
                <div class="region-card">
                  <div class="region-card-title">{name}</div>
                  <div class="region-card-description">{description}</div>
                  <div class="region-card-formula">{formula}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )

    st.subheader("Parcours de l'inférence")
    st.markdown(
        """
        <div class="workflow-steps">
          <div class="workflow-step active"><strong>1</strong> Choisir un patient</div>
          <div class="workflow-step active"><strong>2</strong> Inspecter les modalités</div>
          <div class="workflow-step active"><strong>3</strong> Exécuter un checkpoint</div>
          <div class="workflow-step active"><strong>4</strong> Examiner et exporter</div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    st.caption(
        "CNN 2D et U-Net 2D sont chargés depuis les checkpoints existants. "
        "NeuroSeg ne déclenche aucun entraînement."
    )

    st.subheader("Limites et usage responsable")
    st.markdown(
        """
        <div class="callout-note">
          Cette interface est un prototype pédagogique destiné à l'exploration
          expérimentale. Elle ne pose pas de diagnostic et ne formule aucune
          recommandation médicale. Les volumes externes doivent être déjà
          co-enregistrés sur la grille attendue ; aucun recalage ou rééchantillonnage
          approximatif n'est effectué.
        </div>
        """,
        unsafe_allow_html=True,
    )
    st.caption(f"Modalités attendues : {', '.join(MODALITIES)}.")
