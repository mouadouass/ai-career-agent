from pydantic import BaseModel

from backend.api.schemas.candidate import CandidateProfile
from backend.api.schemas.job import Job

# Score = compétences uniquement (formule transparente).
# La similarité sémantique sert seulement à départager les égalités.
W_REQUIRED = 0.7
W_NICE = 0.3


class MatchResult(BaseModel):
    job_id: int
    title: str
    company: str
    score: float                      # score final (compétences)
    skills_score: float = 0.0
    semantic_score: float = 0.0       # critère de départage, pas un %
    matched_required: list[str]
    missing_required: list[str]
    matched_nice: list[str]
    missing_nice: list[str]


def _ratio(owned: set[str], wanted: list[str]) -> tuple[float, list[str], list[str]]:
    if not wanted:
        return 1.0, [], []
    matched = [s for s in wanted if s.lower() in owned]
    missing = [s for s in wanted if s.lower() not in owned]
    return len(matched) / len(wanted), matched, missing


def match_job(profile: CandidateProfile, job: Job) -> MatchResult:
    owned = {s.lower() for s in profile.technical_skills + profile.programming_languages}

    r_req, m_req, x_req = _ratio(owned, job.required_skills)
    r_nice, m_nice, x_nice = _ratio(owned, job.nice_to_have_skills)

    if job.nice_to_have_skills:
        score = W_REQUIRED * r_req + W_NICE * r_nice
    else:
        score = r_req

    score = round(score * 100, 1)
    return MatchResult(
        job_id=job.id,
        title=job.title,
        company=job.company,
        score=score,
        skills_score=score,
        matched_required=m_req,
        missing_required=x_req,
        matched_nice=m_nice,
        missing_nice=x_nice,
    )


def profile_to_text(profile: CandidateProfile) -> str:
    parts = [
        "Compétences : " + ", ".join(profile.programming_languages + profile.technical_skills),
        "Projets : " + ", ".join(profile.projects),
    ]
    for e in profile.education:
        parts.append(f"Formation : {e.degree}")
    for x in profile.experience:
        parts.append(f"Expérience : {x.title}, stack {', '.join(x.stack)}")
    return ". ".join(parts)


def job_to_text(job: Job) -> str:
    return (
        f"{job.title}. {job.description} "
        f"Compétences requises : {', '.join(job.required_skills)}. "
        f"Souhaitées : {', '.join(job.nice_to_have_skills)}."
    )


def semantic_scores(profile: CandidateProfile, jobs: list[Job]) -> list[float]:
    """Similarité brute profil/offre (0-1), sans étirement."""
    from backend.rag.embeddings import embed_passages  # chargé seulement si utile

    vecs = embed_passages([profile_to_text(profile)] + [job_to_text(j) for j in jobs])
    return [float(vecs[0] @ v) for v in vecs[1:]]


def rank_jobs(
    profile: CandidateProfile, jobs: list[Job], use_semantic: bool = True
) -> list[MatchResult]:
    results = [match_job(profile, j) for j in jobs]
    if use_semantic and jobs:
        for r, s in zip(results, semantic_scores(profile, jobs)):
            r.semantic_score = round(s, 4)
    return sorted(results, key=lambda r: (r.score, r.semantic_score), reverse=True)


if __name__ == "__main__":
    from backend.services.job_store import load_jobs
    from backend.services.profile_store import get_or_build_profile

    profile, _ = get_or_build_profile("data/cvs/cv_test.pdf")
    ranking = rank_jobs(profile, load_jobs(), use_semantic=True)

    for i, r in enumerate(ranking, 1):
        print(f"{i:2d}. {r.score:5.1f} %  (sém. {r.semantic_score:.3f})  {r.title} - {r.company}")
        print("      Obligatoires OK    :", ", ".join(r.matched_required) or "-")
        print("      Obligatoires manque:", ", ".join(r.missing_required) or "-")
        print("      Souhaitées OK      :", ", ".join(r.matched_nice) or "-")
        print("      Souhaitées manque  :", ", ".join(r.missing_nice) or "-")