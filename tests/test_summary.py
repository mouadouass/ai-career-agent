from backend.agent.graph import _summary
from backend.services.job_matcher import MatchResult


def _m(**kw):
    base = dict(job_id=1, title="Stage Cyber", company="PwC", score=100.0, score_type="titre",
                role="Cybersécurité", matched_required=["Linux"], missing_required=[],
                matched_nice=[], missing_nice=[])
    return MatchResult(**{**base, **kw})


def test_summary_uses_only_best_offer_gaps():
    state = {"matches": [_m(missing_required=["Nmap"]),
                         _m(job_id=2, title="Stage DevOps", missing_required=["Kubernetes"])]}
    s = _summary(state, "find_jobs")
    assert "Nmap" in s and "Kubernetes" not in s


def test_summary_no_invented_gap_when_profile_covers_all():
    s = _summary({"matches": [_m()]}, "find_jobs")
    assert "couvre" in s and "Python" not in s