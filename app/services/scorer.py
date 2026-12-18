import asyncio
import json
from langchain_core.prompts import ChatPromptTemplate
from app.llm import get_llm, invoke_structured
from app.schemas import CVData, SectionScore, RatingResponse
import os 
from app.cache import cache_get, cache_set

RUBRICS = {
    "skills": "Specific named tools, libraries and techniques (no vague filler), grouped logically, easy to scan.",
    "experience": "Action-led bullets, quantified impact, clear scope and role, concise.",
    "projects": "Each project shows what it does, the tech stack, the candidate's own contribution, and measurable results where possible. Links are a bonus.",
    "education": "Degree, institution and dates are clear. Coursework or achievements are a bonus, not a requirement.",
}

WEIGHTS = {"experience": 0.35, "projects": 0.30, "skills": 0.20, "education":0.15}
OPTIONAL = {"experience"}

prompt = ChatPromptTemplate.from_messages([
    ("system",
     "You are a strict but fair reviewer scoring ONE section of a student or early-career CV.\n"
     "Rubric: {rubric}\n"
     "Scale: 5 = typical student CV, 7 = strong, 9+ = exceptional. Use 0-2 only if the section is nearly empty.\n"
     "Rules:\n"
     "- Judge ONLY the content provided. Never assume anything about other sections.\n"
     "- `strengths` and `issues`: at most 3 each, one short sentence each, quoting the CV's own wording.\n"
     "- `fix`: ONE concrete action, max 2 sentences.\n"
     "- Never invent facts, metrics or context. In examples use placeholders like [X%] or [problem].\n"
     "- Never suggest adding tools or skills the candidate has not listed.\n"
     "- Do not comment on date formats, abbreviations, or fields like project type or labels. Never suggest changing dates. \n"
     "- Action verbs such as Build, Developed or Implemented count as the candidate's own contribution.\n"
     "- Ignore trivia a recruiter would not care about (abbreviations, minor formatting)."),
    ("user", 
     "Section: {section}\n\nContent:\n{content}\n\n"
     "Reviewer correction (adjust your feedback accordingly, or 'none'): {note}"
     ),
])

def to_text(value) -> str:
    if not value:
        return ""
    return json.dumps(
        [v.model_dump() if hasattr(v, "model_dump") else v for v in value],
        indent=2,
    )

async def score_section(section: str, content: str, note: str | None = None) -> SectionScore:
    if not content:
        return SectionScore(section=section, score=0, fix="Add this section to your CV.")

    key = f"{os.getenv('OPENROUTER_MODEL')}|{prompt!r}|{RUBRICS[section]}|{section}|{content}|{note}"
    cached = cache_get("score", key, SectionScore)
    if cached:
        print(f"[cache] score hit: {section}")
        return cached

    chain = prompt | get_llm().with_structured_output(SectionScore, method="function_calling")
    result = await invoke_structured(
        chain,
        {"section": section, "rubric": RUBRICS[section], "content": content, "note": note or "none"},
    )
    result.section = section
    cache_set("score", key, result)
    return result

def build_rating(results: list[SectionScore], skipped: list[str]) -> RatingResponse:
    total_weight = sum(WEIGHTS[r.section] for r in results)
    overall = round(sum(r.score * WEIGHTS[r.section] for r in results) / total_weight * 10)
    weakest = sorted(
        results, key=lambda r: WEIGHTS[r.section] * (10 - r.score), reverse=True
    )[:2]
    return RatingResponse(
        overall_score=overall,
        sections=results,
        top_fixes=[f"{r.section}: {r.fix}" for r in weakest],
        notes=[f"{n}: not on CV, excluded from the score" for n in skipped],
    )

async def score_cv(
    cv: CVData,
    previous: RatingResponse | None = None,
    notes: dict[str, str] | None = None,
) -> RatingResponse:
    content = {
        "skills": to_text(cv.skills),
        "experience": to_text(cv.experience),
        "projects": to_text(cv.projects),
        "education": to_text(cv.education),
    }
    skipped = [n for n, c in content.items() if not c and n in OPTIONAL]
    active = {n: c for n, c in content.items() if n not in skipped}

    notes = notes or {}
    kept = {r.section: r for r in previous.sections} if previous else {}

    async def run(name: str, text: str) -> SectionScore:
        if name in kept and name not in notes:
            return kept[name]
        return await score_section(name, text, notes.get(name))

    results = await asyncio.gather(*(run(n, c) for n, c in active.items()))
    return build_rating(list(results), skipped)

    total_weight = sum(WEIGHTS[r.section] for r in results)
    overall = round(sum(r.score * WEIGHTS[r.section] for r in results) / total_weight * 10)
    weakest = sorted(
        results, key=lambda r: WEIGHTS[r.section]* (10 - r.score), reverse=True)[:2]

    return RatingResponse(
        overall_score=overall,
        sections=results,
        top_fixes=[f"{r.section}: {r.fix}" for r in weakest],
        notes=[f"{n}: not on CV, excluded from the score" for n in skipped],
    )