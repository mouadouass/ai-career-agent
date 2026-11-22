import httpx

API_URL = "http://127.0.0.1:8000"
TIMEOUT = 300.0  # le LLM sur CPU peut être lent


def _check(r: httpx.Response) -> dict | list:
    if r.status_code >= 400:
        try:
            detail = r.json().get("detail", r.text)
        except Exception:
            detail = r.text
        raise RuntimeError(f"Erreur {r.status_code} : {detail}")
    return r.json()


def analyze_cv(filename: str, content: bytes) -> dict:
    r = httpx.post(
        f"{API_URL}/cv/analyze",
        files={"file": (filename, content, "application/pdf")},
        timeout=TIMEOUT,
    )
    return _check(r)


def list_jobs(keyword: str | None = None, city: str | None = None) -> list:
    params = {k: v for k, v in {"keyword": keyword, "city": city}.items() if v}
    return _check(httpx.get(f"{API_URL}/jobs", params=params, timeout=30.0))


def ask_agent(message: str, cv_id: str | None) -> dict:
    payload = {"message": message, "cv_id": cv_id}
    return _check(httpx.post(f"{API_URL}/agent", json=payload, timeout=TIMEOUT))
