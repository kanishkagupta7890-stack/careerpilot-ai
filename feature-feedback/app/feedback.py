"""Resume feedback: rule-based checks, no LLM needed."""
import re


def review_resume(text: str, profile: dict) -> dict:
    issues = []  # (penalty, severity, tip)
    low = text.lower()
    words = profile["word_count"]

    if not profile["email"]:
        issues.append((10, "high", "Add a professional email address at the top."))
    if "github.com" not in low and "linkedin.com" not in low:
        issues.append((8, "medium", "Add your GitHub and/or LinkedIn link so recruiters can see your work."))
    if not profile["education"]:
        issues.append((10, "high", "Add an Education section (degree, college, year)."))
    if not profile["projects"]:
        issues.append((12, "high", "Add a Projects section with 2-3 projects. This matters most for freshers."))
    if not profile["experience"]:
        issues.append((6, "medium", "Add internships, training or freelance work, even short ones."))
    n = len(profile["skills"])
    if n < 5:
        issues.append((10, "high", f"Only {n} recognised skills found. List your tools and technologies clearly."))

    body = f"{profile['projects']} {profile['experience']}"
    if not re.search(r"\d+\s*%|\b\d{2,}\b|\d+x\b", body):
        issues.append((12, "high", "Add measurable results (for example 'improved accuracy to 87%', 'processed 10,000 rows')."))
    if words < 150:
        issues.append((10, "medium", f"Resume is very short ({words} words). Describe what you built and what you achieved."))
    elif words > 900:
        issues.append((8, "medium", f"Resume is long ({words} words). Aim for one page, around 400-700 words."))
    if profile["projects"] and not re.search(
        r"\b(built|developed|created|designed|implemented|analy[sz]ed|automated|led|improved)\b", body, re.I):
        issues.append((6, "low", "Start bullet points with action verbs such as built, developed, automated, improved."))

    score = max(0, 100 - sum(p for p, _, _ in issues))
    order = {"high": 0, "medium": 1, "low": 2}
    tips = [{"severity": s, "tip": t} for _, s, t in sorted(issues, key=lambda i: order[i[1]])]
    return {"score": score, "tips": tips}
