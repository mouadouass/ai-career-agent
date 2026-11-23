from fastapi.testclient import TestClient

from backend.main import app

client = TestClient(app)


def test_health():
    assert client.get("/health").json() == {"status": "ok"}


def test_jobs_list_not_empty():
    r = client.get("/jobs")
    assert r.status_code == 200
    assert len(r.json()) > 0


def test_upload_rejects_non_pdf():
    r = client.post("/cv/analyze", files={"file": ("x.pdf", b"pas un pdf", "application/pdf")})
    assert r.status_code == 400


def test_agent_rejects_invalid_cv_id():
    r = client.post("/agent", json={"message": "Analyse mon CV.", "cv_id": "../secret"})
    assert r.status_code == 400


def test_agent_rejects_unknown_cv_id():
    r = client.post("/agent", json={"message": "Analyse mon CV.", "cv_id": "0" * 32})
    assert r.status_code == 404


def test_agent_rejects_empty_message():
    r = client.post("/agent", json={"message": ""})
    assert r.status_code == 422

def test_ranked_rejects_invalid_cv_id():
    r = client.get("/jobs/ranked", params={"cv_id": "../x"})
    assert r.status_code == 400    