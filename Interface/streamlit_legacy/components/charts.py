import plotly.graph_objects as go


METRIC_LABELS = {
    "Accuracy": "Exactitude",
    "Dice_WT": "Dice · WT",
    "Dice_TC": "Dice · TC",
    "Dice_ET": "Dice · ET",
    "IoU_WT": "IoU · WT",
    "IoU_TC": "IoU · TC",
    "IoU_ET": "IoU · ET",
    "Sensitivity_WT": "Sensibilité · WT",
    "Sensitivity_TC": "Sensibilité · TC",
    "Sensitivity_ET": "Sensibilité · ET",
}


def comparison_chart(rows, metrics: tuple[str, ...], title: str):
    indexed = {row["metric"]: row for row in rows}
    selected = [indexed[name] for name in metrics]
    figure = go.Figure()
    figure.add_bar(
        name="CNN 2D",
        x=[METRIC_LABELS[row["metric"]] for row in selected],
        y=[row["CNN 2D"] for row in selected],
        marker_color="#aab6d1",
        marker_line_color="#ffffff",
        marker_line_width=1,
        hovertemplate="%{x}<br>CNN 2D : %{y:.4f}<extra></extra>",
    )
    figure.add_bar(
        name="U-Net 2D",
        x=[METRIC_LABELS[row["metric"]] for row in selected],
        y=[row["U-Net 2D"] for row in selected],
        marker_color="#4b63e6",
        marker_line_color="#ffffff",
        marker_line_width=1,
        hovertemplate="%{x}<br>U-Net 2D : %{y:.4f}<extra></extra>",
    )
    figure.update_layout(
        title=title,
        barmode="group",
        template="plotly_white",
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font={
            "family": "Inter, Segoe UI, -apple-system, BlinkMacSystemFont, sans-serif",
            "color": "#253653",
            "size": 12,
        },
        margin={"l": 30, "r": 20, "t": 70, "b": 45},
        legend={"orientation": "h", "y": 1.15, "x": 0, "font": {"size": 11}},
        yaxis={
            "range": [0, 1],
            "title": "Score",
            "gridcolor": "#e9edf5",
            "zerolinecolor": "#d9e0ec",
            "tickformat": ".0%",
        },
        xaxis={"showgrid": False, "linecolor": "#e3e8f0"},
        height=380,
        bargap=0.28,
        bargroupgap=0.12,
        hoverlabel={"bgcolor": "#ffffff", "bordercolor": "#dce3f0", "font": {"color": "#17243b"}},
    )
    return figure
