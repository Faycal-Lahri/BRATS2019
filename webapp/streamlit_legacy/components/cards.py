import streamlit as st


def render_stat_cards(items: list[tuple[str, str, str | None]]) -> None:
    for start in range(0, len(items), 3):
        columns = st.columns(3)
        for column, (label, value, help_text) in zip(columns, items[start : start + 3]):
            with column:
                st.metric(label=label, value=value, help=help_text)


def render_model_card(
    title: str,
    description: str,
    details: list[str],
    available: bool,
) -> None:
    with st.container(border=True):
        status = "Checkpoint disponible" if available else "Checkpoint introuvable"
        st.markdown(f'<div class="model-card-title">{title}</div>', unsafe_allow_html=True)
        st.markdown(
            f'<div class="model-card-description">{description}</div>',
            unsafe_allow_html=True,
        )
        tags = "".join(f'<span class="model-tag">{detail}</span>' for detail in details)
        st.markdown(f'<div class="model-tags">{tags}</div>', unsafe_allow_html=True)
        if available:
            st.markdown(f'<span class="status-good">{status}</span>', unsafe_allow_html=True)
        else:
            st.markdown(f'<span class="status-missing">{status}</span>', unsafe_allow_html=True)
