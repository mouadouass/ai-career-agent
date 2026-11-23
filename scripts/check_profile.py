"""Usage : python -m scripts.check_profile data/cvs/cv_dev_web_test.pdf"""
import sys
import time

from backend.services.build_profile import build_profile
from backend.services.cv_parser import clean_text, extract_text
from backend.services.section_splitter import split_sections

path = sys.argv[1]
sections = split_sections(clean_text(extract_text(path)))
print("Sections :", {k: len(v) for k, v in sections.items()})

start = time.time()
p = build_profile(path)
print(f"Durée : {time.time() - start:.0f} s")
print("Nom        :", p.name)
print("Formation  :", [e.degree for e in p.education])
print("Expérience :", [(x.title, x.company, x.stack) for x in p.experience])
print("Projets    :", p.projects)
print("Langages   :", p.programming_languages)
print("Compétences:", p.technical_skills)
print("Manquant   :", p.missing_info)