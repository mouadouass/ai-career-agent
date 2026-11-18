from fastapi import APIRouter

from backend.agent.tools import search_jobs
from backend.api.schemas.job import Job

router = APIRouter(prefix="/jobs", tags=["jobs"])


@router.get("", response_model=list[Job])
def list_jobs(keyword: str | None = None, city: str | None = None):
    return search_jobs(keyword=keyword, city=city)