"""Test Careerjet : couverture du Maroc (clé lue dans .env, jamais affichée)."""
import os

import httpx
from dotenv import load_dotenv

load_dotenv()
KEY = os.getenv("CAREERJET_KEY")
REFERER = os.getenv("CAREERJET_REFERER")
if not REFERER:
    raise SystemExit("CAREERJET_REFERER manquante dans .env")
if not KEY:
    raise SystemExit("CAREERJET_KEY manquante dans .env")

URL = "https://search.api.careerjet.net/v4/query"
USER_AGENT = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/124.0 Safari/537.36"


def public_ip() -> str:
    try:
        return httpx.get("https://api.ipify.org", timeout=10.0).text.strip()
    except Exception:
        return "127.0.0.1"


IP = public_ip()

TESTS = [
    ("fr_MA", "stage data", "Casablanca"),
    ("fr_MA", "stage informatique", "Rabat"),
    ("fr_MA", "stage développeur", "Maroc"),
    ("fr_MA", "stage machine learning", ""),
    ("fr_FR", "stage data", "Paris"),  # témoin : la France doit marcher
]

for locale, kw, loc in TESTS:
    params = {
        "locale_code": locale,
        "keywords": kw,
        "location": loc,
        "user_ip": IP,
        "user_agent": USER_AGENT,
        "page_size": 10,
    }
    try:
        r = httpx.get(
            URL, params=params, auth=(KEY, ""),
            headers={"Referer": REFERER}, timeout=30.0,
        ) 
    except Exception as e:
        print(f"{locale} | {kw:24} | {loc:11} | erreur {type(e).__name__}")
        continue

    if r.status_code != 200:
        print(f"{locale} | {kw:24} | {loc:11} | HTTP {r.status_code} | {r.text[:150]}")
        continue

    data = r.json()
    jobs = data.get("jobs", [])
    print(f"{locale} | {kw:24} | {loc:11} | HTTP 200 | type {data.get('type')} | hits {data.get('hits')} | reçues {len(jobs)}")
    for j in jobs[:3]:
        print("    -", j.get("title"), "|", j.get("company"), "|", j.get("locations"))
        print("      date:", j.get("date"), "| description:", len(j.get("description") or ""), "caractères")