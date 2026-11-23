from backend.services.role_estimator import estimate_skills


def test_web_title_gets_web_role():
    assert estimate_skills("Stagiaire en Développement Web - Casablanca")[0] == "Développement web"


def test_cyber_title_gets_cyber_role():
    assert estimate_skills("Stage - Consultant en Cybersécurité")[0] == "Cybersécurité"


def test_generic_maintenance_title_has_no_role():
    assert estimate_skills("Stagiaire Maintenance Informatique")[0] is None