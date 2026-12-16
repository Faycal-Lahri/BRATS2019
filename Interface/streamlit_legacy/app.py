from pathlib import Path

import streamlit as st

from components.sidebar import render_sidebar
from pages import about, comparison, dashboard, segmentation


st.set_page_config(
    page_title="NeuroSeg · BraTS 2019",
    page_icon=str(Path(__file__).resolve().parent / "assets" / "logo.svg"),
    layout="wide",
    initial_sidebar_state="expanded",
)

navigation = st.navigation(
    [
        st.Page(
            dashboard.render,
            title="Accueil",
            icon=":material/dashboard:",
            url_path="dashboard",
            default=True,
        ),
        st.Page(
            segmentation.render,
            title="Segmentation",
            icon=":material/blur_on:",
            url_path="segmentation",
        ),
        st.Page(
            comparison.render,
            title="Comparaison des modèles",
            icon=":material/compare_arrows:",
            url_path="comparison",
        ),
        st.Page(
            about.render,
            title="À propos",
            icon=":material/info:",
            url_path="about",
        ),
    ],
    position="sidebar",
)

render_sidebar()
navigation.run()
