from backend.services.job_matcher import rank_jobs
from backend.services.job_store import load_jobs
from backend.services.profile_store import get_or_build_profile


def test_weak_profile_scores_lower_than_rich_profile():
    rich, _ = get_or_build_profile("data/cvs/cv_test.pdf")
    weak = rich.model_copy(
        update={"technical_skills": [], "programming_languages": ["Python"]}
    )
    jobs = load_jobs()

    best_rich = rank_jobs(rich, jobs, use_semantic=False)[0].score
    best_weak = rank_jobs(weak, jobs, use_semantic=False)[0].score

    assert best_weak < best_rich


def test_scores_are_between_0_and_100():
    rich, _ = get_or_build_profile("data/cvs/cv_test.pdf")
    for r in rank_jobs(rich, load_jobs(), use_semantic=False):
        assert 0 <= r.score <= 100