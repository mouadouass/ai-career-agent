from pathlib import Path

from langgraph.graph import END, START, StateGraph

from backend.agent.router import classify_intent
from backend.agent.state import AgentState
from backend.agent.targeting import detect_target, filter_jobs
from backend.agent.tools import (
    analyze_cv,
    analyze_skills,
    build_roadmap,
    get_jobs,
    match_profile,
)
from backend.services.skill_analyzer import aggregate_gaps
from backend.services.verdict import verdict

NEEDS_CV = {"analyze_cv", "find_jobs", "skills_gap", "roadmap"}


def _select_jobs(state: AgentState) -> tuple[list, str]:
    """Offres réelles (ou démo), filtrées selon le métier visé."""
    try:
        jobs = get_jobs(state["profile"], state.get("country", "MA"), state.get("demo", False))
    except Exception as e:
        return [], f"Impossible de récupérer les offres : {e}"
    if not jobs:
        return [], "Aucune offre trouvée pour le moment."

    prefix = "MODE DÉMO : offres fictives. " if state.get("demo") else ""
    target = detect_target(state["message"])
    if not target:
        return jobs, prefix
    label, terms = target
    filtered = filter_jobs(jobs, terms)
    if filtered:
        return filtered, prefix + f"Offres filtrées pour le métier visé : {label}."
    return jobs, prefix + (f"Aucune offre « {label} » trouvée. "
                           "Voici les offres les plus proches de ton profil.")


# ---------- Nœuds ----------

def route(state: AgentState) -> dict:
    return {"intent": str(classify_intent(state["message"]))}


def load_profile(state: AgentState) -> dict:
    try:
        return {"profile": analyze_cv(state["pdf_path"])}
    except Exception as e:
        return {"answer": f"Impossible d'analyser le CV : {e}"}


def find_jobs(state: AgentState) -> dict:
    jobs, note = _select_jobs(state)
    if not jobs:
        return {"answer": note}
    return {"jobs": jobs, "matches": match_profile(state["profile"], jobs, top_n=3), "note": note}


def skills_gap(state: AgentState) -> dict:
    profile = state["profile"]
    jobs, note = _select_jobs(state)
    if not jobs:
        return {"answer": note}
    matches = match_profile(profile, jobs, top_n=3)
    by_id = {j.id: j for j in jobs}
    top_jobs = [by_id[m.job_id] for m in matches if m.job_id in by_id]
    return {
        "jobs": jobs,
        "matches": matches,
        "gaps": [analyze_skills(profile, j) for j in top_jobs],
        "global_gaps": aggregate_gaps(profile, jobs)[:5],
        "note": note,
    }


def roadmap(state: AgentState) -> dict:
    jobs, note = _select_jobs(state)
    if not jobs:
        return {"answer": note}
    return {"jobs": jobs, "roadmap": build_roadmap(state["profile"], jobs, top_n=5), "note": note}


def respond(state: AgentState) -> dict:
    if state.get("answer"):
        return {}

    intent = state.get("intent", "other")

    if intent == "other":
        return {"answer": "Je suis un assistant de carrière : je peux analyser ton CV, "
                          "chercher des stages, identifier tes compétences manquantes "
                          "et construire une roadmap. Je ne peux pas répondre à cette demande."}

    if intent in NEEDS_CV and not state.get("pdf_path"):
        return {"answer": "Dépose d'abord ton CV (PDF) pour que je puisse t'aider."}

    parts = [state["note"]] if state.get("note") else []
    profile = state.get("profile")
    jobs_by_id = {j.id: j for j in state.get("jobs", [])}

    if intent == "analyze_cv" and profile:
        skills = profile.programming_languages + profile.technical_skills
        parts.append("Compétences détectées : " + (", ".join(skills) or "aucune"))

    if state.get("matches") and intent in {"find_jobs", "skills_gap"}:
        parts.append("Meilleures offres :")
        for i, m in enumerate(state["matches"], 1):
            job = jobs_by_id.get(m.job_id)
            city = f", {job.city}" if job and job.city else ""
            parts.append(f"  {i}. {m.title} - {m.company}{city}")
            parts.append(f"     Compatibilité : {verdict(m)}")
            if m.evaluable:
                parts.append(f"     OK : {', '.join(m.matched_required) or '-'}")
                parts.append(f"     Manque : {', '.join(m.missing_required) or '-'}")

    if state.get("gaps"):
        parts.append("Compétences détectées comme manquantes par offre :")
        for g in state["gaps"]:
            parts.append(f"  - {g.title}")
            parts.append(f"      obligatoires : {', '.join(g.missing_high) or 'aucune'}")
            parts.append(f"      souhaitées   : {', '.join(g.missing_medium) or 'aucune'}")

    if state.get("global_gaps"):
        parts.append("Compétences à développer (toutes offres confondues) :")
        for skill, pts in state["global_gaps"]:
            parts.append(f"  - {skill} ({pts} pts)")

    if state.get("roadmap"):
        parts.append("Roadmap :")
        for i, item in enumerate(state["roadmap"], 1):
            res = f" -> {item.resource_name}" if item.resource_name else ""
            parts.append(f"  {i}. {item.skill} ({item.priority}){res}")

    return {"answer": "\n".join(parts) or "Aucun résultat."}


# ---------- Arêtes ----------

def after_route(state: AgentState) -> str:
    if state["intent"] not in NEEDS_CV or not state.get("pdf_path"):
        return "respond"
    return "load_profile"


def after_profile(state: AgentState) -> str:
    if state.get("answer"):
        return "respond"
    return {
        "find_jobs": "find_jobs",
        "skills_gap": "skills_gap",
        "roadmap": "roadmap",
    }.get(state["intent"], "respond")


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
        "load_profile", after_profile, ["find_jobs", "skills_gap", "roadmap", "respond"]
    )
    for n in ("find_jobs", "skills_gap", "roadmap"):
        g.add_edge(n, "respond")
    g.add_edge("respond", END)
    return g.compile()


def run_agent(message: str, pdf_path: str | None = None,
              country: str = "MA", demo: bool = False) -> dict:
    return build_graph().invoke({
        "message": message, "pdf_path": pdf_path or "", "country": country, "demo": demo,
    })


if __name__ == "__main__":
    pdfs = sorted(Path("data/cvs").glob("*.pdf"))
    pdf = str(pdfs[0]) if pdfs else ""
    print("CV utilisé :", pdf or "aucun")
    for q in [
        "Trouve-moi des stages adaptés à mon profil.",
        "Quelles compétences me manquent pour devenir Data Engineer ?",
        "Quel temps fait-il demain ?",
    ]:
        print(f"\n>>> {q}")
        print(run_agent(q, pdf)["answer"])