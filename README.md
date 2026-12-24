# CV Rater

An AI-powered CV evaluation tool. Upload a PDF resume and get structured feedback: section-wise scores, actionable fixes, a fact-checking pass over its own feedback, optional job-description skill matching, and a chat to ask questions about your CV. FastAPI backend, LangGraph agent workflow, Streamlit frontend.

## Demo

Screenshots use a synthetic CV, not a real person.

![Live progress while the CV is analysed](docs/screenshots/1.png)
![Overall score and top recommended fixes](docs/screenshots/2.png)
![CV section-wise evaluation - Part 1](docs/screenshots/3.png)
![CV section-wise evaluation - Part 2](docs/screenshots/4.png)
![Job description skill matching - Part 1](docs/screenshots/5.png)
![Job description skill matching - Part 2](docs/screenshots/6.png)
![CV question answering - Part 1](docs/screenshots/7.png)
![CV question answering - Part 2](docs/screenshots/8.png)

## Tech Stack

- **Backend:** FastAPI
- **Agent workflow:** LangGraph
- **LLM framework / provider:** LangChain, OpenRouter
- **Data validation:** Pydantic
- **PDF extraction:** pdfplumber
- **Frontend:** Streamlit
- **Dependency management:** uv

## How It Works

```mermaid
graph TD
    S([start]) --> P[parse]
    P --> SC[score]
    SC --> C[critic]
    C -->|problems found, under pass cap| SC
    C -->|job description given| M[match]
    C -->|no job description| E([end])
    M --> E
```

### 1. Parse
- Extracts PDF text and keeps hyperlinks inline, so project links are not lost.
- An LLM extracts structured data: skills (with their groups), education, experience, projects, certifications.
- Output is grounded in the source text: employers and project links must literally appear in the CV, and incomplete parses are retried.

### 2. Score
- One focused LLM call per section, each with its own rubric.
- Returns strengths, issues and one concrete fix per section.
- The overall score is computed in Python with section weights. Optional sections that are absent (such as experience) are excluded and the weights are renormalized.

### 3. Critic loop
- Code computes a fact sheet from the parsed CV (for example, which projects have links).
- A critic node checks the feedback against those facts and flags contradictions.
- Flagged sections are re-scored once with the correction, then checked again. Anything still flagged is shown to the user as unverified.

### 4. Job description match (optional)
- The JD is parsed into required and preferred skills.
- Matching runs in plain Python with synonym handling (DRF and Django REST Framework).
- Each skill is classified as **evidenced** (used in a project or experience), **listed only**, or **missing**.

### 5. Ask about your CV
- After rating, ask follow-up questions in a chat.
- Answers use only the parsed CV, the rating and the last few messages.
- The model is told not to invent facts and to say when the CV does not cover a question.

## Design Decisions

- **The LLM extracts, code decides.** Scoring math, skill matching and validation are deterministic and testable.
- **Every LLM call is guarded.** Outputs are schema-validated, retried on failure, and cached only after validation.
- **Narrow prompts beat broad ones.** One call per section gives more specific feedback than one "rate this CV" call.
- **Unverified output is labeled, not hidden.** If the critic cap is reached with a problem still open, the UI says so.

## Evaluation

Four synthetic CVs (strong, average, weak, missing projects) check scoring behavior. The cases never use real people's data.

```bash
uv run python -m eval.run_eval
CACHE_DISABLED=1 uv run python -m eval.consistency average 3
```

| Check | Result |
|---|---|
| Ordering and separation checks (strong > average > weak, 15+ point gap, missing section scores 0) | 9/9 pass |
| Run-to-run spread on the average case, 3 runs | 3 points (64, 64, 61) |

The cases mirror production input (grouped skills), because an eval on unrealistic input measures nothing.

Graph routing tests use fake LLM functions, so they need no real API calls:

```bash
uv run python test_graph.py
uv run python test_critic_loop.py
```

## Getting Started

### Prerequisites
- [uv](https://docs.astral.sh/uv/) (installs the right Python automatically)
- An [OpenRouter API key](https://openrouter.ai/)

### Setup

1. Clone and install:

   ```bash
   git clone https://github.com/neha-khatry/cv-rater.git
   cd cv-rater
   uv sync
   ```

2. Configure environment variables:

   ```bash
   cp .env.example .env
   ```

   Add your OpenRouter key to `.env`. `OPENROUTER_MODEL` can be any tool-calling model.

3. Start the API:

   ```bash
   uv run uvicorn app.main:app --reload
   ```

4. In a second terminal, start the UI:

   ```bash
   uv run streamlit run frontend/app.py
   ```

   The UI opens at http://localhost:8501. API docs are at http://127.0.0.1:8000/docs.

## API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| POST | `/parse` | Upload a PDF CV and get the extracted structured data. |
| POST | `/rate` | Upload a PDF CV (and an optional `job_description` field) and get scores, fixes and a skill match. |
| POST | `/rate/stream` | Same as `/rate`, streamed as NDJSON events so a UI can show live progress. |
| POST | `/ask` | Upload a PDF CV with a `question` (and optional `rating` and `history`) and get an answer. |

## Limitations

- Text-based PDFs only. Scanned CVs need OCR, which is not implemented.
- Free OpenRouter models are rate-limited and slow: individual calls ranged from a few seconds to several minutes in testing. Results are cached locally in `.cache/` (git-ignored), so repeat runs are instant.
- Skills scoring has low resolution. It separates strong from weak lists but cannot rank two adequate lists against each other.
- Certifications are parsed but not scored.
- Section scores can vary by 1 to 2 points between runs of the same CV, because the model's output varies. Overall scores stayed within 3 points in a 3-run check.

## Roadmap

- Deployment
- Score certifications
- OCR fallback for scanned PDFs
