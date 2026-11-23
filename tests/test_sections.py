from backend.services.build_profile import extract_name
from backend.services.llm_extractor import extract_projects
from backend.services.section_splitter import split_sections


def test_headings_without_accents_and_apostrophe():
    text = ("Yasmine El Idrissi\nPROFIL\nabc\nEXPERIENCE PROFESSIONNELLE\nx\n"
            "PROJETS\nSite A\n- truc\nCENTRES D'INTERET\nfoot")
    s = split_sections(text)
    assert {"experience", "projets", "loisirs"} <= set(s)
    assert "Site A" in s["projets"]
    assert "foot" not in s["projets"]


def test_headings_with_accents():
    s = split_sections("COMPÉTENCES TECHNIQUES\nPython\nPROJETS ACADÉMIQUES\nRAG")
    assert "competences" in s and "projets" in s


def test_certifications_do_not_pollute_experience():
    s = split_sections("EXPERIENCE PROFESSIONNELLE\nStage X\nCERTIFICATIONS\nCCNA")
    assert "CCNA" not in s["experience"]


def test_uppercase_projects_rule():
    text = "PLATEFORME DE RECOMMANDATION\n— Python\nStack : Python"
    assert extract_projects(text) == ["PLATEFORME DE RECOMMANDATION"]


def test_name_mixed_case():
    assert extract_name("Yasmine El Idrissi\nEtudiante ingenieure") == "Yasmine El Idrissi"


def test_name_uppercase_two_lines():
    assert extract_name("OMAR\nBENJELLOUN\nIngenieur") == "OMAR BENJELLOUN"