from pathlib import Path

from langgraph.graph import END, START, StateGraph

from backend.agent.narrator import advise
from backend.agent.router import classify_intent
from backend.agent.state import AgentState
from backend.agent.targeting import detect_target, filter_jobs
from backend.agent.tools import (
    analyze_cv,
    build_roadmap,
    get_jobs,
    match_profile,
)
from backend.services.skill_analyzer import SkillGap, aggregate_gaps
from backend.services.verdict import verdict

NEEDS_CV = {"analyze_cv", "find_jobs", "skills_gap", "roadmap"}


def _summary(state: AgentState, intent: str) -> str:
    """Synthèse écrite par le code : aucune invention possible."""
    matches = state.get("matches") or []
    if intent in {"find_jobs", "skills_gap"} and matches:
        best = matches[0]
        text = f"Meilleure offre : {best.title} chez {best.company} ({verdict(best)})."
        missing: list[str] = []
        for m in matches:
            for s in m.missing_required:
                if s not in missing:
                    missing.append(s)
        if missing:
            text += " Compétences à travailler pour ces offres : " + ", ".join(missing[:5]) + "."
        else:
            text += " Ton profil couvre les compétences attendues pour ces offres."
        return text
    if intent == "roadmap" and state.get("roadmap"):
        top = state["roadmap"][0]
        return f"Priorité n°1 de ta roadmap : {top.skill} (priorité {top.priority})."
    return ""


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


def advice(state: AgentState) -> dict:
    profile = None
    if state.get("pdf_path"):
        try:
            profile = analyze_cv(state["pdf_path"])  # profil en cache : rapide
        except Exception:
            profile = None
    return {"answer": advise(state["message"], profile)}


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
    gaps = [
        SkillGap(job_id=m.job_id, title=m.title,
                 mastered=m.matched_required + m.matched_nice,
                 missing_high=m.missing_required, missing_medium=m.missing_nice)
        for m in matches if m.evaluable
    ]
    return {
        "jobs": jobs,
        "matches": matches,
        "gaps": gaps,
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
                          "chercher des stages, identifier tes compétences manquantes, "
                          "construire une roadmap et te conseiller sur ta candidature. "
                          "Je ne peux pas répondre à cette demande."}

    if intent in NEEDS_CV and not state.get("pdf_path"):
        return {"answer": "Dépose d'abord ton CV (PDF) pour que je puisse t'aider."}

    parts = [state["note"]] if state.get("note") else []
    profile = state.get("profile")
    jobs_by_id = {j.id: j for j in state.get("jobs", [])}

    if intent == "analyze_cv" and profile:
        skills = profile.programming_languages + profile.technical_skills
        parts.append("Compétences détectées : " + (", ".join(skills) or "aucune"))
        if profile.projects:
            parts.append("Projets : " + " ; ".join(profile.projects))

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
        parts.append("Compétences manquantes par offre (estimées d'après le titre quand l'annonce est courte) :")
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

    facts = "\n".join(parts)
    summary = _summary(state, intent)
    if summary:
        return {"answer": f"{summary}\n\n---\nDétails :\n{facts}"}
    return {"answer": facts or "Aucun résultat."}


# ---------- Arêtes ----------

def after_route(state: AgentState) -> str:
    intent = state["intent"]
    if intent == "career_advice":
        return "advice"
    if intent not in NEEDS_CV or not state.get("pdf_path"):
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
    g.add_node("advice", advice)
    g.add_node("load_profile", load_profile)
    g.add_node("find_jobs", find_jobs)
    g.add_node("skills_gap", skills_gap)
    g.add_node("roadmap", roadmap)
    g.add_node("respond", respond)

    g.add_edge(START, "route")
    g.add_conditional_edges("route", after_route, ["load_profile", "respond", "advice"])
    g.add_conditional_edges(
        "load_profile", after_profile, ["find_jobs", "skills_gap", "roadmap", "respond"]
    )
    for n in ("find_jobs", "skills_gap", "roadmap", "advice"):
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
        "Quelles compétences me manquent pour devenir ingénieur cybersécurité ?",
        "Comment préparer ma lettre de motivation pour un stage PFE ?",
        "Quel temps fait-il demain ?",
    ]:
        print(f"\n>>> {q}")
        print(run_agent(q, pdf)["answer"])
    print("\n>>> (sans CV) Trouve-moi des stages.")
    print(run_agent("Trouve-moi des stages.")["answer"])