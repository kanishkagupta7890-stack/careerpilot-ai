"""Step 3.2 - learning roadmap + interview questions (LLM with template fallback)."""
from . import llm

HR_QUESTIONS = [
    "Tell me about yourself and why you are targeting this role.",
    "Describe a challenge in a project or internship and how you handled it.",
    "Tell me about a time you worked in a team and disagreed with someone.",
    "Where do you want to be in three years?",
    "How do you keep learning new tools and technologies?",
]


def _chunks(items: list[str], n: int) -> list[list[str]]:
    out = [[] for _ in range(n)]
    for i, it in enumerate(items):
        out[i % n].append(it)
    return out


def _template_roadmap(job: dict, skills_to_learn: list[str], days: int) -> dict:
    learn = list(dict.fromkeys(skills_to_learn))[:6] or ["advanced practice in your strongest skills"]
    groups = _chunks(learn, 3)
    weeks = []
    for i, g in enumerate(groups, 1):
        if not g:
            continue
        weeks.append({"week": i, "focus": ", ".join(g), "tasks": [
            *[f"Learn {s}: follow one beginner course and finish 5 practice exercises" for s in g],
            f"Build a small mini-project that uses {g[0]}",
        ]})
    n = len(weeks) + 1
    weeks.append({"week": n, "focus": "Portfolio and interviews", "tasks": [
        f"Build one end-to-end project aimed at a {job['title']} role and publish it on GitHub",
        "Add the new skills and project to your resume",
        "Do 3 mock interviews and apply to 10 jobs",
    ]})
    return {"source": "template", "target_role": job["title"], "days": days, "weeks": weeks}


def build_roadmap(job: dict, skills_to_learn: list[str], days: int = 30) -> dict:
    prompt = (
        f"Create a {days}-day learning roadmap for a student targeting the role '{job['title']}'. "
        f"Skills to learn: {', '.join(skills_to_learn) or 'none (focus on projects)'}. "
        'Reply with JSON only: {"weeks":[{"week":1,"focus":"...","tasks":["..."]}]}. '
        "4 weeks, 3-5 concrete tasks per week, beginner friendly, end with a portfolio project."
    )
    data = llm.generate_json(prompt)
    weeks = data.get("weeks") if isinstance(data, dict) else None
    if isinstance(weeks, list) and weeks and all(isinstance(w, dict) and w.get("tasks") for w in weeks):
        return {"source": "llm", "target_role": job["title"], "days": days, "weeks": weeks}
    return _template_roadmap(job, skills_to_learn, days)


def _template_interview(profile: dict, job: dict) -> dict:
    have = [s for s in job["required"] + job["nice_to_have"] if s in profile["skills"]][:4]
    missing = [s for s in job["required"] if s not in profile["skills"]][:3]
    tech = [f"Describe a project where you used {s}. What problem did it solve and what would you improve?" for s in have]
    tech += [f"You have not used {s} much yet. How would you learn it and where would it fit in this role?" for s in missing]
    tech.append(f"Why are you a good fit for the {job['title']} role?")
    return {"source": "template", "technical": tech, "hr": HR_QUESTIONS}


def build_interview(profile: dict, job: dict) -> dict:
    prompt = (
        f"Write interview questions for a candidate applying as '{job['title']}'. "
        f"Candidate skills: {', '.join(profile['skills'])}. Projects: {profile.get('projects', '')[:600]}. "
        f"Job requires: {', '.join(job['required'])}. "
        'Reply with JSON only: {"technical":["... 6 questions"],"hr":["... 5 questions"]}.'
    )
    data = llm.generate_json(prompt)
    if isinstance(data, dict) and isinstance(data.get("technical"), list) and isinstance(data.get("hr"), list) \
            and data["technical"] and data["hr"]:
        return {"source": "llm", "technical": data["technical"], "hr": data["hr"]}
    return _template_interview(profile, job)
