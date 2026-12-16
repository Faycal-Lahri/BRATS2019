from pathlib import Path

import streamlit as st


_STYLE_PATH = Path(__file__).resolve().parents[1] / "styles" / "main.css"


def render_sidebar() -> None:
    with st.sidebar:
        st.markdown(
            """
            <div class="brand-lockup">
                <div class="brand-mark">N</div>
                <div>
                    <div class="brand-name">NeuroSeg</div>
                    <div class="brand-subtitle">Analyse d'IRM cérébrales</div>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        st.divider()
        st.markdown(
            """
            <div class="sidebar-note">
              <span class="sidebar-note-dot"></span>
              <div>
                <strong>BraTS 2019</strong>
                <span>Prototype pédagogique · non clinique</span>
              </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    css = _STYLE_PATH.read_text(encoding="utf-8")
    st.markdown(f"<style>{css}</style>", unsafe_allow_html=True)
