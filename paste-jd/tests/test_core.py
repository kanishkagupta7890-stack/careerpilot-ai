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
    from app.matcher import load_jobs
    from app.vectorstore import index_jobs, search_jobs
    p = str(tmp_path / "db")
    n = len(load_jobs())
    assert index_jobs(path=p) == n
    hits = search_jobs(RESUME, k=3, path=p)
    assert len(hits) == 3 and hits[0]["semantic_percent"] >= hits[-1]["semantic_percent"]
    ds = search_jobs(RESUME, k=8, family="Data Science", path=p)
    assert ds and all(h["role_family"] == "Data Science" for h in ds)
    assert index_jobs(path=p) == n  # upsert is idempotent
    assert len(search_jobs(RESUME, k=100, path=p)) == n


def test_coach_template_fallback(monkeypatch):
    from app import coach, llm
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    assert llm.generate_json("x") is None
    job = match_jobs(extract_skills(RESUME), "Data Science")[0]
    prof = parse_resume(RESUME)
    rm = coach.build_roadmap(job, job["missing_required"] + job["missing_nice_to_have"])
    assert rm["source"] == "template" and rm["weeks"][-1]["focus"] == "Portfolio and interviews"
    iv = coach.build_interview(prof, job)
    assert iv["source"] == "template" and iv["technical"] and len(iv["hr"]) == 5


def test_coach_uses_llm_and_rejects_bad_output(monkeypatch):
    from app import coach
    job = match_jobs(extract_skills(RESUME), "Data Science")[0]
    monkeypatch.setattr("app.llm.generate_json", lambda p: {"weeks": [{"week": 1, "focus": "SQL", "tasks": ["a"]}]})
    assert coach.build_roadmap(job, ["SQL"])["source"] == "llm"
    monkeypatch.setattr("app.llm.generate_json", lambda p: {"weeks": "garbage", "technical": []})
    assert coach.build_roadmap(job, ["SQL"])["source"] == "template"
    assert coach.build_interview(parse_resume(RESUME), job)["source"] == "template"


def test_api_returns_roadmap_and_interview(monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    r = TestClient(app).post("/analyze", files={"resume": ("cv.pdf", make_pdf(RESUME), "application/pdf")})
    d = r.json()
    assert r.status_code == 200 and d["roadmap"]["weeks"] and d["interview"]["hr"]


def test_orchestrator_runs_agents_in_order():
    from app.agents import Orchestrator
    out = Orchestrator().run(RESUME, "Data Science")
    names = [t["agent"] for t in out["agent_trace"]]
    assert names == ["Resume Agent", "Feedback Agent", "Job Agent", "Search Agent", "Skill Agent", "Interview Agent"]
    assert all(t["status"] == "ok" for t in out["agent_trace"])
    assert out["roadmap"] and out["interview"] and out["skills_to_improve"]


def test_optional_agent_failure_does_not_crash():
    from app.agents import Agent, Orchestrator, ResumeAgent

    class Boom(Agent):
        name, required = "Boom", False
        def run(self, state): raise RuntimeError("x")

    out = Orchestrator([ResumeAgent(), Boom()]).run(RESUME)
    assert out["agent_trace"][1]["status"] == "failed" and out["profile"]["skills"]


def test_required_agent_failure_propagates():
    import pytest
    from app.agents import Agent, Orchestrator

    class Bad(Agent):
        name = "Bad"
        def run(self, state): raise RuntimeError("x")

    with pytest.raises(RuntimeError):
        Orchestrator([Bad()]).run(RESUME)


def test_feedback_flags_weak_resume_and_rewards_good_one():
    from app.feedback import review_resume
    weak = "Rahul\nI like computers and want a job in tech please hire me thanks a lot " * 3
    fw = review_resume(weak, parse_resume(weak))
    tips = " ".join(t["tip"] for t in fw["tips"])
    assert fw["score"] < 50 and "email" in tips and "Projects" in tips and "skills" in tips
    good = RESUME + "\nBuilt a churn model with 87% accuracy on 10000 rows. github.com/asha\n" + "extra words " * 80
    fg = review_resume(good, parse_resume(good))
    assert fg["score"] > fw["score"] and fg["score"] >= 80
    assert fw["tips"][0]["severity"] == "high"


def test_data_integrity():
    from app.matcher import load_jobs
    from app.skills import SKILLS
    jobs = load_jobs()
    assert len({j["id"] for j in jobs}) == len(jobs) >= 30
    for j in jobs:
        for sk in j["required"] + j["nice_to_have"]:
            assert sk in SKILLS, f"{j['title']}: unknown skill {sk}"
        assert not set(j["required"]) & set(j["nice_to_have"])
    assert len({j["role_family"] for j in jobs}) == 5


def test_new_skills_detected():
    t = "Built REST APIs in Node.js and C++ tools; used Docker, CI/CD, MongoDB, LLMs and Kubernetes. Knows C and Java."
    got = set(extract_skills(t))
    assert {"REST APIs", "Node.js", "C++", "Docker", "CI/CD", "MongoDB", "Generative AI", "Kubernetes", "Java"} <= got
    assert "JavaScript" not in got


JD = """Junior Data Analyst - Acme
We need strong SQL, Python and Power BI skills. Experience with Tableau is expected.
Preferred qualifications:
Knowledge of statistics and Docker.
"""


def test_parse_jd_splits_required_and_nice():
    from app.jd import parse_jd
    j = parse_jd(JD)
    assert j["title"].startswith("Junior Data Analyst")
    assert {"SQL", "Python", "Power BI", "Tableau"} <= set(j["required"])
    assert set(j["nice_to_have"]) == {"Statistics", "Docker"}


def test_orchestrator_with_pasted_jd():
    from app.agents import Orchestrator
    out = Orchestrator().run(RESUME, None, JD)
    assert len(out["all_matches"]) == 1
    top = out["all_matches"][0]
    assert set(top["missing_required"]) == {"Power BI", "Tableau"}
    assert out["roadmap"]["target_role"].startswith("Junior Data Analyst")
    assert out["agent_trace"][3]["summary"].startswith("Skipped")


def test_api_pasted_jd_and_empty_jd_error():
    c = TestClient(app)
    f = {"resume": ("cv.pdf", make_pdf(RESUME), "application/pdf")}
    assert c.post("/analyze", files=f, data={"job_description": JD}).status_code == 200
    r = c.post("/analyze", files=f, data={"job_description": "We value hard work and honesty in all we do."})
    assert r.status_code == 422 and "skills" in r.json()["detail"]
