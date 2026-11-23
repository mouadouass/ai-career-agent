from typing import Literal

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from backend.agent.tools import analyze_cv, get_jobs, search_jobs
from backend.api.routes.cv import cv_path
from backend.api.schemas.job import Job
from backend.services.job_matcher import MatchResult, rank_jobs
from backend.services.verdict import verdict

router = APIRouter(prefix="/jobs", tags=["jobs"])


class RankedJob(BaseModel):
    job: Job
    match: MatchResult
    verdict: str


@router.get("", response_model=list[Job])
def list_jobs(keyword: str | None = None, city: str | None = None):
    """Offres de démonstration (fictives) uniquement."""
    return search_jobs(keyword=keyword, city=city, origin="fictive")


@router.get("/ranked", response_model=list[RankedJob])
def ranked_jobs(cv_id: str, country: Literal["MA", "FR"] = "MA", demo: bool = False):
    """Offres réelles (ou démo) classées selon le profil du CV."""
    profile = analyze_cv(str(cv_path(cv_id)))
    try:
        jobs = get_jobs(profile, country, demo)
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"Source d'offres indisponible : {e}")
    by_id = {j.id: j for j in jobs}
    return [
        RankedJob(job=by_id[r.job_id], match=r, verdict=verdict(r))
        for r in rank_jobs(profile, jobs)
    ]