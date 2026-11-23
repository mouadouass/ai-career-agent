from backend.agent.narrator import _complete_sentences, _profile_text
from backend.api.schemas.candidate import CandidateProfile


def test_cut_answer_is_trimmed_to_last_full_sentence():
    assert _complete_sentences("Première phrase. Deuxième phrase. Troisième cou") == \
        "Première phrase. Deuxième phrase."


def test_complete_answer_is_unchanged():
    assert _complete_sentences("Tout va bien.") == "Tout va bien."


def test_profile_preview_is_short():
    p = CandidateProfile(name="T", education=[], experience=[], missing_info=[],
                         technical_skills=[f"S{i}" for i in range(40)],
                         programming_languages=["Python"],
                         projects=[f"P{i}" for i in range(10)])
    text = _profile_text(p)
    assert "S30" not in text and "P8" not in text