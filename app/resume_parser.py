"""Resume Intelligence: PDF -> text -> structured profile."""
import io
import re

from pypdf import PdfReader

from .skills import SKILLS

SECTION_HEADINGS = {
    "education": r"education|academic",
    "experience": r"experience|internships?|work history|employment",
    "projects": r"projects?",
    "skills": r"(technical )?skills",
    "certifications": r"certifications?|courses",
}


def pdf_to_text(data: bytes) -> str:
    reader = PdfReader(io.BytesIO(data))
    return "\n".join((page.extract_text() or "") for page in reader.pages)


def extract_skills(text: str) -> list[str]:
    low = text.lower()
    found = []
    for canonical, aliases in SKILLS.items():
        for alias in aliases:
            if re.search(rf"(?<![a-z0-9+#]){re.escape(alias)}(?![a-z0-9+#])", low):
                found.append(canonical)
                break
    return found


def split_sections(text: str) -> dict[str, str]:
    """Split on lines that look like headings (short line matching a known heading)."""
    sections: dict[str, list[str]] = {}
    current = "header"
    for line in text.splitlines():
        stripped = line.strip().strip(":").strip()
        matched = None
        if 0 < len(stripped) <= 30:
            for name, pattern in SECTION_HEADINGS.items():
                if re.fullmatch(pattern, stripped, flags=re.I):
                    matched = name
                    break
        if matched:
            current = matched
            sections.setdefault(current, [])
        else:
            sections.setdefault(current, []).append(line)
    return {k: "\n".join(v).strip() for k, v in sections.items() if "".join(v).strip()}


def parse_resume(text: str) -> dict:
    sections = split_sections(text)
    email = re.search(r"[\w.+-]+@[\w-]+\.[\w.-]+", text)
    return {
        "email": email.group(0) if email else None,
        "skills": extract_skills(text),
        "education": sections.get("education", ""),
        "experience": sections.get("experience", ""),
        "projects": sections.get("projects", ""),
        "certifications": sections.get("certifications", ""),
        "word_count": len(text.split()),
    }
