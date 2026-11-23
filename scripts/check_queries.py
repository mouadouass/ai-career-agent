"""Usage : python -m scripts.check_queries"""
from pathlib import Path

from backend.services.build_profile import build_profile
from backend.services.job_sources import build_queries

for pdf in sorted(Path("data/cvs").glob("*.pdf")):
    print(pdf.name, "->", build_queries(build_profile(str(pdf))))