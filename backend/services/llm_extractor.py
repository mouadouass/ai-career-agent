import json
import time

import ollama

from backend.api.schemas.candidate import Education, Experience
from pydantic import BaseModel, Field

MODEL = "qwen2.5:1.5b"


class LLMExtraction(BaseModel):
    education: list[Education] = Field(default_factory=list)
    experience: list[Experience] = Field(default_factory=list)
    projects: list[str] = Field(default_factory=list)


PROMPT = """Tu analyses un CV. Extrais uniquement les informations \
présentes dans le texte. N'invente rien. Si une information est absente, \
laisse le champ vide ou null.

Champs demandés :
- education : diplômes (degree, institution, period)
- experience : stages et emplois (title, company, period, stack)
- projects : titres des projets académiques ou personnels

CV :
{cv_text}
"""


def extract_with_llm(cv_text: str) -> LLMExtraction:
    response = ollama.chat(
        model=MODEL,
        messages=[{"role": "user", "content": PROMPT.format(cv_text=cv_text)}],
        format=LLMExtraction.model_json_schema(),
        options={"temperature": 0, "num_ctx": 4096},
    )
    return LLMExtraction.model_validate_json(response.message.content)


if __name__ == "__main__":
    from backend.services.cv_parser import extract_text, clean_text

    text = clean_text(extract_text("data/cvs/cv_test.pdf"))
    start = time.time()
    result = extract_with_llm(text)
    print(f"Durée : {time.time() - start:.1f} s")
    print(result.model_dump_json(indent=2))