import streamlit as st
from api_client import ask_agent
from settings import sidebar_settings

country, demo = sidebar_settings()
st.title("🤖 Assistant carrière")

cv_id = st.session_state.get("cv_id")
if not cv_id:
    st.warning("Aucun CV chargé : importe-le d'abord dans **Mon CV**.")

st.session_state.setdefault("chat", [])

for msg in st.session_state["chat"]:
    with st.chat_message(msg["role"]):
        st.text(msg["content"])

if prompt := st.chat_input("Ex. : Trouve-moi des stages adaptés à mon profil."):
    st.session_state["chat"].append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.text(prompt)
    with st.chat_message("assistant"):
        with st.spinner("Réflexion..."):
            try:
                answer = ask_agent(prompt, cv_id, country, demo)["answer"]
            except Exception as e:
                answer = f"Erreur : {e}"
        st.text(answer)
    st.session_state["chat"].append({"role": "assistant", "content": answer})