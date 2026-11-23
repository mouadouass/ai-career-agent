import streamlit as st
from settings import sidebar_settings

st.set_page_config(page_title="AI Career Agent", page_icon="🎓", layout="wide")
sidebar_settings()

st.title("🎓 AI Career Agent")
st.write(
    "Assistant de carrière pour étudiants : analyse de CV, vraies offres de stage, "
    "compétences manquantes et roadmap. L'IA tourne en local."
)

if st.session_state.get("cv_id"):
    st.success("CV chargé. Tu peux chercher des offres ou utiliser l'assistant.")
else:
    st.info("Commence par la page **Mon CV** (menu à gauche).")

st.caption("Offres réelles via Careerjet. Le mode démo utilise des offres fictives, clairement indiquées.")