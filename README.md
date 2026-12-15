# CV Rater

An AI-powered CV evaluation tool built with FastAPI. Upload a PDF resume to receive structured feedback: section-wise scores, actionable fixes, and optional job-description skill matching.

## Tech Stack

- **Backend:** FastAPI
- **LLM Framework:** LangChain
- **LLM Provider:** OpenRouter
- **Data Validation:** Pydantic
- **PDF Extraction:** pdfplumber
- **Dependency Management:** uv

## How It Works

### 1. CV Parsing
- Extracts text from the PDF and preserves hyperlinks inline, so project links are not lost.
- Uses an LLM to extract structured CV data (skills, education, experience, projects).
- Grounds the output in the source text: employers and project links must literally appear in the CV, and incomplete parses are retried.

### 2. CV Scoring
- Scores each section with a focused LLM call and a section-specific rubric.
- Returns strengths, issues, and one concrete fix per section.
- Combines section scores into an overall score in Python using weights. Optional sections that are absent (such as experience) are excluded and the weights are renormalized.

### 3. Job Description Matching (Optional)
- Parses the job description into required and preferred skills.
- Matches them against the CV in plain Python, with synonym handling (for example DRF and Django REST Framework).
- Classifies each skill as:
  - **Evidenced:** used in a project or experience entry.
  - **Listed only:** appears in the skills list but is not backed by a project.
  - **Missing:** not found in the CV.

## Workflow Architecture

The CV evaluation pipeline uses LangGraph to organize CV parsing, scoring, and optional job-description matching.

```mermaid
---
config:
  flowchart:
    curve: linear
---
graph TD;
    __start__([<p>__start__</p>]):::first
    parse(parse)
    score(score)
    match(match)
    __end__([<p>__end__</p>]):::last
    __start__ --> parse;
    parse --> score;
    score -.-> __end__;
    score -.-> match;
    match --> __end__;
    classDef default fill:#f2f0ff,line-height:1.2
    classDef first fill-opacity:0
    classDef last fill:#bfb6fc
```


## Design Decisions

- **The LLM extracts, code decides.** Scoring math, skill matching and validation run in deterministic Python, which keeps results consistent and testable.
- **Every LLM call is guarded.** Outputs are schema-validated, retried on failure, and cached after validation, so reruns cost nothing.
- **Narrow prompts beat broad ones.** One focused call per section gives more specific feedback than one "rate this CV" call.

## Getting Started

### Prerequisites
- [uv](https://docs.astral.sh/uv/) (installs the correct Python version automatically)
- An [OpenRouter API key](https://openrouter.ai/)

### Setup

1. Clone the repository:

   ```bash
   git clone https://github.com/neha-khatry/cv-rater.git
   cd cv-rater
   ```

2. Install dependencies:

   ```bash
   uv sync
   ```

3. Configure environment variables:

   ```bash
   cp .env.example .env
   ```

   Add your OpenRouter API key to `.env`.

4. Start the server:

   ```bash
   uv run uvicorn app.main:app --reload
   ```

5. Open the interactive API docs at http://127.0.0.1:8000/docs

## API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| POST | `/parse` | Upload a PDF CV and get the extracted structured data. |
| POST | `/rate` | Upload a PDF CV (and optionally a `job_description` text field) and get scores, fixes, and a skill match. |

## Limitations

- Text-based PDFs only. Scanned CVs need OCR, which is not implemented yet.
- Output quality depends on the chosen model. Free OpenRouter models are rate-limited and less consistent.
- Parsed and scored results are cached locally in `.cache/` (git-ignored). Delete the folder to clear them.

## Roadmap

- Critic loop that checks feedback against the source CV
- Small evaluation set to measure scoring consistency
- Streamlit frontend and deployment