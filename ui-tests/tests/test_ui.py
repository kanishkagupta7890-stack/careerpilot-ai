import os

from streamlit.testing.v1 import AppTest

HARNESS = os.path.join(os.path.dirname(__file__), "ui_harness.py")


def test_ui_landing_page():
    at = AppTest.from_file(os.path.join(os.path.dirname(__file__), "..", "frontend", "streamlit_app.py")).run(timeout=30)
    assert not at.exception and at.sidebar.button[0].label == "Analyze"


def test_ui_full_analysis():
    at = AppTest.from_file(HARNESS).run(timeout=120)
    assert not at.exception and not at.error
    labels = [m.label for m in at.metric]
    assert labels == ["Job compatibility", "Matching job listings", "Skills to improve", "Resume quality"]
    assert [t.label for t in at.tabs] == ["🗓️ 30-day roadmap", "🎤 Interview prep", "📝 Resume feedback"]
    assert 1 <= len(at.expander) <= 11  # top 10 jobs + agent activity


def test_ui_with_pasted_job_description(monkeypatch):
    monkeypatch.setenv("TEST_JD", "Data Analyst\nNeed SQL, Power BI and Tableau.\nPreferred: Docker")
    at = AppTest.from_file(HARNESS).run(timeout=120)
    assert not at.exception and not at.error
    assert any("Data Analyst" in e.label and "Pasted job description" in e.label for e in at.expander)
