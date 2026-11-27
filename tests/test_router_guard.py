import pytest

from backend.agent import router


def _llm_must_not_run(message):
    raise AssertionError("le LLM ne doit pas être appelé pour du hors-sujet")


@pytest.mark.parametrize("message", [
    "Bonjour", "Merci beaucoup", "Raconte-moi une blague",
    "Donne-moi une recette de couscous", "Qui a gagné le match hier ?",
])
def test_out_of_scope_is_decided_without_llm(monkeypatch, message):
    monkeypatch.setattr(router, "_llm_intent", _llm_must_not_run)
    assert router.classify_intent(message) == "other"


@pytest.mark.parametrize("message", [
    "trouve moi un stge en data", "fais moi une roadmpa en cloud",
    "cherche offres de stagge informatique",
])
def test_typos_are_still_career_related(message):
    assert router.is_career_related(message)


def test_advice_rule_beats_wrong_llm(monkeypatch):
    monkeypatch.setattr(router, "_llm_intent", lambda m: "find_jobs")
    assert router.classify_intent("Quelle différence entre un stage PFE et un stage d'été ?") == "career_advice"