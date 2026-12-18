import json
import os
import re
from app.cache import cache_get, cache_set
from app.llm import get_llm, invoke_structured
from app.schemas import CVData, RatingResponse, CriticVerdict

CRITIC_PROMPT = """You audit CV feedback for factual errors.
You receive FACTS (ground truth computed by code), the CV DATA, and the FEEDBACK.
Flag a problem ONLY when the feedback:
- states something contradicted by the FACTS or CV DATA (for example says links are missing when has_link is true),
- asks the candidate to add something that is already present, or
- recommends specific skills or tools that the CV does not list.
Do NOT flag style, tone or opinions. If the feedback is factually fine, return no problems.
Each problem: the section name and a one-sentence reason that cites the fact."""

def build_facts(cv: CVData) -> dict:
    has_number = lambda s: bool(re.search(r"\d", s))
    return {
        "skills_count": len(cv.skills),
        "education_entries": len(cv.education),
        "experience_entries": len(cv.experience),
        "projects": [
            {
                "name": p.name,
                "has_link": bool(p.link),
                "has_tech_stack": bool(p.tech_stack),
                "bullet_count": len(p.bullets),
                "bullets_with_numbers": sum(has_number(b) for b in p.bullets),
            }
            for p in cv.projects
        ],
    }

async def critique(cv: CVData, rating: RatingResponse) -> CriticVerdict:
    payload = json.dumps({
        "facts": build_facts(cv),
        "cv": cv.model_dump(exclude_none=True),
        "feedback": [r.model_dump() for r in rating.sections],
    }, indent=2)

    key = f"{os.getenv('OPENROUTER_MODEL')}|{CRITIC_PROMPT}|{payload}"
    cached = cache_get("critic", key, CriticVerdict)
    if cached:
        print("[cache] critic hit")
        return cached

    llm = get_llm().with_structured_output(CriticVerdict, method="function_calling")
    verdict = await invoke_structured(llm, [("system", CRITIC_PROMPT), ("user", payload)])

    valid = {r.section for r in rating.sections}
    verdict.problems = [p for p in verdict.problems if p.section in valid]

    cache_set("critic", key, verdict)
    return verdict