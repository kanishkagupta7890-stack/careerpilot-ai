"""Turn a pasted job description into a job dict the matcher understands."""
import re

from .resume_parser import extract_skills

NICE_MARKERS = re.compile(
    r"^\s*(nice[- ]to[- ]have|preferred( qualifications| skills)?|bonus( points)?|good to have|"
    r"desirable|a plus|plus points?)\b.*$", re.I | re.M)


def parse_jd(text: str) -> dict:
    text = text.strip()
    first = next((l.strip() for l in text.splitlines() if l.strip()), "")
    title = first if 0 < len(first) <= 80 else "Custom job"
    m = NICE_MARKERS.search(text)
    main, nice_part = (text[:m.start()], text[m.start():]) if m else (text, "")
    required = extract_skills(main)
    nice = [s for s in extract_skills(nice_part) if s not in required]
    return {"id": 0, "title": title, "company": "Pasted job description", "role_family": "Custom",
            "required": required, "nice_to_have": nice, "text": text}
