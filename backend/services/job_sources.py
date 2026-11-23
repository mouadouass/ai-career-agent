"""Recherche de vraies offres de stage via Careerjet (Maroc et France).

Pipeline : requêtes déduites du profil -> API -> filtre stages informatiques
-> dédoublonnage -> extraction des compétences (dictionnaire)
-> cache JSON (12 h) + SQLite.
"""
import hashlib
import json
import os
import re
import time
from email.utils import parsedate_to_datetime
from pathlib import Path

import httpx
from dotenv import load_dotenv

from backend.api.schemas.candidate import CandidateProfile
from backend.api.schemas.job import Job
from backend.database.connection import SessionLocal, engine
from backend.database.models import Base, JobRecord
from backend.services.skill_extractor import extract_skills

load_dotenv()
Base.metadata.create_all(engine)

API_URL = "https://search.api.careerjet.net/v4/query"
LOCALES = {"MA": "fr_MA", "FR": "fr_FR"}
CACHE_DIR = Path("data/cache")
CACHE_TTL = 12 * 3600  # 12 h : évite de consommer le quota
USER_AGENT = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/124.0 Safari/537.36"

# Le titre doit contenir un de ces mots (c'est un stage)...
INTERNSHIP_WORDS = ("stage", "stagiaire", "pfe", "intern", "internship")
# ...et aucun de ceux-ci (ce n'est pas un stage).
EXCLUDE_IN_TITLE = ("cdi", "cdd", "senior", "confirmé", "lead", "manager", "freelance")
# Domaine informatique / data (cherché dans le titre et la description)
IT_PATTERN = re.compile(
    r"(?<!\w)(data|informatique|développ\w*|developer|software|devops|cloud|"
    r"machine learning|intelligence artificielle|ia|ai|bi|power bi|sql|python|java|"
    r"web|full[- ]?stack|front|back|mobile|react|angular|node|php|laravel|javascript|"
    r"réseaux?|reseaux?|cyber\w*|sécurité|securite|security|soc|pentest|"
    r"système\w*|technolog\w*|analyst|analyste|big data|etl|infrastructure|applicatif)(?!\w)",
    re.IGNORECASE,
)

_ip_cache: str | None = None


def _public_ip() -> str:
    global _ip_cache
    if _ip_cache is None:
        try:
            _ip_cache = httpx.get("https://api.ipify.org", timeout=10.0).text.strip()
        except Exception:
            _ip_cache = "127.0.0.1"
    return _ip_cache

# domaine -> (compétences caractéristiques, requêtes de recherche)
DOMAINS = {
    "data_eng": ({"apache kafka", "apache spark", "apache airflow", "etl", "data warehouse"},
                 ["stage data engineer"]),
    "ml": ({"machine learning", "scikit-learn", "xgboost", "deep learning", "pytorch", "tensorflow"},
           ["stage machine learning"]),
    "ai": ({"rag", "embeddings", "chromadb", "nlp", "hugging face"},
           ["stage intelligence artificielle"]),
    "bi": ({"power bi", "pandas", "sql", "tableau", "excel"},
           ["stage data analyst"]),
    "cyber": ({"cybersécurité", "pentest", "owasp", "nmap", "siem", "wireshark", "kali linux",
               "metasploit", "splunk", "burp suite", "firewall", "wazuh"},
              ["stage cybersécurité", "stage sécurité informatique"]),
    "reseaux": ({"cisco", "vlan", "tcp/ip", "pfsense", "dns", "dhcp"},
                ["stage réseaux informatique"]),
    "web": ({"react", "angular", "next.js", "node.js", "laravel", "spring boot", "javascript",
             "typescript", "html", "css", "php", "tailwind css", "bootstrap"},
            ["stage développeur web", "stage full stack"]),
    "devops": ({"docker", "kubernetes", "ansible", "ci/cd", "terraform", "aws", "jenkins"},
               ["stage devops cloud"]),
}
MIN_HITS = 2  # un seul mot (ex. SQL) ne suffit pas à définir un domaine


def build_queries(profile: CandidateProfile, max_queries: int = 5) -> list[str]:
    """Requêtes déduites du domaine dominant du profil (sans LLM)."""
    skills = {s.lower() for s in profile.technical_skills + profile.programming_languages}
    scored = sorted(
        ((len(skills & keys), name) for name, (keys, _) in DOMAINS.items()),
        key=lambda x: -x[0],
    )
    queries: list[str] = []
    rank = 0
    for hits, name in scored:
        if hits < MIN_HITS:
            continue
        queries += DOMAINS[name][1][: 2 if rank == 0 else 1]  # le domaine principal en a 2
        rank += 1
    if len(queries) < max_queries:
        queries.append("stage informatique")
    return list(dict.fromkeys(queries))[:max_queries]

