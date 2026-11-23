import time

from backend.api.schemas.candidate import CandidateProfile
from backend.services.cv_parser import clean_text, extract_text
from backend.services.llm_extractor import (
    extract_education,
    extract_experience,
    extract_projects,
)
from backend.services.section_splitter import split_sections
from backend.services.skill_extractor import extract_skills

LANGUAGES = {"Python", "SQL", "Java", "C", "C++", "C#", "HTML", "CSS", "PHP",
             "JavaScript", "TypeScript", "Kotlin", "Scala"}


def extract_name(header: str) -> str | None:
    """Nom en majuscules sur 1 à 3 lignes, sinon 1re ligne de 2 à 4 mots alphabétiques."""
    words = []
    for line in header.splitlines()[:3]:
        line = line.strip()
        if line.isalpha() and line == line.upper():
            words.append(line)
    if words:
        return " ".join(words)

    for line in header.splitlines()[:3]:
        parts = line.strip().split()
        if 2 <= len(parts) <= 4 and all(p.replace("-", "").replace("'", "").isalpha() for p in parts):
            return line.strip()
    return None


def build_profile(pdf_path: str) -> CandidateProfile:
    text = clean_text(extract_text(pdf_path))
    sections = split_sections(text)

    name = extract_name(sections.get("entete", ""))
    skills = extract_skills(text)

    education = extract_education(sections["formation"]) if sections.get("formation") else []
    experience = extract_experience(sections["experience"]) if sections.get("experience") else []
    projects = extract_projects(sections["projets"]) if sections.get("projets") else []

    missing = []
    if not name:
        missing.append("name")
    if not education:
        missing.append("education")
    if not experience:
        missing.append("experience")
    if not projects:
        missing.append("projects")
    if not skills:
        missing.append("technical_skills")

    return CandidateProfile(
        name=name,
        education=education,
        technical_skills=[s for s in skills if s not in LANGUAGES],
        programming_languages=[s for s in skills if s in LANGUAGES],
        projects=projects,
        experience=experience,
        missing_info=missing,
    )


if __name__ == "__main__":
    start = time.time()
    profile = build_profile("data/cvs/cv_test.pdf")
    print(f"Durée : {time.time() - start:.1f} s")
    print(profile.model_dump_json(indent=2))