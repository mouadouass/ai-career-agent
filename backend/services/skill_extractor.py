import json
import re
from pathlib import Path

SKILLS_PATH = Path("data/reference/skills.json")


def load_skills() -> dict[str, list[str]]:
    with open(SKILLS_PATH, encoding="utf-8") as f:
        return json.load(f)


def extract_skills(text: str) -> list[str]:
    """Retourne les compétences du dictionnaire trouvées dans le texte."""
    skills = load_skills()
    text_lower = remove_urls(text).lower()
    found = []
    for name, variants in skills.items():
        for variant in variants:
            pattern = r"(?<!\w)" + re.escape(variant) + r"(?!\w)"
            if re.search(pattern, text_lower):
                found.append(name)
                break
    return found

def remove_urls(text: str) -> str:
    return re.sub(r"https?://\S+", " ", text)


if __name__ == "__main__":
    from backend.services.cv_parser import extract_text, clean_text

    text = clean_text(extract_text("data/cvs/cv_test.pdf"))
    skills = extract_skills(text)
    print(f"{len(skills)} compétences trouvées :")
    for s in skills:
        print("-", s)