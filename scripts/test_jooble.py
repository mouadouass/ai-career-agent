"""Test Jooble : la France est-elle couverte ? (clé lue dans .env, jamais affichée)"""
import os

import httpx
from dotenv import load_dotenv

load_dotenv()
KEY = os.getenv("JOOBLE_KEY")
if not KEY:
    raise SystemExit("JOOBLE_KEY manquante dans .env")

TESTS = [
    ("stage data", "Paris, France"),
    ("stage informatique", "Lyon, France"),
    ("alternance développeur", "Paris"),
    ("stage", "Toulouse, France"),
    ("stage data", "Bruxelles, Belgique"),
    ("stage data", "Montréal, Canada"),
]

for kw, loc in TESTS:
    r = httpx.post(
        f"https://jooble.org/api/{KEY}",
        json={"keywords": kw, "location": loc},
        timeout=30.0,
    )
    total = r.json().get("totalCount") if r.status_code == 200 else r.text[:60]
    print(f"{kw:24} | {loc:20} | HTTP {r.status_code} | total {total}")
    if r.status_code == 200:
        for j in r.json().get("jobs", [])[:2]:
            print("    -", j.get("title"), "|", j.get("company"), "|", j.get("location"))