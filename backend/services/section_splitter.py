import re
import unicodedata

from backend.services.cv_parser import clean_text, extract_text

# Titres normalisés (sans accents, en majuscules) -> section
HEADINGS = {
    "PROFIL": "profil", "PROFIL PROFESSIONNEL": "profil", "RESUME": "profil", "OBJECTIF": "profil",
    "FORMATION": "formation", "FORMATIONS": "formation", "EDUCATION": "formation",
    "PARCOURS ACADEMIQUE": "formation",
    "COMPETENCES": "competences", "COMPETENCES TECHNIQUES": "competences", "SKILLS": "competences",
    "LANGUES": "langues",
    "LOISIRS": "loisirs", "CENTRES D'INTERET": "loisirs", "CENTRES D INTERET": "loisirs",
    "INTERETS": "loisirs",
    "EXPERIENCE": "experience", "EXPERIENCES": "experience",
    "EXPERIENCE PROFESSIONNELLE": "experience", "EXPERIENCES PROFESSIONNELLES": "experience",
    "STAGES": "experience",
    "PROJETS": "projets", "PROJETS ACADEMIQUES": "projets", "PROJETS PERSONNELS": "projets",
    "PROJECTS": "projets",
    "ACTIVITES PARASCOLAIRES": "activites", "VIE ASSOCIATIVE": "activites",
    "CERTIFICATIONS": "certifications", "CERTIFICATS": "certifications",
}


def _norm(line: str) -> str:
    """Enlève les accents, met en majuscules, retire la ponctuation autour."""
    s = unicodedata.normalize("NFKD", line)
    s = "".join(c for c in s if not unicodedata.combining(c))
    s = s.replace("\u2019", "'").upper().strip(" :-\u2013\u2014_.\t")
    return re.sub(r"\s+", " ", s)


def split_sections(text: str) -> dict[str, str]:
    """Découpe le CV en sections selon les titres connus."""
    sections = {"entete": []}
    current = "entete"
    for line in text.splitlines():
        key = HEADINGS.get(_norm(line))
        if key:
            current = key
            sections.setdefault(current, [])
        else:
            sections[current].append(line)
    return {k: "\n".join(v).strip() for k, v in sections.items()}


if __name__ == "__main__":
    text = clean_text(extract_text("data/cvs/cv_test.pdf"))
    for name, content in split_sections(text).items():
        print(f"[{name}] {len(content)} caractères")
        print(content[:120].replace("\n", " | "))
        print()