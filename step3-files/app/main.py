"""FastAPI backend. Run: uvicorn app.main:app --reload"""
from fastapi import FastAPI, File, Form, HTTPException, UploadFile

from .coach import build_interview, build_roadmap
from .matcher import match_jobs, skill_gap
from .resume_parser import parse_resume, pdf_to_text
from .vectorstore import search_jobs

app = FastAPI(title="CareerPilot AI", version="0.1.0")


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/analyze")
async def analyze(resume: UploadFile = File(...), target_family: str | None = Form(None)):
    if not (resume.filename or "").lower().endswith(".pdf"):
        raise HTTPException(400, "Please upload a PDF resume.")
    try:
        text = pdf_to_text(await resume.read())
    except Exception:
        raise HTTPException(400, "Could not read this PDF.")
    if len(text.strip()) < 50:
        raise HTTPException(422, "No readable text found (scanned PDF?). OCR is planned for a later phase.")

    profile = parse_resume(text)
    matches = match_jobs(profile["skills"], target_family or None, resume_text=text)
    gaps = skill_gap(matches)
    top = matches[0] if matches else None
    to_learn = (top["missing_required"] + top["missing_nice_to_have"]) if top else []
    return {
        "profile": profile,
        "roadmap": build_roadmap(top, to_learn) if top else None,
        "interview": build_interview(profile, top) if top else None,
        "top_match_percent": matches[0]["match_percent"] if matches else 0,
        "matching_jobs": [m for m in matches if m["match_percent"] >= 50],
        "all_matches": matches,
        "semantic_search": search_jobs(text, k=5, family=target_family or None),
        "skills_to_improve": gaps,
    }
