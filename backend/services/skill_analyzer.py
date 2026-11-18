from collections import Counter

from pydantic import BaseModel

from backend.api.schemas.candidate import CandidateProfile
from backend.api.schemas.job import Job


class SkillGap(BaseModel):
    job_id: int
    title: str
    mastered: list[str]
    missing_high: list[str]    # obligatoires manquantes (priorité haute)
    missing_medium: list[str]  # souhaitées manquantes (priorité moyenne)


def owned_skills(profile: CandidateProfile) -> set[str]:
    return {s.lower() for s in profile.technical_skills + profile.programming_languages}


def analyze_gap(profile: CandidateProfile, job: Job) -> SkillGap:
    owned = owned_skills(profile)
    wanted = job.required_skills + job.nice_to_have_skills
    return SkillGap(
        job_id=job.id,
        title=job.title,
        mastered=[s for s in wanted if s.lower() in owned],
        missing_high=[s for s in job.required_skills if s.lower() not in owned],
        missing_medium=[s for s in job.nice_to_have_skills if s.lower() not in owned],
    )


def aggregate_gaps(profile: CandidateProfile, jobs: list[Job]) -> list[tuple[str, int]]:
    """Compétences manquantes les plus demandées sur plusieurs offres.
    Obligatoire = 2 points, souhaitée = 1 point."""
    owned = owned_skills(profile)
    scores: Counter = Counter()
    for job in jobs:
        for s in job.required_skills:
            if s.lower() not in owned:
                scores[s] += 2
        for s in job.nice_to_have_skills:
            if s.lower() not in owned:
                scores[s] += 1
    return scores.most_common()


if __name__ == "__main__":
    from backend.services.job_store import load_jobs
    from backend.services.profile_store import get_or_build_profile

    profile, _ = get_or_build_profile("data/cvs/cv_test.pdf")
    jobs = load_jobs()

    target = next(j for j in jobs if "DevOps" in j.title)
    gap = analyze_gap(profile, target)
    print(f"=== {gap.title} ===")
    print("Maîtrisées      :", ", ".join(gap.mastered) or "-")
    print("Manque (haute)  :", ", ".join(gap.missing_high) or "-")
    print("Manque (moyenne):", ", ".join(gap.missing_medium) or "-")

    print("\n=== Compétences manquantes sur les 15 offres ===")
    for skill, pts in aggregate_gaps(profile, jobs):
        print(f"{pts:2d} pts  {skill}")