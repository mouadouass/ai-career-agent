import json
from pathlib import Path

from backend.api.schemas.job import Job
from backend.database.connection import SessionLocal, engine
from backend.database.models import Base, JobRecord

Base.metadata.create_all(engine)

JOBS_PATH = Path("data/jobs/jobs_fictive.json")


def import_jobs(path: Path = JOBS_PATH) -> int:
    """Importe les offres du JSON (remplace celles qui existent déjà)."""
    data = json.loads(path.read_text(encoding="utf-8"))
    jobs = [Job(**item) for item in data]
    with SessionLocal() as session:
        for job in jobs:
            session.merge(
                JobRecord(
                    id=job.id,
                    title=job.title,
                    company=job.company,
                    city=job.city,
                    origin=job.origin,
                    verified=job.verified,
                    job_json=job.model_dump_json(),
                )
            )
        session.commit()
    return len(jobs)


def load_jobs(origin: str | None = None) -> list[Job]:
    with SessionLocal() as session:
        query = session.query(JobRecord)
        if origin:
            query = query.filter_by(origin=origin)
        return [Job.model_validate_json(r.job_json) for r in query.order_by(JobRecord.id)]


if __name__ == "__main__":
    print(import_jobs(), "offres importées")
    jobs = load_jobs()
    print(len(jobs), "offres relues depuis SQLite")
    print(jobs[0].title, "-", jobs[0].company, "-", jobs[0].origin)