import time

import ollama
from pydantic import BaseModel
from typing import Literal

MODEL = "qwen2.5:1.5b"

Intent = Literal["analyze_cv", "find_jobs", "skills_gap", "roadmap", "other"]


class IntentResult(BaseModel):
    intent: Intent


PROMPT = """Classe la demande d'un étudiant dans UNE catégorie :
- analyze_cv : il veut analyser ou résumer son CV / son profil
- find_jobs : il veut trouver ou classer des offres de stage adaptées
- skills_gap : il demande quelles compétences lui manquent
- roadmap : il veut un plan ou parcours d'apprentissage
- other : tout le reste

Demande : {message}"""


def keyword_fallback(message: str) -> Intent:
    m = message.lower()
    if any(w in m for w in ["roadmap", "plan", "parcours", "apprendre"]):
        return "roadmap"
    if any(w in m for w in ["manque", "compétence", "competence", "gap"]):
        return "skills_gap"
    if any(w in m for w in ["stage", "offre", "emploi", "trouve"]):
        return "find_jobs"
    if any(w in m for w in ["cv", "profil", "analyse"]):
        return "analyze_cv"
    return "other"


def classify_intent(message: str) -> Intent:
    try:
        r = ollama.chat(
            model=MODEL,
            messages=[{"role": "user", "content": PROMPT.format(message=message)}],
            format=IntentResult.model_json_schema(),
            options={"temperature": 0, "num_ctx": 1024},
        )
        return IntentResult.model_validate_json(r.message.content).intent
    except Exception:
        return keyword_fallback(message)


if __name__ == "__main__":
    tests = [
        "Analyse mon CV.",
        "Trouve-moi des stages adaptés à mon profil.",
        "Quelles compétences me manquent pour devenir AI Engineer ?",
        "Construis-moi une roadmap pour trouver un stage en Data Engineering.",
        "Quelles sont les trois meilleures offres pour mon profil ?",
        "Quel temps fait-il demain ?",
    ]
    for t in tests:
        start = time.time()
        print(f"{classify_intent(t):<11} ({time.time() - start:.1f} s)  {t}")