import numpy as np
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import streamlit as st

from config import MODALITIES
from core.metrics import REGION_LABELS

_SEGMENTATION_COLORS = ("#111113", "#e5484d", "#30a46c", "#2997ff")
_LABEL_COLORSCALE = [
    [0.0, _SEGMENTATION_COLORS[0]],
    [1 / 3, _SEGMENTATION_COLORS[1]],
    [1 / 3, _SEGMENTATION_COLORS[1]],
    [2 / 3, _SEGMENTATION_COLORS[2]],
    [2 / 3, _SEGMENTATION_COLORS[2]],
    [1.0, _SEGMENTATION_COLORS[3]],
]


def render_modality_grid(images: np.ndarray, slice_index: int) -> None:
    image = images[slice_index]
    figure = make_subplots(
        rows=2,
        cols=2,
        subplot_titles=MODALITIES,
        horizontal_spacing=0.05,
        vertical_spacing=0.10,
    )
    for channel, modality in enumerate(MODALITIES):
        row, column = divmod(channel, 2)
        figure.add_trace(
            go.Heatmap(
                z=image[:, :, channel],
                colorscale="Gray",
                showscale=False,
                hovertemplate=f"{modality}<br>x=%{{x}} y=%{{y}}<br>intensité=%{{z:.3f}}<extra></extra>",
            ),
            row=row + 1,
            col=column + 1,
        )
        figure.update_xaxes(showticklabels=False, constrain="domain", row=row + 1, col=column + 1)
        figure.update_yaxes(
            showticklabels=False,
            autorange="reversed",
            scaleanchor=f"x{channel + 1 if channel else ''}",
            scaleratio=1,
            row=row + 1,
            col=column + 1,
        )
    figure.update_layout(
        template="plotly_white",
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        margin={"l": 5, "r": 5, "t": 45, "b": 5},
        height=590,
        showlegend=False,
    )
    st.plotly_chart(figure, width="stretch", config={"displayModeBar": False})


def render_prediction_views(
    image: np.ndarray,
    prediction: np.ndarray,
    slice_index: int,
    region: str | None,
) -> None:
    labels = REGION_LABELS.get(region)
    if labels is None:
        visible = prediction
    else:
        visible = np.where(np.isin(prediction, labels), prediction, 0)
    overlay = np.where(visible > 0, visible, np.nan)

    figure = make_subplots(
        rows=1,
        cols=3,
        subplot_titles=("IRM FLAIR", "Segmentation prédite", "Superposition"),
        horizontal_spacing=0.06,
    )
    figure.add_trace(
        go.Heatmap(z=image[:, :, 3], colorscale="Gray", showscale=False, hoverinfo="skip"),
        row=1,
        col=1,
    )
    figure.add_trace(
        go.Heatmap(
            z=visible,
            zmin=0,
            zmax=3,
            colorscale=_LABEL_COLORSCALE,
            showscale=False,
            hoverinfo="skip",
        ),
        row=1,
        col=2,
    )
    figure.add_trace(
        go.Heatmap(z=image[:, :, 3], colorscale="Gray", showscale=False, hoverinfo="skip"),
        row=1,
        col=3,
    )
    figure.add_trace(
        go.Heatmap(
            z=overlay,
            zmin=0,
            zmax=3,
            colorscale=_LABEL_COLORSCALE,
            opacity=0.62,
            showscale=False,
            hoverinfo="skip",
        ),
        row=1,
        col=3,
    )
    for column in range(1, 4):
        figure.update_xaxes(showticklabels=False, constrain="domain", row=1, col=column)
        figure.update_yaxes(
            showticklabels=False,
            autorange="reversed",
            scaleanchor=f"x{column if column > 1 else ''}",
            scaleratio=1,
            row=1,
            col=column,
        )
    figure.update_layout(
        template="plotly_white",
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        margin={"l": 5, "r": 5, "t": 45, "b": 5},
        height=390,
        showlegend=False,
        title=f"Coupe axiale {slice_index}",
    )
    st.plotly_chart(figure, width="stretch", config={"displayModeBar": False})
    st.markdown(
        """
        <div class="legend-row">
          <span><i class="swatch ncr"></i>NCR/NET</span>
          <span><i class="swatch edema"></i>Œdème (ED)</span>
          <span><i class="swatch et"></i>Tumeur rehaussée (ET)</span>
          <span class="legend-note">WT regroupe les trois régions tumorales</span>
        </div>
        """,
        unsafe_allow_html=True,
    )
