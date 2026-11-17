from pydantic import BaseModel, Field


class Education(BaseModel):
    degree: str
    institution: str | None = None
    period: str | None = None


class Experience(BaseModel):
    title: str
    company: str | None = None
    period: str | None = None
    stack: list[str] = Field(default_factory=list)


class CandidateProfile(BaseModel):
    name: str | None = None
    education: list[Education] = Field(default_factory=list)
    technical_skills: list[str] = Field(default_factory=list)
    programming_languages: list[str] = Field(default_factory=list)
    projects: list[str] = Field(default_factory=list)
    experience: list[Experience] = Field(default_factory=list)
    missing_info: list[str] = Field(default_factory=list)