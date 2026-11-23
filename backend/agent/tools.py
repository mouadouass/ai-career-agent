from backend.api.schemas.candidate import CandidateProfile
from backend.api.schemas.job import Job
from backend.services.job_matcher import MatchResult, rank_jobs
from backend.services.job_sources import search_real_jobs
from backend.services.job_store import load_jobs
from backend.services.profile_store import get_or_build_profile
from backend.services.roadmap_generator import RoadmapItem, generate_roadmap
from backend.services.skill_analyzer import SkillGap, analyze_gap


def analyze_cv(pdf_path: str) -> CandidateProfile:
    """Analyse un CV PDF et retourne le profil structuré (avec cache)."""
    profile, _ = get_or_build_profile(pdf_path)
    return profile


def get_jobs(profile: CandidateProfile, country: str = "MA", demo: bool = False) -> list[Job]:
    """Offres réelles (Careerjet, cache 12 h) ou offres fictives en mode démo."""
    if demo:
        return load_jobs(origin="fictive")
    return search_real_jobs(profile, country)


def search_jobs(keyword: str | None = None, city: str | None = None,
                origin: str | None = "fictive") -> list[Job]:
    """Recherche par mot-clé et ville dans la base locale (fictives par défaut)."""
    jobs = load_jobs(origin=origin)
    if keyword:
        k = keyword.lower()
        jobs = [
            j for j in jobs
            if k in j.title.lower()
            or k in j.description.lower()
            or any(k in s.lower() for s in j.required_skills + j.nice_to_have_skills)
        ]
    if city:
        jobs = [j for j in jobs if j.city and j.city.lower() == city.lower()]
    return jobs


def match_profile(profile: CandidateProfile, jobs: list[Job], top_n: int = 3) -> list[MatchResult]:
    return rank_jobs(profile, jobs)[:top_n]


def analyze_skills(profile: CandidateProfile, job: Job) -> SkillGap:
    return analyze_gap(profile, job)


def build_roadmap(profile: CandidateProfile, jobs: list[Job], top_n: int = 5) -> list[RoadmapItem]:
    return generate_roadmap(profile, jobs, top_n=top_n)