# 🧭 CareerPilot AI

An AI career assistant for students and job seekers. Upload a resume and CareerPilot shows where you stand, which jobs fit, which skills you are missing, a 30-day learning plan, and interview questions tailored to you.

Built as an end-to-end application (API, vector database, LLM, multi-agent pipeline, UI, Docker), not just a notebook.

![Python](https://img.shields.io/badge/python-3.11+-blue) ![FastAPI](https://img.shields.io/badge/FastAPI-backend-009688) ![Streamlit](https://img.shields.io/badge/Streamlit-UI-ff4b4b) ![ChromaDB](https://img.shields.io/badge/ChromaDB-vector%20store-orange) ![Docker](https://img.shields.io/badge/Docker-ready-2496ed) ![Tests](https://img.shields.io/badge/tests-pytest-green)

<!-- Add a screenshot: save it as demo/screenshot.png, then uncomment the next line -->
<!-- ![Dashboard](demo/screenshot.png) -->

## Table of contents
[Problem](#the-problem) · [Features](#features) · [How it works](#how-it-works) · [Architecture](#architecture) · [Example output](#example-output) · [Tech stack](#tech-stack) · [Quick start](#quick-start) · [API](#api-reference) · [Configuration](#configuration) · [Deployment](#deployment) · [Troubleshooting](#troubleshooting) · [Roadmap](#limitations-and-roadmap)

## The problem
Students apply to jobs without knowing how well their resume fits, what is missing, or what to study next. CareerPilot answers three questions from one resume upload:
1. **Where do I stand?** A compatibility score against real role requirements.
2. **What am I missing?** A ranked list of skill gaps.
3. **What should I do next?** A 30-day plan and practice interview questions.

## Features

| Feature | How it works |
|---|---|
| **Resume intelligence** | Reads a PDF, extracts skills, education, projects and experience |
| **Smart job matching** | Score = 70% skill overlap + 30% semantic similarity (Sentence Transformers) |
| **Vector search** | Job descriptions stored in ChromaDB, searched with the resume embedding |
| **Skill gap detection** | Ranks missing skills across the best-matching jobs |
| **30-day roadmap** | Gemini-generated plan, with a template fallback when no API key is set |
| **Interview prep** | Technical and HR questions based on your resume and the target job |
| **Match any job** | Paste a real job description to get a match, gaps, roadmap and questions for that exact job |
| **Resume feedback** | Rule-based checks (missing sections or links, no measurable results, length) give a quality score with specific tips |
| **Multi-agent pipeline** | Resume, Feedback, Job, Search, Skill and Interview agents coordinated by an orchestrator, with a visible trace |

## How it works

1. **Parse.** The PDF is converted to text. Skills are found with a word-boundary taxonomy match (so "Java" does not match "JavaScript"). Education, experience, projects and certifications are split by section headings.
2. **Score.** For each job: `required_hit = matched required / total required`, `nice_hit` likewise for nice-to-have skills. `skill_score = 75% required + 25% nice-to-have`. A semantic score is the cosine similarity between the resume embedding and the job description embedding. The final match is `70% skill_score + 30% semantic_score`.
3. **Search.** Job embeddings are stored in ChromaDB (cosine space). The resume embedding retrieves the nearest jobs, optionally filtered by field.
4. **Find gaps.** Missing skills from the top matches are counted, with required skills weighted double, and ranked by demand.
5. **Coach.** The roadmap and interview questions are written by Gemini when a key is set. The output is validated, and any bad or failed response falls back to a template, so the app always returns something useful.
6. **Orchestrate.** Five agents run in order over a shared state. Each step is timed and logged in `agent_trace`. Optional agents can fail without stopping the run.

## Architecture

```mermaid
flowchart LR
    UI[Streamlit UI] -->|PDF| API[FastAPI /analyze]
    API --> ORC{Orchestrator}
    ORC --> RA[Resume Agent<br/>parse PDF, extract skills]
    RA --> FA[Feedback Agent<br/>quality score + tips]
    FA --> JA[Job Agent<br/>skill + semantic score]
    JA --> SA[Search Agent<br/>ChromaDB nearest jobs]
    SA --> SK[Skill Agent<br/>gaps + 30-day roadmap]
    SK --> IA[Interview Agent<br/>technical + HR questions]
    JA -.embeddings.-> ST[(Sentence Transformers)]
    SA -.vectors.-> DB[(ChromaDB)]
    SK -.optional.-> LLM[Gemini API]
    IA -.optional.-> LLM
    IA --> ORC
    ORC -->|JSON + agent trace| UI
```

Design choices:
- Each agent reads and writes a shared state; the orchestrator runs them in order and records a trace.
- Optional agents (Search, Interview) can fail without breaking the run.
- Everything degrades gracefully: no API key gives template output; no embedding model gives a hashed n-gram fallback.

## Example output

Running `demo/sample_resume.pdf` (a fictional data-analytics student) with target field *Data Science*, in offline fallback mode (no neural model, no Gemini key):

| Job | Final match | Skill score | Missing required skills |
|---|---|---|---|
| Junior Data Analyst | 59% | 75% | none |
| Machine Learning Intern | 54% | 73% | Statistics |
| Business Intelligence Analyst | 52% | 69% | Power BI |
| Data Analyst | 26% | 31% | Advanced SQL, Power BI, Tableau |

**Top skill gaps:** Power BI, Statistics, Tableau, Advanced SQL, Deep Learning

**Roadmap (week 1):** Power BI: follow one beginner course, finish 5 practice exercises, build a small mini-project.

**Agent trace:**
```
Resume Agent    Found 8 skills
Job Agent       4 jobs scored, best: Junior Data Analyst (59%)
Search Agent    4 nearest jobs from vector store
Skill Agent     5 skills to improve
Interview Agent 5 technical + 5 HR questions (template)
```
With the real embedding model the semantic part of the score is typically higher than in fallback mode, so your numbers will differ.

## Tech stack

Python · FastAPI · Streamlit · Sentence Transformers · ChromaDB · Gemini API · pypdf · scikit-learn · Docker · pytest

## Quick start

```bash
git clone https://github.com/kanishkagupta7890-stack/careerpilot-ai.git
cd careerpilot-ai
pip install -r requirements.txt
uvicorn app.main:app --reload              # API  -> http://localhost:8000/docs
streamlit run frontend/streamlit_app.py    # UI   -> http://localhost:8501
```

Upload `demo/sample_resume.pdf` to try it. Optional: `export GEMINI_API_KEY=...` for LLM-written roadmaps and questions.

## API reference

### `GET /health`
Returns `{"status": "ok"}`.

### `POST /analyze`
Multipart form: `resume` (PDF, required), `target_family` (optional: `Data Science`, `AI`, `Software`, `Web Development`, `Cloud & DevOps`).

Optional field `job_description`: pasted job text. The match, gaps, roadmap and questions then target that job. Skills listed after a heading like "Preferred" or "Nice to have" count as nice-to-have.

Errors: `400` not a PDF or unreadable, `422` no readable text (scanned PDF).

```bash
curl -F "resume=@demo/sample_resume.pdf" -F "target_family=Data Science" http://localhost:8000/analyze
```
Returns `profile`, `top_match_percent`, `matching_jobs`, `skills_to_improve`, `roadmap`, `interview`, `feedback` and `agent_trace`.

## Project structure
```
app/
  resume_parser.py   PDF -> text -> profile
  skills.py          skill taxonomy
  matcher.py         scoring and skill gaps
  semantic.py        embeddings (with offline fallback)
  vectorstore.py     ChromaDB index and search
  llm.py             Gemini client
  coach.py           roadmap and interview generation
  feedback.py        resume quality checks
  jd.py              pasted job description -> skills
  agents.py          agents and orchestrator
  main.py            FastAPI app
frontend/streamlit_app.py
data/jobs.json       sample job listings
tests/               pytest suite
```

## Testing
```bash
pytest
```

## Configuration

| Variable | Purpose | Default |
|---|---|---|
| `GEMINI_API_KEY` | Enables LLM-written roadmap and questions | unset (template output) |
| `GEMINI_MODEL` | Gemini model name | `gemini-2.5-flash` |
| `EMBEDDING_BACKEND` | Set to `hash` to skip the neural model on low-memory hosts | neural model |
| `API_URL` | Backend URL used by the Streamlit app | `http://localhost:8000` |

Never commit your `.env` file or API key.

## Customising
- **Add skills:** edit `app/skills.py` (canonical name plus aliases).
- **Add jobs:** edit `data/jobs.json` (title, company, role_family, required, nice_to_have). The vector index rebuilds automatically when the number of jobs changes (delete `chroma_db/` if you only edit an existing job).
- **Change scoring weights:** `REQUIRED_WEIGHT` and `SEMANTIC_WEIGHT` in `app/matcher.py`.
- **Add an agent:** subclass `Agent` in `app/agents.py`, implement `run(state)`, add it to the Orchestrator list.

## Deployment

### Docker
```bash
cp .env.example .env      # add GEMINI_API_KEY (optional)
docker compose up --build
```
API docs: http://localhost:8000/docs · App: http://localhost:8501

### Free hosting
- **API:** Render or Railway. Start command: `uvicorn app.main:app --host 0.0.0.0 --port $PORT`. Free tiers have about 512 MB RAM, so set `EMBEDDING_BACKEND=hash` and add `GEMINI_API_KEY`.
- **UI:** Streamlit Community Cloud, main file `frontend/streamlit_app.py`, env `API_URL=https://<your-api-url>`.

## Troubleshooting

| Problem | Fix |
|---|---|
| Terminal "freezes" after `Application startup complete` | That is the running server. Open a second terminal for Streamlit. |
| "Backend not reachable" in the UI | Start the API first, and check `API_URL`. |
| "No readable text found" | The PDF is a scan or image. OCR is not built yet; export a text-based PDF. |
| First start is slow | The embedding model (about 90 MB) downloads once. |
| Roadmap says "generated by template" | No `GEMINI_API_KEY`, or the Gemini call failed. Check the key and `GEMINI_MODEL`. |
| Out of memory on a free host | Set `EMBEDDING_BACKEND=hash`. |

## Limitations and roadmap
- Jobs come from a sample file of 32 roles across 5 fields (Data Science, AI, Software, Web Development, Cloud & DevOps); live job APIs are not connected yet.
- Skill extraction uses a fixed taxonomy; scanned (image) PDFs need OCR.
- Skill matching is keyword-based; the taxonomy covers 52 skills.
- Ideas: live job feeds, OCR, user accounts and saved history, resume rewrite suggestions.
