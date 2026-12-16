"""Job Matching + Skill Gap Detection (Phase 1: skill overlap; Phase 2: embeddings)."""
import json
from pathlib import Path

JOBS_PATH = Path(__file__).resolve().parent.parent / "data" / "jobs.json"
REQUIRED_WEIGHT = 0.75  # required skills count more than nice-to-have


def load_jobs() -> list[dict]:
    return json.loads(JOBS_PATH.read_text())


def score_job(candidate_skills: set[str], job: dict) -> dict:
    req, nice = set(job["required"]), set(job["nice_to_have"])
    req_hit = len(req & candidate_skills) / len(req) if req else 1.0
    nice_hit = len(nice & candidate_skills) / len(nice) if nice else 1.0
    score = round(100 * (REQUIRED_WEIGHT * req_hit + (1 - REQUIRED_WEIGHT) * nice_hit))
    return {
        **job,
        "match_percent": score,
        "matched_skills": sorted((req | nice) & candidate_skills),
        "missing_required": sorted(req - candidate_skills),
        "missing_nice_to_have": sorted(nice - candidate_skills),
    }


SEMANTIC_WEIGHT = 0.3  # final = 70% skill overlap + 30% semantic similarity


def match_jobs(candidate_skills: list[str], target_family: str | None = None, min_score: int = 0,
               resume_text: str | None = None) -> list[dict]:
    skills = set(candidate_skills)
    jobs = load_jobs()
    if target_family:
        jobs = [j for j in jobs if j["role_family"].lower() == target_family.lower()]
    results = [score_job(skills, j) for j in jobs]
    if resume_text and results:
        from .semantic import job_text, similarities
        sims, backend = similarities(resume_text, [job_text(j) for j in jobs])
        for r, sim in zip(results, sims):
            r["skill_percent"] = r["match_percent"]
            r["semantic_percent"] = round(100 * sim)
            r["match_percent"] = round((1 - SEMANTIC_WEIGHT) * r["skill_percent"] + SEMANTIC_WEIGHT * r["semantic_percent"])
            r["semantic_backend"] = backend
    results = [r for r in results if r["match_percent"] >= min_score]
    return sorted(results, key=lambda r: r["match_percent"], reverse=True)


def skill_gap(matches: list[dict], top_n: int = 5) -> list[dict]:
    """Most frequently missing skills across the top matches, ranked by demand."""
    counts: dict[str, int] = {}
    for m in matches[:top_n]:
        for s in m["missing_required"]:
            counts[s] = counts.get(s, 0) + 2
        for s in m["missing_nice_to_have"]:
            counts[s] = counts.get(s, 0) + 1
    return [{"skill": s, "demand_score": c} for s, c in sorted(counts.items(), key=lambda kv: -kv[1])]
