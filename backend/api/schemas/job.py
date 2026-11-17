from pydantic import BaseModel, Field


class Job(BaseModel):
    id: int
    title: str
    company: str
    city: str | None = None
    description: str
    required_skills: list[str] = Field(default_factory=list)
    nice_to_have_skills: list[str] = Field(default_factory=list)
    experience_level: str = "stage"
    contract_type: str = "Stage PFE"
    source: str
    published_date: str | None = None
    url: str | None = None
    origin: str = "fictive"  # "fictive" ou "reelle"
    verified: bool = False