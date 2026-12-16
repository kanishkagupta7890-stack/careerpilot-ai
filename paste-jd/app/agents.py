"""Step 4 - multi-agent pipeline.

Each agent reads from and writes to a shared `state` dict. The Orchestrator runs
them in order, records a trace, and keeps optional agents from crashing the run.
"""
import time
from dataclasses import dataclass

from .feedback import review_resume
from .coach import build_interview, build_roadmap
from .jd import parse_jd
from .matcher import SEMANTIC_WEIGHT, match_jobs, score_job, skill_gap
from .resume_parser import parse_resume
from .vectorstore import search_jobs


class Agent:
    name = "agent"
    required = True  # if a required agent fails the whole run fails

    def run(self, state: dict) -> str:
        """Do the work, mutate `state`, return a one-line summary for the trace."""
        raise NotImplementedError


class ResumeAgent(Agent):
    name = "Resume Agent"

    def run(self, state):
        state["profile"] = parse_resume(state["text"])
        return f"Found {len(state['profile']['skills'])} skills"


class FeedbackAgent(Agent):
    name = "Feedback Agent"
    required = False

    def run(self, state):
        state["feedback"] = review_resume(state["text"], state["profile"])
        return f"Resume quality {state['feedback']['score']}/100, {len(state['feedback']['tips'])} tips"


class JobAgent(Agent):
    name = "Job Agent"

    def run(self, state):
        if state.get("custom_job"):
            return self._match_custom(state)
        m = match_jobs(state["profile"]["skills"], state.get("target_family"), resume_text=state["text"])
        state["matches"] = m
        state["top_job"] = m[0] if m else None
        return f"{len(m)} jobs scored, best: {m[0]['title']} ({m[0]['match_percent']}%)" if m else "No jobs found"


    def _match_custom(self, state):
        from .semantic import similarities
        job = state["custom_job"]
        r = score_job(set(state["profile"]["skills"]), job)
        sim, backend = similarities(state["text"], [job["text"]])
        r["skill_percent"], r["semantic_percent"] = r["match_percent"], round(100 * sim[0])
        r["match_percent"] = round((1 - SEMANTIC_WEIGHT) * r["skill_percent"] + SEMANTIC_WEIGHT * r["semantic_percent"])
        r["semantic_backend"] = backend
        state["matches"], state["top_job"] = [r], r
        return f"Matched against pasted job '{job['title']}' ({r['match_percent']}%)"


class SemanticSearchAgent(Agent):
    name = "Search Agent"
    required = False

    def run(self, state):
        if state.get("custom_job"):
            return "Skipped (pasted job description)"
        state["semantic_search"] = search_jobs(state["text"], k=5, family=state.get("target_family"))
        return f"{len(state['semantic_search'])} nearest jobs from vector store"


class SkillAgent(Agent):
    name = "Skill Agent"

    def run(self, state):
        state["gaps"] = skill_gap(state["matches"])
        top = state["top_job"]
        if top:
            learn = top["missing_required"] + top["missing_nice_to_have"]
            state["roadmap"] = build_roadmap(top, learn)
        return f"{len(state['gaps'])} skills to improve"


class InterviewAgent(Agent):
    name = "Interview Agent"
    required = False

    def run(self, state):
        if not state["top_job"]:
            return "Skipped (no target job)"
        state["interview"] = build_interview(state["profile"], state["top_job"])
        iv = state["interview"]
        return f"{len(iv['technical'])} technical + {len(iv['hr'])} HR questions ({iv['source']})"


@dataclass
class Orchestrator:
    agents: list[Agent] = None

    def __post_init__(self):
        self.agents = self.agents or [ResumeAgent(), FeedbackAgent(), JobAgent(), SemanticSearchAgent(), SkillAgent(), InterviewAgent()]

    def run(self, text: str, target_family: str | None = None, job_description: str | None = None) -> dict:
        state = {"text": text, "target_family": target_family}
        if job_description and job_description.strip():
            job = parse_jd(job_description)
            if not job["required"] and not job["nice_to_have"]:
                raise ValueError("No recognisable skills found in the job description.")
            state["custom_job"] = job
        trace = []
        for agent in self.agents:
            t0 = time.perf_counter()
            try:
                summary, status = agent.run(state), "ok"
            except Exception as e:
                if agent.required:
                    raise
                summary, status = f"{type(e).__name__}: {e}", "failed"
            trace.append({"agent": agent.name, "status": status, "summary": summary,
                          "seconds": round(time.perf_counter() - t0, 3)})
        matches = state.get("matches", [])
        return {
            "profile": state["profile"],
            "top_match_percent": matches[0]["match_percent"] if matches else 0,
            "matching_jobs": [m for m in matches if m["match_percent"] >= 50],
            "all_matches": matches,
            "semantic_search": state.get("semantic_search", []),
            "skills_to_improve": state.get("gaps", []),
            "roadmap": state.get("roadmap"),
            "interview": state.get("interview"),
            "feedback": state.get("feedback"),
            "agent_trace": trace,
        }
