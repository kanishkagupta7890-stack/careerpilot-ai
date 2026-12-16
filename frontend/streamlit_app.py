"""Streamlit UI. Run: streamlit run frontend/streamlit_app.py (backend must be running)."""
import os

import requests
import streamlit as st

API = os.getenv("API_URL", "http://localhost:8000")

st.set_page_config(page_title="CareerPilot AI", page_icon="🧭", layout="wide")
st.title("🧭 CareerPilot AI")
st.caption("Upload your resume, see your best-fit jobs and the skills you're missing.")

with st.sidebar:
    family = st.selectbox("Target field", ["Any", "Data Science", "AI", "Software"])
    pdf = st.file_uploader("Resume (PDF)", type=["pdf"])
    go = st.button("Analyze", type="primary", disabled=pdf is None)

if go and pdf:
    with st.spinner("Analyzing..."):
        try:
            r = requests.post(
                f"{API}/analyze",
                files={"resume": (pdf.name, pdf.getvalue(), "application/pdf")},
                data={"target_family": "" if family == "Any" else family},
                timeout=60,
            )
        except requests.ConnectionError:
            st.error(f"Backend not reachable at {API}. Start it with: uvicorn app.main:app")
            st.stop()
    if r.status_code != 200:
        st.error(r.json().get("detail", "Something went wrong."))
        st.stop()
    d = r.json()

    c1, c2, c3 = st.columns(3)
    c1.metric("Job compatibility", f"{d['top_match_percent']}%")
    c2.metric("Matching job listings", len(d["matching_jobs"]))
    c3.metric("Skills to improve", len(d["skills_to_improve"]))

    left, right = st.columns(2)
    with left:
        st.subheader("Skills found")
        st.write(", ".join(d["profile"]["skills"]) or "None detected")
        st.subheader("Skills to improve")
        for g in d["skills_to_improve"]:
            st.write(f"- **{g['skill']}**")
    with right:
        st.subheader("Job matches")
        for j in d["all_matches"]:
            with st.expander(f"{j['title']} · {j['company']} — {j['match_percent']}%"):
                st.progress(j["match_percent"] / 100)
                st.write("✅ Matched:", ", ".join(j["matched_skills"]) or "—")
                st.write("❌ Missing (required):", ", ".join(j["missing_required"]) or "—")
else:
    st.info("Upload a PDF resume in the sidebar and click **Analyze**.")
