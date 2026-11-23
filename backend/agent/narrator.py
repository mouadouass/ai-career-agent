from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate

from backend.agent.llm import get_llm
from backend.api.schemas.candidate import CandidateProfile

ADVICE_PROMPT = ChatPromptTemplate.from_messages([
    ("system",
     "Tu es un conseiller de carrière pour étudiants marocains en informatique. "
     "Tutoie l'étudiant. Réponds en français, en 5 phrases maximum, de façon concrète et variée. "
     "Ne recopie jamais la liste des compétences : cite-en 3 au maximum, les plus utiles pour la question. "
     "Tu ne dois JAMAIS inventer d'offre de stage, d'entreprise, de lien ni de salaire précis. "
     "Si on te demande des offres, dis d'utiliser la recherche de stages de l'application. "
     "Aperçu du profil de l'étudiant (peut être vide) : {profile}"),
    ("human", "{message}"),
])


def _profile_text(profile: CandidateProfile | None) -> str:
    """Aperçu court du profil : le modèle de 1,5B se perd avec trop de données."""
    if not profile:
        return "non fourni"
    skills = (profile.programming_languages + profile.technical_skills)[:8]
    projects = profile.projects[:4]
    return f"compétences principales : {', '.join(skills)}. Projets : {' ; '.join(projects)}"


def _complete_sentences(text: str) -> str:
    """Si la réponse est coupée, on garde jusqu'à la dernière phrase complète."""
    text = text.strip()
    if not text or text[-1] in ".!?":
        return text
    cut = max(text.rfind("."), text.rfind("!"), text.rfind("?"))
    return text[: cut + 1] if cut > 0 else text


def advise(message: str, profile: CandidateProfile | None = None) -> str:
    """Conseil de carrière général, sans offres."""
    try:
        chain = ADVICE_PROMPT | get_llm(300) | StrOutputParser()
        out = chain.invoke({"message": message, "profile": _profile_text(profile)})
        return _complete_sentences(out)
    except Exception as e:
        return f"Je n'ai pas pu générer de conseil pour le moment ({e})."