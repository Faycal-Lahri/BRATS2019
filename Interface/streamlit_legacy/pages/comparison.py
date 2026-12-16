import streamlit as st

from components.charts import METRIC_LABELS, comparison_chart
from components.header import render_header
from config import get_settings
from core.results import load_comparison_metrics, test_patient_count


def render() -> None:
    settings = get_settings()
    render_header(
        "Comparer les modèles",
        "Explorez les métriques calculées sur le même jeu de test : les checkpoints ne sont pas réentraînés ici.",
        "RÉSULTATS EXPÉRIMENTAUX",
    )

    try:
        rows = load_comparison_metrics(settings)
    except (FileNotFoundError, ValueError) as exc:
        st.error(f"Impossible de charger la comparaison : {exc}")
        return

    table_rows = [
        {
            "Métrique": METRIC_LABELS.get(
                row["metric"], row["metric"].replace("_", " · ")
            ),
            "CNN 2D": row["CNN 2D"],
            "U-Net 2D": row["U-Net 2D"],
            "Écart": row["U-Net 2D"] - row["CNN 2D"],
        }
        for row in rows
    ]
    st.dataframe(
        table_rows,
        hide_index=True,
        width="stretch",
        column_config={
            "CNN 2D": st.column_config.NumberColumn(format="%.4f"),
            "U-Net 2D": st.column_config.NumberColumn(format="%.4f"),
            "Écart": st.column_config.NumberColumn(format="%+.4f"),
        },
    )

    st.subheader("Comparer par famille de métriques")
    tabs = st.tabs(["Dice", "IoU", "Sensibilité", "Exactitude"])
    chart_groups = (
        (("Dice_WT", "Dice_TC", "Dice_ET"), "Coefficients Dice"),
        (("IoU_WT", "IoU_TC", "IoU_ET"), "Intersection sur Union"),
        (
            ("Sensitivity_WT", "Sensitivity_TC", "Sensitivity_ET"),
            "Sensibilité par région",
        ),
        (("Accuracy",), "Exactitude globale"),
    )
    for tab, (names, title) in zip(tabs, chart_groups):
        with tab:
            st.plotly_chart(
                comparison_chart(rows, names, title),
                width="stretch",
                config={"displayModeBar": False},
            )

    differences = sum(row["U-Net 2D"] > row["CNN 2D"] for row in rows)
    dice_et = next(row for row in rows if row["metric"] == "Dice_ET")
    sensitivity_et = next(
        row for row in rows if row["metric"] == "Sensitivity_ET"
    )
    patient_count = test_patient_count(settings)
    st.subheader("À retenir")
    col1, col2, col3 = st.columns(3)
    col1.metric("Métriques avec moyenne U-Net supérieure", f"{differences}/{len(rows)}")
    col2.metric(
        "Dice ET",
        f"{dice_et['U-Net 2D']:.4f}",
        delta=f"{dice_et['U-Net 2D'] - dice_et['CNN 2D']:+.4f}",
    )
    col3.metric(
        "Sensibilité ET",
        f"{sensitivity_et['U-Net 2D']:.4f}",
        delta=f"{sensitivity_et['U-Net 2D'] - sensitivity_et['CNN 2D']:+.4f}",
    )
    if patient_count:
        st.info(
            f"Les résultats comparatifs disponibles couvrent {patient_count} patients "
            "communs dans le jeu de test."
        )
    st.warning(
        "Les résultats présentés correspondent aux expériences réalisées sur le jeu "
        "de test BraTS 2019. Ils ne constituent pas une validation clinique."
    )
