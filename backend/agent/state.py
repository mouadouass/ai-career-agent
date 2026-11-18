from typing import Any, TypedDict


class AgentState(TypedDict, total=False):
    message: str          # demande de l'utilisateur
    pdf_path: str         # chemin du CV
    intent: str           # intention détectée
    profile: Any          # CandidateProfile
    jobs: list            # offres
    matches: list         # résultats de matching
    gaps: list            # compétences manquantes (SkillGap)
    global_gaps: list     # compétences manquantes agrégées sur toutes les offres
    roadmap: list         # éléments de roadmap
    answer: str           # réponse finale
    note: str             # information affichée avant la réponse