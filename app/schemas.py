import re
import json
from pydantic import BaseModel, Field, field_validator

class Education(BaseModel):
    institution: str
    degree: str
    year: str | None = None

class Experience(BaseModel):
    company:str
    role: str
    duration: str | None = None
    bullets: list[str] = []

class Project(BaseModel):
    name: str
    description: str | None = None
    tech_stack: list[str] = []
    bullets: list[str] = []
    link: str | None = None
    project_type: str | None = None

class SkillGroup(BaseModel):
    category: str
    items: list[str] = []

class CVData(BaseModel):
    name: str
    email: str | None = None
    skills: list[str] = []
    education: list[Education] = []
    experience: list[Experience] = []
    projects: list[Project] = []
    summary: str | None = None
    skill_groups: list[SkillGroup] = []
    certifications: list[str] = []

class SectionScore(BaseModel):
    section: str
    score: int = Field(ge=0, le=10)
    strengths: list[str] = []
    issues: list[str] = []
    fix: str

    @field_validator("strengths", "issues", mode="before")
    @classmethod
    def parse_stringified_list(cls, v):
        if isinstance(v, str):
            s = v.strip()
            try:
                parsed = json.loads(s)
                if isinstance(parsed, list):
                    return parsed
            except json.JSONDecodeError:
                pass
            if s.startswith("[") and s.endswith("]"):
                parts = re.split(r"\]\s*\[", s[1:-1])
                return [p.strip() for p in parts if p.strip()]
            return [s]
        return v

    @field_validator("fix", mode="after")
    @classmethod
    def normalize_fix(cls, v: str) -> str:
        v = v.strip()
        return "" if v.lower().rstrip(".") in {"none", "n/a", "na", "nothing", "no fix needed"} else v

    @field_validator("issues", mode="after")
    @classmethod
    def drop_banned_issues(cls, v: list[str]) -> list[str]:
        return [i for i in v if "proficien" not in i.lower()]

class JobDescription(BaseModel):
    title: str
    required_skills: list[str] = []
    preferred_skills: list[str] = []

class SkillMatch(BaseModel):
    skill: str
    status: str  # "evidenced" | "listed_only" | "missing"

class JDMatch(BaseModel):
    job_title: str
    match_score: int
    required: list[SkillMatch]
    preferred: list[SkillMatch]
    missing_required: list[str]

class RatingResponse(BaseModel):
    overall_score: int = Field(ge=0, le=100)
    sections: list[SectionScore]
    top_fixes: list[str]
    notes: list[str] = []
    jd_match: JDMatch | None = None

class Problem(BaseModel):
    section: str
    reason: str

class CriticVerdict(BaseModel):
    problems: list[Problem] = []

class QAAnswer(BaseModel):
    answer:str
    found_in_cv: bool = True
    
