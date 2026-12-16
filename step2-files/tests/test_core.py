import io

from fastapi.testclient import TestClient
from reportlab.pdfgen import canvas

from app.main import app
from app.matcher import match_jobs, skill_gap
from app.resume_parser import extract_skills, parse_resume

RESUME = """Asha Rao
asha@example.com
Education
B.Tech Computer Science, 2025
Skills
Python, SQL, Pandas, Excel, Git
Projects
Sales dashboard using matplotlib and pandas
Internships
Data intern at XYZ, built SQL reports and cleaned data with Pandas.
"""


def make_pdf(text: str) -> bytes:
    buf = io.BytesIO()
    c = canvas.Canvas(buf)
    y = 800
    for line in text.splitlines():
        c.drawString(50, y, line)
        y -= 16
    c.save()
    return buf.getvalue()


def test_skill_extraction_word_boundaries():
    assert "Java" not in extract_skills("I know JavaScript")
    assert "JavaScript" in extract_skills("I know JavaScript")
    assert {"Python", "SQL", "Pandas"} <= set(extract_skills(RESUME))


def test_sections_and_email():
    p = parse_resume(RESUME)
    assert p["email"] == "asha@example.com"
    assert "B.Tech" in p["education"]
    assert "Sales dashboard" in p["projects"]
    assert "Data intern" in p["experience"]


def test_matching_and_gap():
    skills = extract_skills(RESUME)
    ms = match_jobs(skills, "Data Science")
    assert ms[0]["match_percent"] >= ms[-1]["match_percent"]
    assert ms[0]["title"] == "Junior Data Analyst"
    gaps = [g["skill"] for g in skill_gap(ms)]
    assert "Power BI" in gaps


def test_api_end_to_end():
    c = TestClient(app)
    r = c.post("/analyze", files={"resume": ("cv.pdf", make_pdf(RESUME), "application/pdf")},
               data={"target_family": "Data Science"})
    assert r.status_code == 200, r.text
    d = r.json()
    assert d["top_match_percent"] > 50 and d["skills_to_improve"]
    assert c.post("/analyze", files={"resume": ("cv.txt", b"hi", "text/plain")}).status_code == 400


def test_semantic_blend():
    ms = match_jobs(extract_skills(RESUME), "Data Science", resume_text=RESUME)
    assert all("semantic_percent" in m and 0 <= m["match_percent"] <= 100 for m in ms)
    assert ms[0]["title"] == "Junior Data Analyst"


def test_vectorstore_search(tmp_path):
    from app.vectorstore import index_jobs, search_jobs
    p = str(tmp_path / "db")
    assert index_jobs(path=p) == 8
    hits = search_jobs(RESUME, k=3, path=p)
    assert len(hits) == 3 and hits[0]["semantic_percent"] >= hits[-1]["semantic_percent"]
    ds = search_jobs(RESUME, k=8, family="Data Science", path=p)
    assert ds and all(h["role_family"] == "Data Science" for h in ds)
    assert index_jobs(path=p) == 8  # upsert is idempotent
    assert len(search_jobs(RESUME, k=20, path=p)) == 8
