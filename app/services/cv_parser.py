from app.llm import get_llm, invoke_structured
from app.schemas import CVData
import os
from app.cache import cache_get, cache_set

PARSE_PROMPT = """You extract structured data from CV text.
Rules:
- Use only what is written in the CV. Never invent or infer.
- If a field is missing, leave it empty.
- A profile, summary or objective paragraph is NOT experience. Put it in `summary`.
- Only create an experience entry if an employer or organization is explicitly named. Otherwise leave experience empty.
- Never copy dates from one section into another.
- For projects: `project_type` is a label like "Major Project" or "Personal Project". `description` is only real descriptive sentences.
- Capture project names, bullets, tech stack and links exactly as written.
- Only fill a project's `link` if a URL is written next to that specific project. Never reuse the header or profile link.
- For skills: if the CV groups skills under headings (for example "Backend:" or "Databases:"), put each heading in `skill_groups` as a category with its items, exactly as written. If there are no headings, use one group named "Skills".
- List certifications in `certifications`, one entry per certification, exactly as written."""

def validate_cv(cv: CVData, raw_text: str) -> tuple[CVData, list[str]]:
    if cv.skill_groups:
        cv.skills = list(dict.fromkeys(i for g in cv.skill_groups for i in g.items))
    haystack = " ".join(raw_text.lower().split())
    warnings = []

    kept = []
    for exp in cv.experience:
        company = " ".join(exp.company.lower().split())
        if company and company in haystack:
            kept.append(exp)
        else:
            warnings.append(f"Dropped experience '{exp.role}': employer '{exp.company}' not found in CV text")
    cv.experience = kept

    for p in cv.projects:
        if not (p.link and p.link.lower() in haystack):
            p.link = None
        if p.description:
            desc = " ".join(p.description.lower().split())
            if desc not in haystack:
                p.description = None

    return cv, warnings

async def parse_cv(raw_text: str, max_tries: int = 3) -> CVData:
    key = f"{os.getenv('OPENROUTER_MODEL')}|{PARSE_PROMPT}|{raw_text}"
    cached = cache_get("parse", key, CVData)
    if cached:
        print("[cache] parse hit")
        return cached

    llm = get_llm().with_structured_output(CVData, method="function_calling")
    best, best_missing = None, None

    for attempt in range(1, max_tries + 1):
        cv = await invoke_structured(llm, [
            ("system", PARSE_PROMPT),
            ("user", raw_text),
        ])
        cv, warnings = validate_cv(cv, raw_text)
        for w in warnings:
            print(f"[parse] {w}")

        missing = missing_sections(cv, raw_text)
        if best is None or len(missing) < len(best_missing):
            best, best_missing = cv, missing
        if not missing:
            cache_set("parse", key, cv)
            return cv
        print(f"[parse] attempt {attempt}: model missed {missing}, retrying")

    return best


def missing_sections(cv:CVData, raw_text:str) -> list[str]:
    lines = [l.strip().lower() for l in raw_text.splitlines()]
    missing = []
    for name in ("education", "skills", "projects"):
        has_heading = any(name in l and len(l) <=30 for l in lines)
        if has_heading and not getattr(cv, name):
            missing.append(name)
        return missing