from backend.services.cv_parser import extract_text, clean_text

HEADINGS = {
    "PROFIL": "profil",
    "FORMATION": "formation",
    "COMPÉTENCES": "competences",
    "LANGUES": "langues",
    "LOISIRS": "loisirs",
    "EXPÉRIENCE PROFESSIONNELLE": "experience",
    "PROJETS ACADÉMIQUES": "projets",
    "ACTIVITÉS PARASCOLAIRES": "activites",
}


def split_sections(text: str) -> dict[str, str]:
    """Découpe le CV en sections selon les titres connus."""
    sections = {"entete": []}
    current = "entete"
    for line in text.splitlines():
        key = HEADINGS.get(line.strip().upper())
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