import re
import sys
import pymupdf


def extract_text(pdf_path: str) -> str:
    """Lit un PDF textuel et retourne tout son texte."""
    pages = []
    with pymupdf.open(pdf_path) as doc:
        for page in doc:
            pages.append(page.get_text())
    return "\n".join(pages)


def clean_text(text: str) -> str:
    """Répare les coupures de mots et normalise les espaces."""
    text = re.sub(r"(\w)-\n(\w)", r"\1\2", text)   # PyS-\npark -> PySpark
    text = re.sub(r"[ \t]+", " ", text)            # espaces multiples
    text = re.sub(r"\n{3,}", "\n\n", text)         # lignes vides multiples
    return text.strip()


if __name__ == "__main__":
    path = sys.argv[1] if len(sys.argv) > 1 else "data/cvs/cv_test.pdf"
    text = clean_text(extract_text(path))
    print(f"Nombre de caractères : {len(text)}")
    print("-" * 40)
    print(text)