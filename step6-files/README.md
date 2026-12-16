# 🧭 CareerPilot AI

An AI career assistant for students and job seekers. Upload a resume and CareerPilot shows where you stand, which jobs fit, which skills you are missing, a 30-day learning plan, and interview questions tailored to you.

Built as an end-to-end application (API, vector database, LLM, multi-agent pipeline, UI, Docker), not just a notebook.

## Features

| Feature | How it works |
|---|---|
| **Resume intelligence** | Reads a PDF, extracts skills, education, projects and experience |
| **Smart job matching** | Score = 70% skill overlap + 30% semantic similarity (Sentence Transformers) |
| **Vector search** | Job descriptions stored in ChromaDB, searched with the resume embedding |
| **Skill gap detection** | Ranks missing skills across the best-matching jobs |
| **30-day roadmap** | Gemini-generated plan, with a template fallback when no API key is set |
| **Interview prep** | Technical and HR questions based on your resume and the target job |
| **Multi-agent pipeline** | Resume, Job, Search, Skill and Interview agents coordinated by an orchestrator, with a visible trace |

## Architecture

```mermaid
flowchart LR
    UI[Streamlit UI] -->|PDF| API[FastAPI /analyze]
    API --> ORC{Orchestrator}
    ORC --> RA[Resume Agent<br/>parse PDF, extract skills]
    RA --> JA[Job Agent<br/>skill + semantic score]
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

### API example
```bash
curl -F "resume=@demo/sample_resume.pdf" -F "target_family=Data Science" http://localhost:8000/analyze
```
Returns `profile`, `top_match_percent`, `matching_jobs`, `skills_to_improve`, `roadmap`, `interview` and `agent_trace`.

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

## Limitations and next steps
- Jobs come from a small sample file; live job APIs are not connected yet.
- Skill extraction uses a fixed taxonomy; scanned (image) PDFs need OCR.
- Ideas: live job feeds, OCR, user accounts and saved history, resume rewrite suggestions.
