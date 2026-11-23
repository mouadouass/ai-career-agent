import re
import time
from functools import lru_cache
from typing import Literal

from langchain_core.prompts import ChatPromptTemplate
from pydantic import BaseModel

from backend.agent.llm import get_llm

Intent = Literal["analyze_cv", "find_jobs", "skills_gap", "roadmap", "career_advice", "other"]


class IntentOut(BaseModel):
    intent: Intent


SYSTEM = """Tu classes la demande d'un étudiant en UNE seule intention.
Intentions possibles :
- analyze_cv : analyser, résumer ou lire le CV ou le profil
- find_jobs : trouver, chercher ou classer des offres de stage ou d'emploi
- skills_gap : compétences manquantes, comparer le profil à un métier ou à une offre
- roadmap : plan ou parcours d'apprentissage, que faut-il apprendre
- career_advice : conseils généraux sur les métiers, les candidatures, les entretiens, la lettre de motivation
- other : tout ce qui n'a aucun rapport avec la carrière (météo, blagues, cuisine...)
Réponds uniquement avec l'intention."""

PROMPT = ChatPromptTemplate.from_messages([("system", SYSTEM), ("human", "{message}")])


def keyword_fallback(message: str) -> Intent:
    """Règles simples : filet de sécurité si le LLM échoue ou répond 'other' à tort."""
    t = message.lower()
    if any(w in t for w in ("roadmap", "feuille de route", "plan d'apprentissage",
                            "parcours d'apprentissage", "apprendre")):
        return "roadmap"
    if any(w in t for w in ("compétence", "competence", "manque", "skills", "gap")):
        return "skills_gap"
    if any(w in t for w in ("stage", "offre", "emploi", "job", "pfe", "postuler")):
        return "find_jobs"
    if re.search(r"\bcv\b", t) or any(w in t for w in ("profil", "analyse")):
        return "analyze_cv"
    if any(w in t for w in ("métier", "metier", "carrière", "carriere", "candidature",
                            "entretien", "lettre de motivation", "conseil", "salaire",
                            "comment devenir")):
        return "career_advice"
    return "other"


@lru_cache(maxsize=1)
def _chain():
    return PROMPT | get_llm(64).with_structured_output(IntentOut)


def _llm_intent(message: str) -> Intent:
    return _chain().invoke({"message": message}).intent


def classify_intent(message: str) -> Intent:
    """LLM d'abord ; les mots-clés corrigent un 'other' douteux ou remplacent le LLM en panne."""
    message = message.strip()[:1000]
    kw = keyword_fallback(message)
    try:
        intent = _llm_intent(message)
    except Exception:
        return kw
    if intent == "other" and kw != "other":
        return kw
    return intent


if __name__ == "__main__":
    for q in [
        "Analyse mon CV.",
        "Trouve-moi des stages adaptés à mon profil.",
        "Quelles compétences me manquent pour devenir AI Engineer ?",
        "Construis-moi une roadmap pour trouver un stage en Data Engineering.",
        "Quelles sont les trois meilleures offres pour mon profil ?",
        "Comment préparer ma lettre de motivation ?",
        "Quel temps fait-il demain ?",
        "trouve moi un stge en data",
        "bghit stage f data",
    ]:
        start = time.time()
        print(f"{classify_intent(q):14s} ({time.time() - start:.1f} s)  {q}")