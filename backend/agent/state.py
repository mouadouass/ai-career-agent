from typing import Any, TypedDict


class AgentState(TypedDict, total=False):
    message: str
    pdf_path: str
    country: str          # "MA" ou "FR"
    demo: bool            # True = offres fictives
    intent: str
    profile: Any
    jobs: list
    matches: list
    gaps: list
    global_gaps: list
    roadmap: list
    answer: str
    note: str