import asyncio
import app.graph as g
from app.schemas import CVData, RatingResponse, SectionScore, CriticVerdict, Problem

calls = {"score": 0, "critic": 0, "notes_seen": []}

async def fake_parse(text):
    return CVData(name="T")

async def fake_score(cv, previous=None, notes=None):
    calls["score"] += 1
    calls["notes_seen"].append(dict(notes or {}))
    return RatingResponse(
        overall_score=50,
        sections=[SectionScore(section="projects", score=5, fix="f")],
        top_fixes=[],
    )

def make_critic(flag_times):
    async def fake_critique(cv, rating):
        calls["critic"] += 1
        if calls["critic"] <= flag_times:
            return CriticVerdict(problems=[Problem(section="projects", reason="links exist")])
        return CriticVerdict(problems=[])
    return fake_critique

g.parse_cv, g.score_cv = fake_parse, fake_score

async def run(label, flag_times):
    calls.update(score=0, critic=0, notes_seen=[])
    g.critique = make_critic(flag_times)
    out = await g.graph.ainvoke({"raw_text": "x"})
    print(f"{label}: score calls={calls['score']}, critic passes={calls['critic']}, unresolved={out.get('critic_notes')}")
    print("   notes passed to scorer:", calls["notes_seen"])

async def main():
    await run("clean      ", 0)
    await run("fixed once ", 1)
    await run("never fixed", 99)

asyncio.run(main())