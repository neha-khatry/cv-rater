import asyncio
import os
from langchain_core.prompts import ChatPromptTemplate
from app.cache import cache_get, cache_set
from app.llm import get_llm, invoke_structured
from app.schemas import CVData, SectionScore, RatingResponse

RUBRICS = {
    "skills": "If skills sit under clear category headings and are specific named tools, libraries or techniques, score 7. Add 1 to 2 points for breadth across areas such as backend, data/ML, databases and deployment tools. Basic or generic entries (MS Office, HTML, CSS, Internet) count for little. Score below 6 only if the list is vague, unorganized or padded with filler. A skills section is a list by design: never ask for sentences, explanations, project descriptions or proficiency levels. If it is already well organized, return an empty fix.",
    "experience": "Action-led bullets, quantified impact, clear scope and role, concise. Fixes must target a missing result or unclear scope in a specific bullet. Never suggest removing details about how something was done, and never comment on word order within a bullet.",
    "projects": "Each project shows what it does, the tech stack, the candidate's own contribution, and measurable results where possible. Links are a bonus. Fixes must target a missing result, an unclear personal contribution or a missing link in a specific project. Never ask for overview sentences, section summaries or heading changes.",
    "education": "If degree, institution and dates are all clear, score 7. Add 1 to 2 points for relevant coursework, honors or a thesis. Score below 6 only if key details are missing.",
}

WEIGHTS = {"experience": 0.35, "projects": 0.30, "skills": 0.20, "education": 0.15}
OPTIONAL = {"experience"}

prompt = ChatPromptTemplate.from_messages([
    ("system",
     "You are a strict but fair reviewer scoring ONE section of a student or early-career CV.\n"
     "Rubric: {rubric}\n"
     "Scale: 5 = typical student CV, 7 = strong, 9+ = exceptional. Use 0-2 only if the section is nearly empty.\n"
     "Rules:\n"
     "- Judge ONLY the content provided. Never assume anything about other sections.\n"
     "- `strengths` and `issues`: at most 3 each, one short full sentence each. Quote only short phrases from the CV.\n"
     "- `fix`: ONE concrete action, max 2 sentences. If there is nothing worth fixing, return an empty string.\n"
     "- A score below 7 must come with at least one issue.\n"
     "- Never invent facts, metrics or context. In examples use placeholders like [X%] or [problem].\n"
     "- Never suggest adding tools or skills the candidate has not listed.\n"
     "- Never suggest proficiency labels, ratings or skill bars.\n"
     "- Write in plain language. Never mention field names, JSON, or URLs.\n"
     "- Do not comment on date formats, abbreviations, or project labels. Never suggest changing dates.\n"
     "- Action verbs such as Built, Developed or Implemented count as the candidate's own contribution.\n"
     "- Ignore trivia a recruiter would not care about."),
    ("user",
     "Section: {section}\n\nContent:\n{content}\n\n"
     "Reviewer correction (adjust your feedback accordingly, or 'none'): {note}"),
])


def fmt_project(p) -> str:
    lines = [f"Project: {p.name}"]
    if p.project_type:
        lines.append(f"Type: {p.project_type}")
    if p.description:
        lines.append(f"Description: {p.description}")
    if p.tech_stack:
        lines.append("Tech stack: " + ", ".join(p.tech_stack))
    lines += [f"- {b}" for b in p.bullets]
    lines.append("The project has a public link." if p.link else "No public link is given for this project.")
    return "\n".join(lines)


def fmt_experience(e) -> str:
    head = f"{e.role} at {e.company}" + (f" ({e.duration})" if e.duration else "")
    return "\n".join([head, *[f"- {b}" for b in e.bullets]])


def fmt_education(e) -> str:
    return f"{e.degree}, {e.institution}" + (f" ({e.year})" if e.year else "")


async def score_section(section: str, content: str, note: str | None = None) -> SectionScore:
    if not content:
        return SectionScore(section=section, score=0, fix="Add this section to your CV.")

    key = f"{os.getenv('OPENROUTER_MODEL')}|{prompt!r}|{RUBRICS[section]}|{section}|{content}|{note}"
    cached = cache_get("score", key, SectionScore)
    if cached and cached.section == section:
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
    candidates = [r for r in results if r.fix and r.score < 9]
    weakest = sorted(
        candidates, key=lambda r: WEIGHTS[r.section] * (10 - r.score), reverse=True
    )[:2]
    return RatingResponse(
        overall_score=overall,
        sections=results,
        top_fixes=[f"{r.section}: {r.fix}" for r in weakest],
        notes=[f"{n}: not on CV, excluded from the score" for n in skipped],
    )

def fmt_skills(cv: CVData) -> str:
    if cv.skill_groups:
        return "\n".join(f"{g.category}: {', '.join(g.items)}" for g in cv.skill_groups)
    return ", ".join(cv.skills)

async def score_cv(
    cv: CVData,
    previous: RatingResponse | None = None,
    notes: dict[str, str] | None = None,
) -> RatingResponse:
    content = {
        "skills": fmt_skills(cv),
        "experience": "\n\n".join(fmt_experience(e) for e in cv.experience),
        "projects": "\n\n".join(fmt_project(p) for p in cv.projects),
        "education": "\n".join(fmt_education(e) for e in cv.education),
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