def _is_internship(title: str) -> bool:
    t = title.lower()
    if any(w in t for w in EXCLUDE_IN_TITLE):
        return False
    return any(w in t for w in INTERNSHIP_WORDS)

def _is_it(title: str, description: str) -> bool:
    return bool(IT_PATTERN.search(title))


def _iso_date(raw: str | None) -> str | None:
    if not raw:
        return None
    try:
        return parsedate_to_datetime(raw).date().isoformat()
    except Exception:
        return None


def _job_id(url: str) -> int:
    """Identifiant stable dérivé du lien (même offre = même id)."""
    return int(hashlib.sha1(url.encode("utf-8")).hexdigest()[:12], 16)


def _to_job(raw: dict) -> Job | None:
    url = raw.get("url") or raw.get("link")
    # Certains titres arrivent sous la forme "Titre | Ville (Maroc)" : on garde le titre
    title = (raw.get("title") or "").split(" | ")[0].strip()
    if not url or not title:
        return None
    description = (raw.get("description") or "").strip()
    if not _is_internship(title) or not _is_it(title, description):
        return None

    skills = extract_skills(f"{title}. {description}")
    text = f"{title} {description}".lower()
    return Job(
        id=_job_id(url),
        title=title,
        company=(raw.get("company") or "Non précisée").strip(),
        city=(raw.get("locations") or "").split(",")[0].strip() or None,
        description=description,
        required_skills=skills,
        nice_to_have_skills=[],
        contract_type="Stage PFE" if "pfe" in text else "Stage",
        source="Careerjet",
        published_date=_iso_date(raw.get("date")),
        url=url,
        origin="reelle",
        verified=False,
    )


def _dedupe(jobs: list[Job]) -> list[Job]:
    seen, out = set(), []
    for j in jobs:
        key = (j.title.lower(), (j.city or "").lower())
        if key not in seen:
            seen.add(key)
            out.append(j)
    return out


def _fetch(keyword: str, locale: str, key: str, referer: str) -> list[dict]:
    r = httpx.get(
        API_URL,
        params={
            "locale_code": locale,
            "keywords": keyword,
            "user_ip": _public_ip(),
            "user_agent": USER_AGENT,
            "page_size": 20,
        },
        auth=(key, ""),
        headers={"Referer": referer},
        timeout=30.0,
    )
    if r.status_code != 200:
        raise RuntimeError(f"Careerjet HTTP {r.status_code} : {r.text[:150]}")
    return r.json().get("jobs", [])


def save_jobs(jobs: list[Job]) -> None:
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


def search_real_jobs(
    profile: CandidateProfile, country: str = "MA", refresh: bool = False
) -> list[Job]:
    """Offres réelles pour un pays ('MA' ou 'FR'), avec cache de 12 h."""
    country = country.upper()
    if country not in LOCALES:
        raise ValueError("country doit valoir 'MA' ou 'FR'")

    queries = build_queries(profile)
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    cache_id = hashlib.sha1("|".join(queries).encode()).hexdigest()[:8]
    cache_file = CACHE_DIR / f"careerjet_{country}_{cache_id}.json"

    if not refresh and cache_file.exists() and time.time() - cache_file.stat().st_mtime < CACHE_TTL:
        return [Job(**j) for j in json.loads(cache_file.read_text(encoding="utf-8"))]

    key, referer = os.getenv("CAREERJET_KEY"), os.getenv("CAREERJET_REFERER")
    if not key or not referer:
        raise RuntimeError("CAREERJET_KEY et CAREERJET_REFERER doivent être définies dans .env")

    jobs: list[Job] = []
    for q in queries:
        for raw in _fetch(q, LOCALES[country], key, referer):
            job = _to_job(raw)
            if job:
                jobs.append(job)
    jobs = _dedupe(jobs)

    cache_file.write_text(
        json.dumps([j.model_dump() for j in jobs], ensure_ascii=False), encoding="utf-8"
    )
    save_jobs(jobs)
    return jobs


if __name__ == "__main__":
    import sys

    from backend.services.profile_store import get_or_build_profile

    country = sys.argv[1] if len(sys.argv) > 1 else "MA"
    profile, _ = get_or_build_profile("data/cvs/cv_test.pdf")
    print("Requêtes :", build_queries(profile))

    jobs = search_real_jobs(profile, country, refresh=True)
    with_skills = [j for j in jobs if j.required_skills]
    print(f"\n{len(jobs)} stages réels ({country}), dont {len(with_skills)} avec compétences détectées\n")
    for j in jobs[:15]:
        print(f"- {j.title} | {j.company} | {j.city} | {j.published_date}")
        print("   compétences :", ", ".join(j.required_skills) or "(aucune détectée)")