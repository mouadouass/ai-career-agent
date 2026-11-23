from backend.api.schemas.candidate import CandidateProfile
from backend.api.schemas.job import Job
from backend.services.job_matcher import rank_jobs


def _job(i, title):
    return Job(id=i, title=title, company="X", description="d", source="test")


def test_specialised_match_beats_generic_one():
    profile = CandidateProfile(
        name="T", education=[], projects=[], experience=[], missing_info=[],
        technical_skills=["Cybersécurité", "Linux", "Pentest", "Nmap", "Wireshark",
                          "SIEM", "Firewall", "Git", "SQL"],
        programming_languages=["Python", "Java"],
    )
    jobs = [_job(1, "Stagiaire Développeur"), _job(2, "Stage - Consultant en Cybersécurité")]
    ranking = rank_jobs(profile, jobs, use_semantic=False)
    assert ranking[0].job_id == 2


def test_generic_title_is_not_evaluated():
    profile = CandidateProfile(name="T", education=[], projects=[], experience=[],
                               missing_info=[], technical_skills=["Linux"],
                               programming_languages=["Python"])
    r = rank_jobs(profile, [_job(1, "Stagiaire Maintenance Informatique")], use_semantic=False)[0]
    assert r.evaluable is False