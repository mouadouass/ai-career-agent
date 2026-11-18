from backend.api.schemas.candidate import CandidateProfile
from backend.api.schemas.job import Job
from backend.services.job_matcher import MatchResult, rank_jobs
from backend.services.job_store import load_jobs
from backend.services.profile_store import get_or_build_profile
from backend.services.roadmap_generator import RoadmapItem, generate_roadmap
from backend.services.skill_analyzer import SkillGap, aggregate_gaps, analyze_gap


def analyze_cv(pdf_path: str) -> CandidateProfile:
    """Analyse un CV PDF et retourne le profil structuré (avec cache)."""
    profile, _ = get_or_build_profile(pdf_path)
    return profile


def search_jobs(keyword: str | None = None, city: str | None = None) -> list[Job]:
    """Recherche simple dans les offres par mot-clé (titre, description, compétences) et ville."""
    jobs = load_jobs()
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
    """Classe les offres selon le profil (score compétences + départage sémantique)."""
    return rank_jobs(profile, jobs)[:top_n]


def analyze_skills(profile: CandidateProfile, job: Job) -> SkillGap:
    """Compétences maîtrisées et manquantes pour une offre."""
    return analyze_gap(profile, job)


def build_roadmap(profile: CandidateProfile, jobs: list[Job], top_n: int = 5) -> list[RoadmapItem]:
    """Roadmap d'apprentissage priorisée sur un ensemble d'offres."""
    return generate_roadmap(profile, jobs, top_n=top_n)


if __name__ == "__main__":
    profile = analyze_cv("data/cvs/cv_test.pdf")
    jobs = search_jobs(keyword="data")
    print(len(jobs), "offres contenant 'data'")
    for r in match_profile(profile, jobs):
        print(f"{r.score:5.1f} %  {r.title}")
    gap = analyze_skills(profile, jobs[0])
    print("Manque (haute) pour", gap.title, ":", ", ".join(gap.missing_high) or "-")