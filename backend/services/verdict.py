from backend.services.job_matcher import MatchResult


def verdict(r: MatchResult) -> str:
    """Pourcentage seulement s'il est mesuré, sinon un libellé honnête."""
    if not r.evaluable:
        return "non évaluée"
    if r.score_type == "competences":
        return f"{r.score:.0f} % (mesuré)"
    level = ("profil proche" if r.score >= 80
             else "partiellement proche" if r.score >= 50 else "éloigné")
    return f"{level} (estimé d'après le titre : {r.role})"