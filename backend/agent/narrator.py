from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate

from backend.agent.llm import get_llm
from backend.api.schemas.candidate import CandidateProfile

SUMMARY_PROMPT = ChatPromptTemplate.from_messages([
    ("system",
     "Tu es un conseiller de carrière pour étudiants marocains en informatique. "
     "Rédige en français une synthèse de 3 phrases maximum à partir des FAITS fournis, et rien d'autre. "
     "Interdiction d'ajouter une offre, une entreprise, un chiffre ou une compétence qui ne figure pas "
     "dans les faits. Ne recopie pas la liste : résume et donne une priorité claire."),
    ("human", "Demande de l'étudiant : {message}\n\nFAITS :\n{facts}"),
])

ADVICE_PROMPT = ChatPromptTemplate.from_messages([
    ("system",
     "Tu es un conseiller de carrière pour étudiants marocains en informatique. "
     "Réponds en français, en 6 phrases maximum, de façon concrète. "
     "Tu ne dois JAMAIS inventer d'offre de stage, d'entreprise, de lien ni de salaire précis. "
     "Si on te demande des offres, dis d'utiliser la recherche de stages de l'application. "
     "Profil de l'étudiant (peut être vide) : {profile}"),
    ("human", "{message}"),
])


def summarize(message: str, facts: str) -> str:
    """Synthèse en langage naturel de résultats déjà calculés. Vide si le LLM échoue."""
    try:
        chain = SUMMARY_PROMPT | get_llm(200) | StrOutputParser()
        return chain.invoke({"message": message, "facts": facts[:3000]}).strip()
    except Exception:
        return ""


def _profile_text(profile: CandidateProfile | None) -> str:
    if not profile:
        return "non fourni"
    skills = ", ".join(profile.programming_languages + profile.technical_skills)
    return f"compétences : {skills}. Projets : {', '.join(profile.projects)}"[:1500]


def advise(message: str, profile: CandidateProfile | None = None) -> str:
    """Conseil de carrière général, sans offres."""
    try:
        chain = ADVICE_PROMPT | get_llm(300) | StrOutputParser()
        return chain.invoke({"message": message, "profile": _profile_text(profile)}).strip()
    except Exception as e:
        return f"Je n'ai pas pu générer de conseil pour le moment ({e})."