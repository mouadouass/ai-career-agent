"""Précision@5 du classement. Usage : python -m scripts.eval_matching [MA|FR]"""
import json
import re
import sys
from pathlib import Path

from backend.services.job_matcher import rank_jobs
from backend.services.job_sources import search_real_jobs
from backend.services.profile_store import get_or_build_profile

K = 5
COUNTRY = sys.argv[1].upper() if len(sys.argv) > 1 else "FR"
I = re.IGNORECASE
DOMAINS = {  # CV -> domaine visé (règle sur le titre de l'offre)
    "data/cvs/cv_test.pdf": ("data", re.compile(
        r"data|machine learning|(?<!\w)(ia|ai)(?!\w)|intelligence artificielle|(?<!\w)bi(?!\w)|analyst", I)),
    "data/cvs/cv_dev_web_test.pdf": ("web", re.compile(
        r"\bweb\b|full[- ]?stack|front|back|d[ée]veloppeur|developer|react|angular|node|php|laravel", I)),
    "data/cvs/cv_cybersecurite_test.pdf": ("cyber", re.compile(
        r"cyber|s[ée]curit|security|(?<!\w)soc(?!\w)|pentest", I)),
}

out = {}
print(f"Pays : {COUNTRY}, K = {K}\n")
for pdf, (domain, rx) in DOMAINS.items():
    profile, _ = get_or_build_profile(pdf)
    try:
        jobs = search_real_jobs(profile, COUNTRY)
    except Exception as e:
        print(f"{pdf} : offres indisponibles ({e})\n")
        continue
    rel = [bool(rx.search(j.title)) for j in jobs]
    by_id = {j.id: bool(rx.search(j.title)) for j in jobs}
    ranking = rank_jobs(profile, jobs, use_semantic=False)
    top = ranking[:K]
    hits = sum(by_id[r.job_id] for r in top)
    pool_rel = sum(rel)
    random_p = pool_rel / len(jobs) if jobs else 0
    ceiling = min(K, pool_rel) / K
    print(f"{pdf} (domaine {domain}) : {len(jobs)} offres, {pool_rel} pertinentes")
    print(f"  Precision@{K} : {hits / K:.0%}   hasard : {random_p:.0%}   maximum possible : {ceiling:.0%}")
    for r in top:
        print(f"   [{'+' if by_id[r.job_id] else '-'}] {r.title}")
    print()
    out[pdf] = {"p_at_5": hits / K, "random": random_p, "ceiling": ceiling,
                "pool": len(jobs), "relevant_in_pool": pool_rel}

Path("data/evaluation").mkdir(parents=True, exist_ok=True)
Path(f"data/evaluation/results_matching_{COUNTRY}.json").write_text(
    json.dumps(out, indent=2), encoding="utf-8")