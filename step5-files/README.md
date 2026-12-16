# CareerPilot AI

AI career assistant: resume analysis, job matching, skill gaps, roadmap, interview prep.

## Run (Phase 1)
```
pip install -r requirements.txt
uvicorn app.main:app --reload          # backend  -> http://localhost:8000/docs
streamlit run frontend/streamlit_app.py # frontend -> http://localhost:8501
pytest                                  # tests
```

## Roadmap
- [x] Phase 1: PDF parsing, skill extraction, job matching, skill gaps, FastAPI + Streamlit
- [x] Phase 2: Sentence Transformers + ChromaDB semantic matching over real job descriptions
- [x] Phase 3: LLM (LangChain) 30-day roadmap + interview questions, RAG over job descriptions
- [x] Phase 4: Resume / Job / Skill / Interview agents + orchestrator
- [ ] Phase 5: Deployment (Docker, Streamlit Cloud / Render)

## Deployment

### Docker (recommended)
```
cp .env.example .env      # add GEMINI_API_KEY (optional)
docker compose up --build
```
API docs: http://localhost:8000/docs · App: http://localhost:8501

### Free hosting
- **API:** Render / Railway web service. Start command: `uvicorn app.main:app --host 0.0.0.0 --port $PORT`.
  Free tiers have ~512 MB RAM, so set `EMBEDDING_BACKEND=hash` (skips the neural model) and add `GEMINI_API_KEY`.
- **UI:** Streamlit Community Cloud, main file `frontend/streamlit_app.py`, secret/env `API_URL=https://<your-api-url>`.
- Free APIs sleep when idle; the first request can take ~30 s.
