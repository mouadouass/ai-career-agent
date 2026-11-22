import streamlit as st
from api_client import analyze_cv

st.title("📄 Mon CV")

file = st.file_uploader("Importe ton CV (PDF textuel)", type=["pdf"])

if file and st.button("Analyser le CV", type="primary"):
    with st.spinner("Analyse en cours (1 à 2 minutes sur CPU)..."):
        try:
            result = analyze_cv(file.name, file.getvalue())
            st.session_state["cv_id"] = result["cv_id"]
            st.session_state["profile"] = result["profile"]
            st.session_state["chat"] = []
        except Exception as e:
            st.error(str(e))

profile = st.session_state.get("profile")
if profile:
    st.success("CV analysé.")
    col1, col2 = st.columns(2)
    with col1:
        st.subheader("Langages")
        st.write(", ".join(profile.get("programming_languages", [])) or "-")
        st.subheader("Compétences techniques")
        st.write(", ".join(profile.get("technical_skills", [])) or "-")
    with col2:
        st.subheader("Projets")
        for p in profile.get("projects", []):
            st.write(f"- {p}")
        st.subheader("Formation")
        for e in profile.get("education", []):
            st.write(f"- {e.get('degree', '?')}")