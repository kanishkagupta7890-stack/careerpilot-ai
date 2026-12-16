"""Runs the Streamlit app with a fake upload, wired straight to the FastAPI app (no server needed)."""
import io
import os
import runpy
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import requests  # noqa: E402
import streamlit as st  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app.main import app  # noqa: E402

client = TestClient(app)
pdf_bytes = open(os.path.join(ROOT, "demo", "sample_resume.pdf"), "rb").read()
JD = os.environ.get("TEST_JD", "")


class Upload(io.BytesIO):
    name = "sample_resume.pdf"

    def getvalue(self):
        return pdf_bytes


class Resp:
    def __init__(self, r):
        self.status_code, self._r = r.status_code, r

    def json(self):
        return self._r.json()


def fake_post(url, files=None, data=None, timeout=None):
    n, b, t = files["resume"]
    return Resp(client.post("/analyze", files={"resume": (n, b, t)}, data=data))


requests.post = fake_post
st.file_uploader = lambda *a, **k: Upload(pdf_bytes)
st.button = lambda *a, **k: True
st.text_area = lambda *a, **k: JD
runpy.run_path(os.path.join(ROOT, "frontend", "streamlit_app.py"))
