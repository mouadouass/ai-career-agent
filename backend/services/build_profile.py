import time

from backend.api.schemas.candidate import CandidateProfile
from backend.services.cv_parser import extract_text, clean_text
from backend.services.section_splitter import split_sections
from backend.services.skill_extractor import extract_skills
from backend.services.llm_extractor import (
    extract_education,
    extract_experience,
    extract_projects,
)

LANGUAGES = {"Python", "SQL", "Java", "C", "HTML", "CSS", "PHP"}


def extract_name(header: str) -> str | None:
    """Le nom est dans les premières lignes en majuscules, avant le titre."""
    words = []
    for line in header.splitlines()[:3]:
        line = line.strip()
        if line.isalpha() and line == line.upper():
            words.append(line)
    return " ".join(words) if words else None


def build_profile(pdf_path: str) -> CandidateProfile:
    text = clean_text(extract_text(pdf_path))
    sections = split_sections(text)

    name = extract_name(sections.get("entete", ""))
    skills = extract_skills(text)

    education = extract_education(sections["formation"]) if "formation" in sections else []
    experience = extract_experience(sections["experience"]) if "experience" in sections else []
    projects = extract_projects(sections["projets"]) if "projets" in sections else []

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