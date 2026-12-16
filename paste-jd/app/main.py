"""FastAPI backend. Run: uvicorn app.main:app --reload"""
from fastapi import FastAPI, File, Form, HTTPException, UploadFile

from .agents import Orchestrator
from .resume_parser import pdf_to_text

app = FastAPI(title="CareerPilot AI", version="0.4.0")


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/analyze")
async def analyze(resume: UploadFile = File(...), target_family: str | None = Form(None),
                  job_description: str | None = Form(None)):
    if not (resume.filename or "").lower().endswith(".pdf"):
        raise HTTPException(400, "Please upload a PDF resume.")
    try:
        text = pdf_to_text(await resume.read())
    except Exception:
        raise HTTPException(400, "Could not read this PDF.")
    if len(text.strip()) < 50:
        raise HTTPException(422, "No readable text found (scanned PDF?). OCR is planned for a later phase.")
    try:
        return Orchestrator().run(text, target_family or None, job_description)
    except ValueError as e:
        raise HTTPException(422, str(e))
