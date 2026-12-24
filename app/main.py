import json
from fastapi.responses import StreamingResponse 
from fastapi import FastAPI, UploadFile, File, Form, HTTPException
from fastapi.responses import JSONResponse
from app.schemas import CVData, RatingResponse, QAAnswer
from app.services.pdf_parser import extract_text
from app.services.cv_parser import parse_cv
from app.services.qa import answer_question
from app.llm import LLMOutputError, DailyLimitError
from app.graph import graph


app = FastAPI(title="CV Rater")


async def read_pdf_text(file: UploadFile) -> str:
    data = await file.read()

    if not data.startswith(b"%PDF"):
        raise HTTPException(
            status_code=400,
            detail=f"Not a PDF (filename={file.filename}, content_type={file.content_type})",
        )

    text = extract_text(data)
    if not text:
        raise HTTPException(status_code=422, detail="No text found. Is this a scanned PDF?")

    return text


@app.post("/rate", response_model=RatingResponse)
async def rate_cv(
    file: UploadFile = File(...),
    job_description: str | None = Form(None),
    ):
    text = await read_pdf_text(file)
    cv = await parse_cv(text)
    result = await graph.ainvoke({
        "raw_text": text,
        "job_description": job_description or "",
    })
    rating = result["rating"]
    for section, reason in (result.get("critic_notes") or {}).items():
        rating.notes.append(f"unverified feedback ({section}): {reason}")
    rating.jd_match = result.get("jd_match")
    return rating
   

@app.post("/parse", response_model=CVData)
async def parse_only(file: UploadFile = File(...)):
    text = await read_pdf_text(file)
    return await parse_cv(text)

@app.post("/ask", response_model=QAAnswer)
async def ask(
    file: UploadFile = File(...),
    question: str = Form(..., min_length=3, max_length=500),
    rating: str = Form("", max_length=8000),
    history: str = Form("", max_length=4000),
):
    text = await read_pdf_text(file)
    cv = await parse_cv(text)
    return await answer_question(cv, question, rating, history)

@app.exception_handler(LLMOutputError)
async def llm_output_error_handler(request, exc):
    return JSONResponse(status_code=502, content={"detail": str(exc)})

@app.exception_handler(DailyLimitError)
async def daily_limit_handler(request, exc):
    return JSONResponse(status_code=429, content={"detail": str(exc)})


def describe(node: str, payload: dict) -> str:
    if node == "parse":
        cv = payload["cv_data"]
        return f"found {len(cv.skills)} skills, {len(cv.projects)} projects, {len(cv.education)} education entries"
    if node == "score":
        return f"overall score so far: {payload['rating'].overall_score}"
    if node == "critic":
        n = len(payload.get("critic_notes") or {})
        return "no factual problems found" if n == 0 else f"{n} section(s) flagged, re-scoring them"
    if node == "match":
        return f"job match: {payload['jd_match'].match_score}%"
    return ""

@app.post("/rate/stream")
async def rate_stream(
    file: UploadFile = File(...),
    job_description: str | None = Form(None),
):
    data = await file.read()
    if not data.startswith(b"%PDF"):
        raise HTTPException(status_code=400, detail="Not a PDF")
    text = extract_text(data)
    if not text:
        raise HTTPException(status_code=422, detail="No text found. Is this a scanned PDF?")

    async def events():
        final: dict = {}
        try:
            async for update in graph.astream(
                {"raw_text": text, "job_description": job_description or ""},
                stream_mode="updates",
            ):
                for node, payload in update.items():
                    payload = payload or {}
                    final.update(payload)
                    yield json.dumps({"event": "step", "node": node, "detail": describe(node, payload)}) + "\n"

            rating = final["rating"]
            rating.jd_match = final.get("jd_match")
            for section, reason in (final.get("critic_notes") or {}).items():
                rating.notes.append(f"unverified feedback ({section}): {reason}")
            yield json.dumps({"event": "result", "data": rating.model_dump()}) + "\n"
        except LLMOutputError as e:
            yield json.dumps({"event": "error", "detail": str(e)}) + "\n"
        except Exception as e:
            yield json.dumps({"event": "error", "detail": f"Unexpected error: {e!r}"}) + "\n"

    return StreamingResponse(events(), media_type="application/x-ndjson")