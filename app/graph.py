from typing import TypedDict
from langgraph.graph import StateGraph, START, END
from app.schemas import CVData, RatingResponse, JDMatch
from app.services.cv_parser import parse_cv
from app.services.scorer import score_cv
from app.services.jd_matcher import parse_jd, match_jd
from app.services.critic import critique

MAX_CRITIC_PASSES = 2


class CVState(TypedDict, total=False):
    raw_text: str
    job_description: str
    cv_data: CVData
    rating: RatingResponse
    jd_match: JDMatch
    critic_notes: dict[str, str]
    critic_passes: int


async def parse_node(state: CVState) -> dict:
    print("[graph] parse")   
    return {"cv_data": await parse_cv(state["raw_text"])}


async def score_node(state: CVState) -> dict:
    print("[graph] score")   
    rating = await score_cv(
        state["cv_data"],
        previous=state.get("rating"),
        notes=state.get("critic_notes") or {},
    )
    return {"rating": rating}


async def critic_node(state: CVState) -> dict:
    print("[graph] critic")   
    verdict = await critique(state["cv_data"], state["rating"])
    print("[critic] flagged:", [(x.section, x.reason) for x in verdict.problems])
    return {
        "critic_notes": {p.section: p.reason for p in verdict.problems},
        "critic_passes": state.get("critic_passes", 0) + 1,
    }


async def match_node(state: CVState) -> dict:
    print("[graph] match")   
    jd = await parse_jd(state["job_description"])
    return {"jd_match": match_jd(state["cv_data"], jd)}


def route_after_critic(state: CVState) -> str:
    if state.get("critic_notes") and state.get("critic_passes", 0) < MAX_CRITIC_PASSES:
        return "score"
    jd = state.get("job_description")
    return "match" if jd and jd.strip() else END


builder = StateGraph(CVState)
builder.add_node("parse", parse_node)
builder.add_node("score", score_node)
builder.add_node("critic", critic_node)
builder.add_node("match", match_node)

builder.add_edge(START, "parse")
builder.add_edge("parse", "score")
builder.add_edge("score", "critic")
builder.add_conditional_edges("critic", route_after_critic, ["score", "match", END])
builder.add_edge("match", END)

graph = builder.compile()
