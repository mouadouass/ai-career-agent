from pathlib import Path

from langgraph.graph import END, START, StateGraph

from backend.agent.router import classify_intent
from backend.agent.state import AgentState
from backend.agent.tools import (
    analyze_cv,
    analyze_skills,
    build_roadmap,
    match_profile,
    search_jobs,
)

NEEDS_CV = {"analyze_cv", "find_jobs", "skills_gap", "roadmap"}


def _get(obj, *names, default=None):
    """Retourne le premier attribut existant (tolérant aux noms de champs)."""
    for n in names:
        if hasattr(obj, n) and getattr(obj, n) is not None:
            return getattr(obj, n)
    return default


# ---------- Nœuds ----------

def route(state: AgentState) -> dict:
    return {"intent": str(classify_intent(state["message"]))}


def load_profile(state: AgentState) -> dict:
    try:
        return {"profile": analyze_cv(state["pdf_path"])}
    except Exception as e:  # CV illisible, PDF scanné, LLM indisponible...
        return {"answer": f"Impossible d'analyser le CV : {e}"}


def find_jobs(state: AgentState) -> dict:
    jobs = search_jobs()
    matches = match_profile(state["profile"], jobs, top_n=3)
    return {"jobs": jobs, "matches": matches}


def skills_gap(state: AgentState) -> dict:
    jobs = search_jobs()
    matches = match_profile(state["profile"], jobs, top_n=3)
    top_jobs = [m.job for m in matches if hasattr(m, "job")] or jobs[:3]
    gaps = [analyze_skills(state["profile"], j) for j in top_jobs]
    return {"jobs": jobs, "matches": matches, "gaps": gaps}


def roadmap(state: AgentState) -> dict:
    jobs = search_jobs()
    return {"jobs": jobs, "roadmap": build_roadmap(state["profile"], jobs, top_n=5)}


def respond(state: AgentState) -> dict:
    if state.get("answer"):  # erreur déjà formulée par un nœud
        return {}

    intent = state.get("intent", "other")

    if intent == "other":
        return {"answer": "Je suis un assistant de carrière : je peux analyser ton CV, "
                          "chercher des stages, identifier tes compétences manquantes "
                          "et construire une roadmap. Je ne peux pas répondre à cette demande."}

    if intent in NEEDS_CV and not state.get("pdf_path"):
        return {"answer": "Dépose d'abord ton CV (PDF) pour que je puisse t'aider."}

    parts = []
    profile = state.get("profile")

    if intent == "analyze_cv" and profile:
        skills = _get(profile, "technical_skills", "skills", default=[])
        parts.append("Compétences détectées : " + (", ".join(skills) or "aucune"))

    if state.get("matches") and intent in {"find_jobs", "skills_gap"}:
        parts.append("Meilleures offres :")
        for i, m in enumerate(state["matches"], 1):
            job = _get(m, "job")
            title = _get(job, "title", default="Offre") if job else "Offre"
            company = _get(job, "company", default="") if job else ""
            score = _get(m, "score", "final_score", "total_score", default="?")
            parts.append(f"  {i}. {title} - {company} : {score}")

    if state.get("gaps"):
        parts.append("Compétences manquantes :")
        for g in state["gaps"]:
            missing = _get(g, "missing", "missing_skills", default=[])
            parts.append("  - " + (", ".join(missing) or "aucune"))

    if state.get("roadmap"):
        parts.append("Roadmap :")
        for i, item in enumerate(state["roadmap"], 1):
            skill = _get(item, "skill", "name", default="?")
            prio = _get(item, "priority", default="")
            parts.append(f"  {i}. {skill} {f'({prio})' if prio else ''}")

    return {"answer": "\n".join(parts) or "Aucun résultat."}


# ---------- Arêtes conditionnelles ----------

def after_route(state: AgentState) -> str:
    intent = state["intent"]
    if intent not in NEEDS_CV or not state.get("pdf_path"):
        return "respond"
    return "load_profile"


def after_profile(state: AgentState) -> str:
    if state.get("answer"):  # erreur au chargement
        return "respond"
    return {
        "find_jobs": "find_jobs",
        "skills_gap": "skills_gap",
        "roadmap": "roadmap",
    }.get(state["intent"], "respond")


# ---------- Assemblage ----------

def build_graph():
    g = StateGraph(AgentState)
    g.add_node("route", route)
    g.add_node("load_profile", load_profile)
    g.add_node("find_jobs", find_jobs)
    g.add_node("skills_gap", skills_gap)
    g.add_node("roadmap", roadmap)
    g.add_node("respond", respond)

    g.add_edge(START, "route")
    g.add_conditional_edges("route", after_route, ["load_profile", "respond"])
    g.add_conditional_edges(
        "load_profile", after_profile,
        ["find_jobs", "skills_gap", "roadmap", "respond"],
    )
    for n in ("find_jobs", "skills_gap", "roadmap"):
        g.add_edge(n, "respond")
    g.add_edge("respond", END)
    return g.compile()


def run_agent(message: str, pdf_path: str | None = None) -> dict:
    return build_graph().invoke({"message": message, "pdf_path": pdf_path or ""})


if __name__ == "__main__":
    pdfs = sorted(Path("data/cvs").glob("*.pdf"))
    pdf = str(pdfs[0]) if pdfs else ""
    print("CV utilisé :", pdf or "aucun")
    for q in [
        "Analyse mon CV.",
        "Trouve-moi des stages adaptés à mon profil.",
        "Quelles compétences me manquent pour devenir AI Engineer ?",
        "Construis-moi une roadmap pour trouver un stage en Data Engineering.",
        "Quel temps fait-il demain ?",
    ]:
        print(f"\n>>> {q}")
        print(run_agent(q, pdf)["answer"])
    print("\n>>> (sans CV) Trouve-moi des stages.")
    print(run_agent("Trouve-moi des stages.")["answer"])