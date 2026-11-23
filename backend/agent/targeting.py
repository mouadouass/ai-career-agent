import re

from backend.api.schemas.job import Job

# (regex dans la demande, libellé affiché, termes cherchés dans titre + compétences)
ROLES = [
    (r"\b(ai|ia) engineer|ingénieur (ai|ia)|intelligence artificielle",
     "AI Engineer", ["ai", "ia", "machine learning", "deep learning"]),
    (r"\bml engineer|machine learning engineer",
     "ML Engineer", ["machine learning"]),
    (r"data engineer", "Data Engineer", ["data engineer"]),
    (r"data scien", "Data Scientist", ["data scientist"]),
    (r"devops|cloud", "DevOps / Cloud", ["devops", "cloud"]),
    (r"back-?end", "Backend", ["backend", "back-end"]),
    (r"front-?end", "Frontend", ["frontend", "front-end"]),
    (r"cyber|sécurité|securite|pentest|\bsoc\b", "Cybersécurité",
     ["cyber", "cybersécurité", "sécurité", "securite", "security", "soc", "pentest"]),
    (r"réseaux?|reseaux?|network", "Réseaux", ["réseau", "réseaux", "reseau", "reseaux", "network"]),
    (r"\bweb\b|full[- ]?stack|développeur", "Développement web",
     ["web", "full stack", "fullstack", "react", "angular", "développeur"]),
]


def detect_target(message: str) -> tuple[str, list[str]] | None:
    """Retourne (libellé, termes) si la demande vise un métier précis, sinon None."""
    text = message.lower()
    for pattern, label, terms in ROLES:
        if re.search(pattern, text):
            return label, terms
    return None


def filter_jobs(jobs: list[Job], terms: list[str]) -> list[Job]:
    regex = re.compile(r"\b(" + "|".join(re.escape(t) for t in terms) + r")\b", re.I)
    return [j for j in jobs if regex.search(j.title + " " + " ".join(j.required_skills))]