"""Déduit le métier visé par une offre à partir de son titre (règles, sans LLM)."""
import json
import re
from functools import lru_cache
from pathlib import Path

PATH = Path("data/reference/role_profiles.json")


@lru_cache(maxsize=1)
def _roles() -> list[dict]:
    return json.loads(PATH.read_text(encoding="utf-8"))


def estimate_skills(title: str) -> tuple[str | None, list[str]]:
    """Retourne (métier, compétences-types). En cas d'égalité, le premier métier de la liste gagne."""
    t = title.lower()
    best, best_hits = None, 0
    for role in _roles():
        hits = sum(
            1 for kw in role["keywords"]
            if re.search(r"(?<!\w)" + re.escape(kw) + r"(?!\w)", t)
        )
        if hits > best_hits:
            best, best_hits = role, hits
    if best is None:
        return None, []
    return best["role"], best["skills"]