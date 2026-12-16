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
