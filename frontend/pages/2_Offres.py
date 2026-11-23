import streamlit as st
from api_client import ranked_jobs
from settings import sidebar_settings

country, demo = sidebar_settings()
st.title("💼 Offres")

cv_id = st.session_state.get("cv_id")
if not cv_id:
    st.warning("Importe d'abord ton CV dans **Mon CV**.")
    st.stop()

if st.button("Chercher des offres", type="primary"):
    with st.spinner("Recherche et classement..."):
        try:
            st.session_state["ranked"] = ranked_jobs(cv_id, country, demo)
        except Exception as e:
            st.error(str(e))

ranked = st.session_state.get("ranked")
if ranked is not None:
    kw = st.text_input("Filtrer (titre ou entreprise)")
    shown = [r for r in ranked
             if not kw or kw.lower() in (r["job"]["title"] + " " + r["job"]["company"]).lower()]
    st.write(f"{len(shown)} offre(s)")

    for item in shown:
        j, m = item["job"], item["match"]
        badge = "🧪 FICTIVE" if j["origin"] == "fictive" else "✅ RÉELLE"
        with st.container(border=True):
            st.subheader(j["title"])
            st.caption(f"{j['company']} · {j.get('city') or '?'} · "
                       f"{j.get('published_date') or 'date inconnue'} · {badge} · {j['source']}")
            st.write(f"**Compatibilité :** {item['verdict']}")
            if m["evaluable"]:
                c1, c2 = st.columns(2)
                c1.write("✅ " + (", ".join(m["matched_required"]) or "-"))
                c2.write("❌ " + (", ".join(m["missing_required"]) or "-"))
            if j.get("url"):
                st.link_button("Voir l'annonce", j["url"])