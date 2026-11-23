from typing import Literal

from fastapi import APIRouter
from pydantic import BaseModel, Field

from backend.agent.graph import run_agent
from backend.api.routes.cv import cv_path

router = APIRouter(prefix="/agent", tags=["agent"])


class AgentRequest(BaseModel):
    message: str = Field(min_length=1, max_length=1000)
    cv_id: str | None = None
    country: Literal["MA", "FR"] = "MA"
    demo: bool = False


class AgentResponse(BaseModel):
    intent: str
    answer: str


@router.post("", response_model=AgentResponse)
def ask_agent(req: AgentRequest):
    pdf = str(cv_path(req.cv_id)) if req.cv_id else None
    state = run_agent(req.message, pdf, req.country, req.demo)
    return AgentResponse(intent=state.get("intent", "other"), answer=state["answer"])