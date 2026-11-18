from backend.agent.targeting import detect_target, filter_jobs
from backend.api.schemas.job import Job


def _job(i, title, skills):
    return Job(id=i, title=title, company="X", description="d",
               required_skills=skills, source="test")


def test_detects_ai_engineer():
    assert detect_target("Quelles compétences me manquent pour devenir AI Engineer ?")[0] == "AI Engineer"


def test_detects_data_engineering():
    assert detect_target("Construis-moi une roadmap pour un stage en Data Engineering.")[0] == "Data Engineer"


def test_no_target_on_generic_request():
    assert detect_target("Trouve-moi des stages adaptés à mon profil.") is None


def test_filter_keeps_only_relevant_jobs():
    jobs = [_job(1, "Stage Data Engineer", ["Python"]),
            _job(2, "Stage Backend Developer", ["Java"])]
    _, terms = detect_target("stage en data engineering")
    result = filter_jobs(jobs, terms)
    assert [j.id for j in result] == [1]