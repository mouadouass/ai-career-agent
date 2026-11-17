from pydantic import BaseModel

from backend.api.schemas.candidate import CandidateProfile
from backend.api.schemas.job import Job

W_REQUIRED = 0.7
W_NICE = 0.3


class MatchResult(BaseModel):
    job_id: int
    title: str
    company: str
    score: float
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

    return MatchResult(
        job_id=job.id,
        title=job.title,
        company=job.company,
        score=round(score * 100, 1),
        matched_required=m_req,
        missing_required=x_req,
        matched_nice=m_nice,
        missing_nice=x_nice,
    )


def rank_jobs(profile: CandidateProfile, jobs: list[Job]) -> list[MatchResult]:
    results = [match_job(profile, j) for j in jobs]
    return sorted(
        results,
        key=lambda r: (r.score, len(r.matched_required) + len(r.matched_nice)),
        reverse=True,
    )


if __name__ == "__main__":
    from backend.services.profile_store import get_or_build_profile
    from backend.services.job_store import load_jobs

    profile, _ = get_or_build_profile("data/cvs/cv_test.pdf")
    for r in rank_jobs(profile, load_jobs())[:15]:
        print(f"{r.score:5.1f} %  {r.title} - {r.company}")
        print("   OK      :", ", ".join(r.matched_required) or "-")
        print("   Manque  :", ", ".join(r.missing_required) or "-")
        print("   Souhaité OK    :", ", ".join(r.matched_nice) or "-")
        print("   Souhaité manque:", ", ".join(r.missing_nice) or "-")