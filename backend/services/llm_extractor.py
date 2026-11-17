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
        "emploi : title, company (le nom de l'entreprise, par exemple "
        "MARSA MAROC), period, stack (technologies listées après 'Stack :'). "
        "N'invente rien."
    ),
    "projects": (
        "Voici la section PROJETS d'un CV. Extrais le titre de CHAQUE "
        "projet, sans en oublier, EXACTEMENT comme il est écrit dans le "
        "texte, en français, sans traduire ni reformuler. N'invente rien."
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


def extract_projects(text: str) -> list[str]:
    """Les titres de projets sont les lignes en MAJUSCULES, sans tiret ni 'Stack'."""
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


if __name__ == "__main__":
    from backend.services.cv_parser import extract_text, clean_text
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