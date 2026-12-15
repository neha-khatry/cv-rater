import os
import re
from app.cache import cache_get, cache_set
from app.llm import get_llm, invoke_structured
from app.schemas import CVData, JobDescription, JDMatch, SkillMatch

JD_PROMPT = """Extract hiring requirements from this job description.
Rules:
- `required_skills`: tools, languages, libraries, frameworks and techniques the posting requires.
- `preferred_skills`: those marked as nice to have, preferred, or a plus.
- Use short names only (e.g. "Django", not "experience with Django web framework").
- Only include skills literally mentioned. Never add skills you think the role needs.
- Ignore soft skills, degrees and years of experience."""

SYNONYMS = [
    {"django rest framework", "drf", "django rest"},
    {"scikit-learn", "sklearn", "scikit learn"},
    {"postgresql", "postgres"},
    {"machine learning", "ml"},
    {"rest api", "rest apis", "restful api", "restful apis"},
    {"natural language processing", "nlp"},
    {"javascript", "js"},
]

def variants(skill: str) -> set[str]:
    s = skill.lower().strip()
    for group in SYNONYMS:
        if s in group:
            return group
    return {s}

def contains(text: str, term: str) -> bool:
    pattern = r"(?<![a-z0-9])" + re.escape(term) + r"(?![a-z0-9])"
    return re.search(pattern, text) is not None

def mentioned(text: str, skill: str) -> bool:
    return any(contains(text, v) for v in variants(skill))

async def parse_jd(jd_text: str) -> JobDescription:
    key = f"{os.getenv('OPENROUTER_MODEL')}|{JD_PROMPT}|{jd_text}"
    cached = cache_get("jd", key, JobDescription)
    if cached:
        print("[cache] jd hit")
        return cached

    llm = get_llm().with_structured_output(JobDescription, method="function_calling")
    jd = await invoke_structured(llm, [("system", JD_PROMPT), ("user", jd_text)])

    # grounding: a skill must literally appear in the JD text
    lowered = jd_text.lower()
    jd.required_skills = [s for s in jd.required_skills if mentioned(lowered, s)]
    jd.preferred_skills = [s for s in jd.preferred_skills if mentioned(lowered, s)]

    cache_set("jd", key, jd)
    return jd

def match_jd(cv: CVData, jd: JobDescription) -> JDMatch:
    evidence_parts = []
    for p in cv.projects:
        evidence_parts += [p.name, p.description or "", *p.tech_stack, *p.bullets]
    for e in cv.experience:
        evidence_parts += [e.role, *e.bullets]
    evidence = " ".join(evidence_parts).lower()
    listed = " ".join(cv.skills).lower()

    def check(skill: str) -> SkillMatch:
        if mentioned(evidence, skill):
            return SkillMatch(skill=skill, status="evidenced")
        if mentioned(listed, skill):
            return SkillMatch(skill=skill, status="listed_only")
        return SkillMatch(skill=skill, status="missing")

    required = [check(s) for s in jd.required_skills]
    preferred = [check(s) for s in jd.preferred_skills]

    value = {"evidenced": 1.0, "listed_only": 0.5, "missing": 0.0}

    def ratio(matches: list[SkillMatch]) -> float:
        return sum(value[m.status] for m in matches) / len(matches) if matches else 1.0

    if required and preferred:
        score = 0.7 * ratio(required) + 0.3 * ratio(preferred)
    else:
        score = ratio(required or preferred)

    return JDMatch(
        job_title=jd.title,
        match_score=round(score * 100),
        required=required,
        preferred=preferred,
        missing_required=[m.skill for m in required if m.status == "missing"],
    )