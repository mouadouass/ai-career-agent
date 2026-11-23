from backend.services.job_matcher import MatchResult
from backend.services.verdict import verdict


def _r(**kw):
    base = dict(job_id=1, title="t", company="c", score=0.0,
                matched_required=[], missing_required=[], matched_nice=[], missing_nice=[])
    return MatchResult(**{**base, **kw})


def test_measured_shows_percentage():
    assert verdict(_r(score=87.0)) == "87 % (mesuré)"


def test_estimated_never_shows_percentage():
    v = verdict(_r(score=100.0, score_type="titre", role="Data Engineer"))
    assert "%" not in v and "estimé" in v


def test_not_evaluable():
    assert verdict(_r(evaluable=False, score_type="aucun")) == "non évaluée"