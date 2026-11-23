from backend.api.schemas.candidate import CandidateProfile
from backend.services.job_sources import build_queries


def _p(skills):
    return CandidateProfile(name="T", education=[], technical_skills=skills,
                            programming_languages=[], projects=[], experience=[], missing_info=[])


def test_cyber_profile_gets_cyber_queries():
    q = build_queries(_p(["Cybersécurité", "Nmap", "SIEM", "Linux"]))
    assert q[0] == "stage cybersécurité"


def test_web_profile_gets_web_queries():
    q = build_queries(_p(["React", "Node.js", "Next.js", "Git"]))
    assert "stage développeur web" in q


def test_data_profile_gets_data_queries():
    q = build_queries(_p(["Apache Kafka", "Apache Spark", "Apache Airflow", "ETL"]))
    assert "stage data engineer" in q


def test_never_more_than_max_queries():
    assert len(build_queries(_p(["React", "Nmap", "SIEM", "Docker", "Ansible", "Cisco", "VLAN"]))) <= 5