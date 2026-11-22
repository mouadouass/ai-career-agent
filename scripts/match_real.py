"""Compare le profil aux vraies offres. Usage : python -m scripts.match_real MA|FR"""
import sys

from backend.services.job_matcher import rank_jobs
from backend.services.job_sources import search_real_jobs
from backend.services.profile_store import get_or_build_profile

country = sys.argv[1].upper() if len(sys.argv) > 1 else "MA"
profile, _ = get_or_build_profile("data/cvs/cv_test.pdf")

jobs = search_real_jobs(profile, country)  # cache 12 h : pas de nouvel appel API
by_id = {j.id: j for j in jobs}
ranking = rank_jobs(profile, jobs)

print(f"\n=== {len(jobs)} stages réels ({country}) ===")
for i, r in enumerate(ranking[:20], 1):
    j = by_id[r.job_id]
    if not r.evaluable:
        print(f"{i:2d}.  n/a    {r.title} [{j.city}]  (non évaluée)")
        continue
    if r.score_type == "competences":
        verdict = f"{r.score:.0f} % (mesuré)"
    else:
        level = "profil proche" if r.score >= 80 else "partiellement proche" if r.score >= 50 else "éloigné"
        verdict = f"{level} (estimé d'après le titre : {r.role})"
    print(f"{i:2d}. {verdict}  {r.title} [{j.city}]")
    print(f"        OK : {', '.join(r.matched_required) or '-'}")
    print(f"        Manque : {', '.join(r.missing_required) or '-'}")
    print(f"        {j.company} | {j.published_date}")

rest = len(ranking) - 20
if rest > 0:
    print(f"\n... et {rest} autres offres")