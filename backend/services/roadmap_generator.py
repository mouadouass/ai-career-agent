import json
import time
from pathlib import Path

import ollama
from pydantic import BaseModel

from backend.api.schemas.candidate import CandidateProfile
from backend.api.schemas.job import Job
from backend.services.skill_analyzer import aggregate_gaps

MODEL = "qwen2.5:1.5b"
RESOURCES_PATH = Path("data/reference/resources.json")


class RoadmapItem(BaseModel):
    skill: str
    priority: str
    points: int
    why: str
    resource_name: str | None = None
    resource_url: str | None = None


def load_resources() -> dict:
    return json.loads(RESOURCES_PATH.read_text(encoding="utf-8"))


def priority_label(points: int) -> str:
    if points >= 4:
        return "haute"
    if points >= 2:
        return "moyenne"
    return "basse"


def explain_skill(skill: str) -> str:
    """Le LLM rédige seulement une explication courte, sans lien ni cours."""
    prompt = (
        f"En une seule phrase en français, explique pourquoi la compétence "
        f"« {skill} » est demandée dans les stages de data, IA et cloud. "
        f"Ne cite aucun cours, aucun site, aucun lien."
    )
    try:
        r = ollama.chat(
            model=MODEL,
            messages=[{"role": "user", "content": prompt}],
            options={"temperature": 0, "num_ctx": 1024, "num_predict": 80},
        )
        return r.message.content.strip()
    except Exception:
        return "Explication indisponible."


def generate_roadmap(
    profile: CandidateProfile, jobs: list[Job], top_n: int = 5, use_llm: bool = True
) -> list[RoadmapItem]:
    resources = load_resources()
    items = []
    for skill, pts in aggregate_gaps(profile, jobs)[:top_n]:
        res = resources.get(skill, {})
        items.append(
            RoadmapItem(
                skill=skill,
                priority=priority_label(pts),
                points=pts,
                why=explain_skill(skill) if use_llm else "",
                resource_name=res.get("name"),
                resource_url=res.get("url"),
            )
        )
    return items


if __name__ == "__main__":
    from backend.services.job_store import load_jobs
    from backend.services.profile_store import get_or_build_profile

    profile, _ = get_or_build_profile("data/cvs/cv_test.pdf")
    start = time.time()
    roadmap = generate_roadmap(profile, load_jobs())
    print(f"Durée : {time.time() - start:.1f} s\n")
    for i, it in enumerate(roadmap, 1):
        print(f"{i}. {it.skill}  [priorité {it.priority}, {it.points} pts]")
        print("   Pourquoi  :", it.why)
        print("   Ressource :", it.resource_name or "à ajouter", "-", it.resource_url or "")