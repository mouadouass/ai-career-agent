import httpx

API_URL = "http://127.0.0.1:8000"
TIMEOUT = 300.0


def _check(r: httpx.Response):
    if r.status_code >= 400:
        try:
            detail = r.json().get("detail", r.text)
        except Exception:
            detail = r.text
        raise RuntimeError(f"Erreur {r.status_code} : {detail}")
    return r.json()


def analyze_cv(filename: str, content: bytes) -> dict:
    r = httpx.post(f"{API_URL}/cv/analyze",
                   files={"file": (filename, content, "application/pdf")}, timeout=TIMEOUT)
    return _check(r)


def ranked_jobs(cv_id: str, country: str, demo: bool) -> list:
    r = httpx.get(f"{API_URL}/jobs/ranked",
                  params={"cv_id": cv_id, "country": country, "demo": demo}, timeout=TIMEOUT)
    return _check(r)


def ask_agent(message: str, cv_id: str | None, country: str, demo: bool) -> dict:
    payload = {"message": message, "cv_id": cv_id, "country": country, "demo": demo}
    return _check(httpx.post(f"{API_URL}/agent", json=payload, timeout=TIMEOUT))