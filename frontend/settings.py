import streamlit as st


def sidebar_settings() -> tuple[str, bool]:
    st.sidebar.header("Réglages")
    demo = st.sidebar.toggle("Mode démo (offres fictives)", value=False, key="demo")
    country = st.sidebar.radio(
        "Pays", ["MA", "FR"], key="country",
        format_func=lambda c: {"MA": "Maroc", "FR": "France"}[c],
    )
    return country, demo