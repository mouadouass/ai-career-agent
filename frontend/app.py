import streamlit as st

st.set_page_config(page_title="AI Career Agent", page_icon="🎓", layout="wide")

st.title("🎓 AI Career Agent")
st.write(
    "Assistant de carrière pour étudiants : analyse de CV, offres de stage, "
    "compétences manquantes et roadmap. Tout s'exécute en local."
)

if st.session_state.get("cv_id"):
    st.success("CV chargé. Tu peux utiliser l'assistant.")
else:
    st.info("Commence par la page **Mon CV** (menu à gauche) pour importer ton CV.")

st.caption("Les offres de la base sont des exemples fictifs, clairement indiqués comme tels.")