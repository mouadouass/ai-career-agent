import streamlit as st
from api_client import list_jobs

st.title("💼 Offres")

c1, c2 = st.columns(2)
keyword = c1.text_input("Mot-clé (ex. Data, DevOps)")
city = c2.text_input("Ville (ex. Casablanca)")

try:
    jobs = list_jobs(keyword or None, city or None)
except Exception as e:
    st.error(f"API injoignable : {e}")
    st.stop()

st.write(f"{len(jobs)} offre(s)")
for j in jobs:
    badge = "🧪 FICTIVE" if j["origin"] == "fictive" else "✅ RÉELLE"
    with st.expander(f"{j['title']} - {j['company']} ({j.get('city') or '?'})  [{badge}]"):
        st.write(j["description"])
        st.write("**Obligatoires :** " + (", ".join(j["required_skills"]) or "-"))
        st.write("**Souhaitées :** " + (", ".join(j["nice_to_have_skills"]) or "-"))
        st.caption(f"Source : {j['source']}")
        if j.get("url"):
            st.link_button("Voir l'annonce", j["url"])