from typing import TypedDict
from langgraph.graph import StateGraph, START, END
from app.schemas import CVData, RatingResponse, JDMatch
from app.services.cv_parser import parse_cv
from app.services.scorer import score_cv
from app.services.jd_matcher import parse_jd, match_jd

class CVState(TypedDict, total=False):
    raw_text: str
    job_description: str
    cv_data: CVData
    rating: RatingResponse
    jd_match: JDMatch

async def parse_node(state: CVState) -> dict:
    return {"cv_data": await parse_cv(state["raw_text"])}

async def score_node(state: CVState) -> dict:
    return {"rating": await score_cv(state["cv_data"])}

async def match_node(state: CVState) -> dict:
    jd = await parse_jd(state["job_description"])
    return {"jd_match": match_jd(state["cv_data"], jd)}

def route_after_score(state: CVState) -> str:
    jd = state.get("job_description")
    return "match" if jd and jd.strip() else END

builder = StateGraph(CVState)
builder.add_node("parse", parse_node)
builder.add_node("score", score_node)
builder.add_node("match", match_node)

builder.add_edge(START, "parse")
builder.add_edge("parse", "score")
builder.add_conditional_edges("score", route_after_score, ["match", END])
builder.add_edge("match", END)

graph = builder.compile()