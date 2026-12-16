import streamlit as st


def render_header(title: str, description: str, eyebrow: str = "NEUROSEG") -> None:
    st.markdown(
        f"""
        <div class="page-header">
          <div class="eyebrow">{eyebrow}</div>
          <h1>{title}</h1>
          <p class="page-description">{description}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )
