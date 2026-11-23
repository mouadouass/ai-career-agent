import pytest

from backend.agent import router

CASES = [
    ("Analyse mon CV.", "analyze_cv"),
    ("Trouve-moi des stages adaptés à mon profil.", "find_jobs"),
    ("Quelles compétences me manquent pour devenir AI Engineer ?", "skills_gap"),
    ("Construis-moi une roadmap pour trouver un stage en Data Engineering.", "roadmap"),
    ("Quelles sont les trois meilleures offres pour mon profil ?", "find_jobs"),
    ("Comment préparer ma lettre de motivation ?", "career_advice"),
    ("Quels métiers existent en cybersécurité ?", "career_advice"),
    ("Quel temps fait-il demain ?", "other"),
]


@pytest.mark.parametrize("message,expected", CASES)
def test_keyword_fallback(message, expected):
    assert router.keyword_fallback(message) == expected


def test_falls_back_to_keywords_when_llm_fails(monkeypatch):
    def boom(message):
        raise RuntimeError("llm indisponible")
    monkeypatch.setattr(router, "_llm_intent", boom)
    assert router.classify_intent("Trouve-moi des stages") == "find_jobs"


def test_keywords_correct_a_wrong_other(monkeypatch):
    monkeypatch.setattr(router, "_llm_intent", lambda m: "other")
    assert router.classify_intent("Donne-moi des offres de stage") == "find_jobs"


def test_other_is_kept_without_keywords(monkeypatch):
    monkeypatch.setattr(router, "_llm_intent", lambda m: "other")
    assert router.classify_intent("Quel temps fait-il demain ?") == "other"