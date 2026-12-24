import asyncio
import app.graph as g
from app.schemas import CVData, RatingResponse, JobDescription, CriticVerdict

async def fake_parse(text):
    return CVData(name="T", skills=["Python"])

async def fake_score(cv, previous=None, notes=None):
    return RatingResponse(overall_score=50, sections=[], top_fixes=[])

async def fake_jd(text):
    return JobDescription(title="Intern", required_skills=["Python"])

async def fake_critique(cv, rating):
    return CriticVerdict()

g.parse_cv, g.score_cv, g.parse_jd, g.critique = fake_parse, fake_score, fake_jd, fake_critique

async def main():
    a = await g.graph.ainvoke({"raw_text": "x"})
    print("no JD   -> match ran:", "jd_match" in a)
    b = await g.graph.ainvoke({"raw_text": "x", "job_description": "need Python"})
    print("with JD -> match score:", b["jd_match"].match_score)
    print(g.graph.get_graph().draw_mermaid())

asyncio.run(main())