"""Usage : python -m scripts.match_real MA data/cvs/cv_cybersecurite_test.pdf"""
import sys

from backend.services.job_matcher import rank_jobs
from backend.services.job_sources import build_queries, search_real_jobs
from backend.services.profile_store import get_or_build_profile
from backend.services.verdict import verdict

country = sys.argv[1].upper() if len(sys.argv) > 1 else "MA"
pdf = sys.argv[2] if len(sys.argv) > 2 else "data/cvs/cv_test.pdf"

profile, _ = get_or_build_profile(pdf)
print("CV :", pdf)
print("Requêtes :", build_queries(profile))

jobs = search_real_jobs(profile, country)  # cache 12 h par profil et par pays
by_id = {j.id: j for j in jobs}
ranking = rank_jobs(profile, jobs)

print(f"\n=== {len(jobs)} stages réels ({country}) ===")
for i, r in enumerate(ranking[:10], 1):
    j = by_id[r.job_id]
    print(f"{i:2d}. {verdict(r)}  {r.title} [{j.city}]  ({j.company})")
    if r.evaluable:
        print(f"      OK : {', '.join(r.matched_required) or '-'}")
        print(f"      Manque : {', '.join(r.missing_required) or '-'}")