import time

import ollama
from pydantic import BaseModel, Field

from backend.api.schemas.candidate import Education, Experience

MODEL = "qwen2.5:1.5b"


class EducationList(BaseModel):
    education: list[Education] = Field(default_factory=list)


class ExperienceList(BaseModel):
    experience: list[Experience] = Field(default_factory=list)


class ProjectList(BaseModel):
    projects: list[str] = Field(default_factory=list)


PROMPTS = {
    "education": (
        "Voici la section FORMATION d'un CV. Extrais CHAQUE diplôme ou "
        "cursus, sans en oublier. Pour chacun : degree, institution, "
        "period. N'invente rien, utilise null si l'information est absente."
    ),
    "experience": (
        "Voici la section EXPÉRIENCE d'un CV. Extrais chaque stage ou "
        "emploi : title, company (le nom de l'entreprise), period, stack "
        "(les technologies citées pour ce stage, après 'Stack :' ou dans "
        "les missions). N'invente rien."
    ),
    "projects": (
        "Voici la section PROJETS d'un CV. Extrais le titre de CHAQUE "
        "projet, sans en oublier, EXACTEMENT comme il est écrit dans le "
        "texte, en français, sans traduire ni reformuler. Les titres sont "
        "les lignes qui ne commencent pas par un tiret. N'invente rien."
    ),
}


def _ask(instruction: str, text: str, schema: type[BaseModel]) -> BaseModel:
    response = ollama.chat(
        model=MODEL,
        messages=[{"role": "user", "content": f"{instruction}\n\n{text}"}],
        format=schema.model_json_schema(),
        options={"temperature": 0, "num_ctx": 4096},
    )
    return schema.model_validate_json(response.message.content)


def extract_education(text: str) -> list[Education]:
    return _ask(PROMPTS["education"], text, EducationList).education


def extract_experience(text: str) -> list[Experience]:
    return _ask(PROMPTS["experience"], text, ExperienceList).experience


def _uppercase_titles(text: str) -> list[str]:
    """Format CV classique : titres de projets en MAJUSCULES, sans tiret ni 'Stack'."""
    titles = []
    for line in text.splitlines():
        line = line.strip()
        if (
            len(line) > 10
            and line == line.upper()
            and not line.startswith("—")
            and not line.startswith("http")
            and not line.startswith("§")
        ):
            titles.append(line)
    return titles


def extract_projects(text: str) -> list[str]:
    """1) titres en MAJUSCULES (format de ton CV), 2) règle des lignes sans puce,
    3) LLM en dernier recours, avec contrôle que chaque titre existe dans le texte."""
    titles = _uppercase_titles(text)
    if titles:
        return titles
    titles = _rule_titles(text)
    if len(titles) >= 2:
        return titles
    try:
        candidates = _ask(PROMPTS["projects"], text, ProjectList).projects
    except Exception:
        return titles
    low = text.lower()
    return [t.strip() for t in candidates if t.strip() and t.strip().lower() in low]

BULLETS = ("-", "•", "—", "–", "*")


def _rule_titles(text: str) -> list[str]:
    """Titres de projets : lignes sans puce, hors suite d'une description coupée."""
    titles, next_is_bullet, in_continuation = [], False, False
    for raw in text.splitlines():
        line = raw.strip()
        if not line:
            continue
        if line in BULLETS:            # puce seule sur sa ligne
            next_is_bullet = True
            continue
        is_bullet = next_is_bullet or line.startswith(BULLETS)
        next_is_bullet = False
        if is_bullet:
            in_continuation = not line.endswith((".", "!", "?"))
            continue
        if in_continuation:
            in_continuation = not line.endswith((".", "!", "?"))
            continue
        if (8 <= len(line) <= 110
                and not line.endswith((".", ",", ";", ":"))
                and not line.lower().startswith(("stack", "http", "§"))):
            titles.append(line)
    return titles

if __name__ == "__main__":
    from backend.services.cv_parser import clean_text, extract_text
    from backend.services.section_splitter import split_sections

    sections = split_sections(clean_text(extract_text("data/cvs/cv_test.pdf")))

    for label, func, key in [
        ("FORMATION", extract_education, "formation"),
        ("EXPÉRIENCE", extract_experience, "experience"),
        ("PROJETS", extract_projects, "projets"),
    ]:
        start = time.time()
        result = func(sections[key])
        print(f"\n=== {label} ({time.time() - start:.1f} s) ===")
        if isinstance(result, list) and result and hasattr(result[0], "model_dump"):
            for item in result:
                print(item.model_dump_json())
        else:
            for item in result:
                print("-", item)