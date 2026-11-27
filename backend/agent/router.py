import difflib
import re
import time
import unicodedata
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

# Vocabulaire de carrière (sans accents). Sert à détecter le hors-sujet sans LLM.
CAREER_WORDS = {
    "stage", "stages", "stagiaire", "stagiaires", "stge", "stag", "stagge", "pfe",
    "internship", "internships", "intern", "offre", "offres", "emploi", "emplois",
    "job", "jobs", "cv", "curriculum", "profil", "profile", "competence", "competences",
    "skill", "skills", "roadmap", "apprendre", "apprentissage", "formation", "metier",
    "metiers", "carriere", "career", "candidature", "candidatures", "entretien",
    "interview", "lettre", "motivation", "postuler", "recrutement", "developpeur",
    "developpement", "ingenieur", "engineer", "data", "cloud", "devops", "cybersecurite",
    "web", "backend", "frontend", "informatique", "projet", "projets", "salaire",
    "salaires", "analyse", "analyser", "poste", "parcours", "nt3elem", "nt3alem",
    "nta3elem", "khassni", "nqsa",
}

ADVICE_PHRASES = (
    "difference entre", "choisir entre", "quel metier", "quels metiers",
    "lettre de motivation", "entretien", "interview", "salaire", "comment devenir",
    "comment rediger", "comment me preparer", "comment preparer",
)
ROADMAP_WORDS = (
    "roadmap", "feuille de route", "plan d'apprentissage", "parcours d'apprentissage",
    "apprendre", "progresser", "plan pour", "nt3elem", "nt3alem", "nta3elem",
)


def _norm(text: str) -> str:
    s = unicodedata.normalize("NFKD", text.lower().replace("\u2019", "'"))
    return "".join(c for c in s if not unicodedata.combining(c))


def is_career_related(message: str) -> bool:
    """Vrai si le message contient un mot de carrière (tolère les fautes de frappe)."""
    for tok in re.findall(r"[a-z0-9]+", _norm(message)):
        if tok in CAREER_WORDS:
            return True
        if len(tok) >= 6 and difflib.get_close_matches(tok, CAREER_WORDS, n=1, cutoff=0.82):
            return True
    return False


def keyword_fallback(message: str) -> Intent:
    """Règles simples : conseils d'abord (très précises), puis les autres intentions."""
    t = _norm(message)
    if any(w in t for w in ADVICE_PHRASES):
        return "career_advice"
    if any(w in t for w in ROADMAP_WORDS):
        return "roadmap"
    if any(w in t for w in ("competence", "manque", "skills", "gap")):
        return "skills_gap"
    if any(w in t for w in ("stage", "offre", "emploi", "job", "pfe", "postuler", "internship")):
        return "find_jobs"
    if re.search(r"\bcv\b", t) or any(w in t for w in ("profil", "analyse", "curriculum")):
        return "analyze_cv"
    if any(w in t for w in ("metier", "carriere", "candidature", "conseil")):
        return "career_advice"
    return "other"


@lru_cache(maxsize=1)
def _chain():
    return PROMPT | get_llm(64).with_structured_output(IntentOut)


def _llm_intent(message: str) -> Intent:
    return _chain().invoke({"message": message}).intent


def classify_intent(message: str) -> Intent:
    """1) hors-sujet décidé par le code, 2) conseils par règles, 3) LLM pour le reste."""
    message = message.strip()[:1000]
    if not is_career_related(message):
        return "other"
    kw = keyword_fallback(message)
    if kw == "career_advice":
        return kw
    try:
        intent = _llm_intent(message)
    except Exception:
        return kw
    if intent == "other" and kw != "other":
        return kw
    return intent


if __name__ == "__main__":
    for q in ["Analyse mon CV.", "Trouve-moi des stages.", "Bonjour", "bghit stage f data"]:
        start = time.time()
        print(f"{classify_intent(q):14s} ({time.time() - start:.1f} s)  {q}")