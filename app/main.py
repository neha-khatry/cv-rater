from fastapi import FastAPI, UploadFile, File, Form, HTTPException
from fastapi.responses import JSONResponse
from app.schemas import CVData, RatingResponse
from app.services.pdf_parser import extract_text
from app.services.cv_parser import parse_cv
from app.services.scorer import score_cv
from app.llm import LLMOutputError, DailyLimitError
from app.services.jd_matcher import parse_jd, match_jd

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
    rating = await score_cv(cv)

    if job_description and job_description.strip():
        jd = await parse_jd(job_description)
        rating.jd_match = match_jd(cv, jd)

    return rating
   

@app.post("/parse", response_model=CVData)
async def parse_only(file: UploadFile = File(...)):
    text = await read_pdf_text(file)
    return await parse_cv(text)

@app.exception_handler(LLMOutputError)
async def llm_output_error_handler(request, exc):
    return JSONResponse(status_code=502, content={"detail": str(exc)})

@app.exception_handler(DailyLimitError)
async def daily_limit_handler(request, exc):
    return JSONResponse(status_code=429, content={"detail": str(exc)})
