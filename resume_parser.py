"""
resume_parser.py
-----------------
Extracts raw text from an uploaded PDF resume and pulls out:
  - CGPA
  - Skills (matched against a master skill list from job_data.py)
  - Projects section (raw text, used for scoring project depth)
"""

import re
import io
import pdfplumber
import os
import shutil
import fitz  # PyMuPDF
import pytesseract
from PIL import Image
from job_data import DOMAIN_SKILLS

# On Windows, the Tesseract OCR engine often isn't on PATH even after
# installing it. If it's not auto-detected, fall back to the default
# install location so OCR still works without manual PATH edits.
if shutil.which("tesseract") is None:
    default_win_path = r"C:\Program Files\Tesseract-OCR\tesseract.exe"
    if os.path.exists(default_win_path):
        pytesseract.pytesseract.tesseract_cmd = default_win_path


def extract_text_from_pdf(file) -> str:
    """
    file can be a path (str) or a file-like object (e.g. Streamlit upload).

    Some resumes are exported as image-based PDFs (e.g. from Canva or a
    "print to PDF" of a design tool) — they look like text but contain no
    real text layer. pdfplumber returns '' for those, so we fall back to
    OCR (pytesseract) on a rendered image of each page.
    """
    text = _extract_text_native(file)
    if text.strip():
        return text
    # Native extraction found nothing -> likely an image-based PDF, use OCR.
    return _extract_text_via_ocr(file)


def _extract_text_native(file) -> str:
    text = ""
    with pdfplumber.open(file) as pdf:
        for page in pdf.pages:
            page_text = page.extract_text()
            if page_text:
                text += page_text + "\n"
    return text


def _extract_text_via_ocr(file) -> str:
    # file may be a path or a file-like object; PyMuPDF needs bytes either way
    if hasattr(file, "read"):
        file.seek(0)
        data = file.read()
        file.seek(0)
    else:
        with open(file, "rb") as f:
            data = f.read()

    text = ""
    doc = fitz.open(stream=data, filetype="pdf")
    try:
        for page in doc:
            pix = page.get_pixmap(dpi=200)  # higher dpi = better OCR accuracy
            img = Image.open(io.BytesIO(pix.tobytes("png")))
            text += pytesseract.image_to_string(img) + "\n"
    except pytesseract.TesseractNotFoundError:
        raise RuntimeError(
            "This resume appears to be an image-based PDF, which requires "
            "OCR to read -- but the Tesseract OCR engine isn't installed on "
            "this computer. On Windows, install it from: "
            "https://github.com/UB-Mannheim/tesseract/wiki (use default "
            "install location), then restart the app."
        )
    return text


def extract_cgpa(text: str) -> float:
    """
    Looks for many real-world CGPA/GPA/percentage formats, e.g.:
    'CGPA: 8.5', 'CGPA - 8.5/10', '8.5 CGPA', 'GPA: 3.8/4.0',
    'Percentage: 85%', 'Aggregate: 85%'.
    Returns 0.0 if nothing found (so scoring doesn't crash).
    """
    # Prefer an "aggregate"/"overall" CGPA if explicitly labeled, since
    # resumes sometimes list semester-wise CGPAs too.
    priority_patterns = [
        r"(?:overall|aggregate)\s*CGPA[:\-\s]+(\d+\.?\d*)",
    ]
    patterns = [
        r"CGPA[:\-\s]+(\d+\.?\d*)",
        r"GPA[:\-\s]+(\d+\.?\d*)",
        r"(\d+\.?\d*)\s*/\s*10\.?0?\s*CGPA",
        r"(\d+\.?\d*)\s*CGPA",
        r"(\d+\.?\d*)\s*/\s*4\.?0?\s*GPA",
        r"(\d+\.?\d*)\s*GPA",
    ]
    percentage_patterns = [
        r"(?:Percentage|Aggregate)[:\-\s]+(\d+\.?\d*)\s*%",
        r"(\d+\.?\d*)\s*%\s*(?:aggregate|marks)?",
    ]

    for pattern in priority_patterns + patterns:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            try:
                value = float(match.group(1))
                # normalize: if someone reports out of 4.0 scale, scale to 10
                if value <= 4.0:
                    value = round(value * 2.5, 2)
                return min(value, 10.0)
            except ValueError:
                continue

    # Fall back to percentage (e.g. "85%") only if no CGPA/GPA found at all,
    # converting roughly to a 10-point scale.
    for pattern in percentage_patterns:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            try:
                value = float(match.group(1))
                return round(min(value / 10, 10.0), 2)
            except ValueError:
                continue

    return 0.0


# Common alternate spellings / abbreviations for skills. Short acronyms use
# \b word boundaries to avoid false positives (e.g. "ml" inside "html").
SKILL_SYNONYMS = {
    "machine learning": [r"machine learning", r"\bml\b"],
    "deep learning": [r"deep learning", r"\bdl\b"],
    "computer vision": [r"computer vision", r"\bcv\b(?!\s*\.)"],
    "scikit-learn": [r"scikit[\s\-]?learn", r"\bsklearn\b"],
    "tensorflow": [r"tensorflow", r"\btf\b"],
    "javascript": [r"javascript", r"\bjs\b"],
    "typescript": [r"typescript", r"\bts\b"],
    "node.js": [r"node\.?js"],
    "next.js": [r"next\.?js"],
    "react": [r"react(\.js)?"],
    "kubernetes": [r"kubernetes", r"\bk8s\b"],
    "ci/cd": [r"ci\s*/\s*cd", r"\bcicd\b", r"continuous integration"],
    "aws": [r"\baws\b", r"amazon web services"],
    "gcp": [r"\bgcp\b", r"google cloud"],
    "rest api": [r"rest\s?ful?\s?api"],
    "penetration testing": [r"penetration testing", r"pentest(ing)?"],
    "ethical hacking": [r"ethical hacking", r"ethical hacker"],
    "sql injection": [r"sql injection", r"\bsqli\b"],
    "nlp": [r"\bnlp\b", r"natural language processing"],
    "opencv": [r"opencv", r"open\s?cv"],
    "github api": [r"github\s*api", r"github\s*rest\s*api", r"pygithub"],
    "git": [r"\bgit\b"],
    "power bi": [r"power\s?bi"],
    "google sheets": [r"google\s?sheets"],
    "dax": [r"\bdax\b"],
}


def _master_skill_list():
    all_skills = set()
    for skills in DOMAIN_SKILLS.values():
        all_skills.update(skills)
    return sorted(all_skills, key=len, reverse=True)  # longer phrases matched first


def extract_skills(text: str) -> list:
    text_lower = text.lower()
    found = []
    for skill in _master_skill_list():
        patterns = SKILL_SYNONYMS.get(skill, [re.escape(skill.lower())])
        if any(re.search(p, text_lower, re.IGNORECASE) for p in patterns):
            found.append(skill)
    return sorted(set(found))


def _extract_section(text: str, headings: list, next_headings: list) -> str:
    """
    Generic section extractor: grabs text between any of `headings` and
    the next occurrence of any of `next_headings`. Whitespace-tolerant
    (handles irregular spacing from OCR/PDF extraction) and preserves
    original text/newlines.
    """
    def heading_pattern(h):
        # \b word boundaries prevent false matches inside unrelated words
        # (e.g. "SKILLS" matching inside "SkillsBuild" or "Upskilling").
        return r"\b" + r"\s+".join(re.escape(w) for w in h.split()) + r"\b"

    start = -1
    start_end = 0
    for h in headings:
        m = re.search(heading_pattern(h), text, re.IGNORECASE)
        if m and (start == -1 or m.start() < start):
            start = m.start()
            start_end = m.end()
    if start == -1:
        return ""

    end = len(text)
    for h in next_headings:
        m = re.search(heading_pattern(h), text[start_end:], re.IGNORECASE)
        if m:
            end = min(end, start_end + m.start())

    return text[start:end].strip()


def extract_projects_section(text: str) -> str:
    """
    Grabs the text between a project-related heading and the next major
    heading. Falls back to empty string if no such section is found.
    """
    headings = [
        "PROJECTS", "PROJECT", "ACADEMIC PROJECTS", "PERSONAL PROJECTS",
        "KEY PROJECTS", "NOTABLE PROJECTS", "SELECTED PROJECTS",
        "MAJOR PROJECTS", "PROJECT EXPERIENCE", "PROJECT WORK",
    ]
    next_headings = [
        "EDUCATION", "EXPERIENCE", "WORK EXPERIENCE", "TECHNICAL SKILLS",
        "SKILLS", "CERTIFICATIONS", "ACHIEVEMENTS", "EXTRACURRICULAR",
        "AWARDS", "PUBLICATIONS", "INTERESTS", "REFERENCES",
    ]
    return _extract_section(text, headings, next_headings)


def extract_certifications_section(text: str) -> str:
    """
    Grabs the text between a certifications-related heading and the next
    major heading.
    """
    headings = [
        "CERTIFICATIONS", "CERTIFICATIONS & LEARNING", "CERTIFICATES",
        "LICENSES & CERTIFICATIONS", "CERTIFICATIONS & ACHIEVEMENTS",
        "COURSES & CERTIFICATIONS", "TRAINING & CERTIFICATIONS",
    ]
    next_headings = [
        "EDUCATION", "EXPERIENCE", "WORK EXPERIENCE", "TECHNICAL SKILLS",
        "SKILLS", "PROJECTS", "ACHIEVEMENTS", "EXTRACURRICULAR",
        "AWARDS", "PUBLICATIONS", "INTERESTS", "REFERENCES",
        "ADDITIONAL INFORMATION",
    ]
    return _extract_section(text, headings, next_headings)


def extract_certifications(text: str) -> list:
    """
    Extracts individual certification entries from the certifications
    section -- typically one per bullet point/line, e.g.
    '• Introduction to Cybersecurity — Cisco Networking Academy'.
    """
    section = extract_certifications_section(text)
    if not section:
        return []

    body = section.split("\n", 1)[1] if "\n" in section else ""
    lines = [l.strip() for l in body.split("\n") if l.strip()]

    certs = []
    for line in lines:
        # strip common bullet markers
        cleaned = re.sub(r"^[-–•*]\s*", "", line).strip()
        if not cleaned:
            continue
        # skip lines that are clearly not a certification entry (too long,
        # reads like a sentence/paragraph rather than a title)
        if len(cleaned.split()) > 20:
            continue
        certs.append(cleaned)
    return certs


def extract_project_titles(projects_text: str) -> list:
    """
    Extracts individual project titles from the PROJECTS section. Handles
    the most common resume formats:
      1) 'Project Title' on its own line, followed by a 'Tools: ...' /
         'Technologies: ...' line -- title is the line ABOVE the label.
      2) 'Title | Tech, Stack, Here' (pipe-separated)
      3) 'Title: description...' (colon-separated)
      4) Fallback: short standalone lines treated as titles.
    """
    if not projects_text:
        return []

    body = projects_text.split("\n", 1)[1] if "\n" in projects_text else projects_text
    lines = [l.strip() for l in body.split("\n") if l.strip()]

    GENERIC_LABELS = re.compile(
        r"^(tools|technologies|tech stack|stack|skills used|built with)\s*:", re.IGNORECASE
    )

    # Shared character set for title text: letters, digits, common
    # punctuation, AND em/en-dashes -- resumes very commonly separate a
    # title from a subtitle with "—" or "–" (e.g. "Netflix Clone — Content-
    # Based Recommendation System"), which plain ASCII hyphen classes miss.
    TITLE_CHARS = r"A-Za-z0-9 /,'&\-\u2013\u2014"

    # Format 1: title is the non-bullet, non-label line immediately before
    # a "Tools:"/"Technologies:" label line.
    label_titles = []
    for i, line in enumerate(lines):
        if GENERIC_LABELS.match(line) and i > 0:
            prev = lines[i - 1]
            if not prev.startswith(("-", "–", "•", "*")) and not GENERIC_LABELS.match(prev):
                label_titles.append(prev)
    if label_titles:
        return label_titles

    # Format 2: "Title | tech, stack"
    pipe_titles = []
    for line in lines:
        if line.startswith(("-", "–", "•", "*")):
            continue
        m = re.match(rf"^([A-Z][{TITLE_CHARS}]{{3,100}})\s*\|", line)
        if m:
            pipe_titles.append(m.group(1).strip())
    if pipe_titles:
        return pipe_titles

    # Format 3: "Title: description" (skip generic tool/tech labels)
    colon_titles = []
    for line in lines:
        m = re.match(rf"^([A-Z][{TITLE_CHARS}]{{3,100}}):", line)
        if m and not GENERIC_LABELS.match(line):
            colon_titles.append(m.group(1).strip())
    if colon_titles:
        return colon_titles

    # Format 4 (fallback): short standalone lines, not bullet points
    title_like = [
        l for l in lines
        if len(l.split()) <= 10 and not l.endswith(".")
        and not l.startswith(("-", "–", "•", "*"))
        and not GENERIC_LABELS.match(l)
    ]
    return title_like


def parse_resume(file) -> dict:
    text = extract_text_from_pdf(file)
    projects_section = extract_projects_section(text)
    return {
        "raw_text": text,
        "cgpa": extract_cgpa(text),
        "skills": extract_skills(text),
        "projects_section": projects_section,
        "project_count_estimate": _estimate_project_count(projects_section),
        "project_titles": extract_project_titles(projects_section),
        "certifications": extract_certifications(text),
    }


def _estimate_project_count(projects_text: str) -> int:
    """
    Rough heuristic with two strategies, since resumes format projects
    differently:
      1) Blank-line-separated paragraphs (common when title+description
         run together in one paragraph, e.g. "Project Name: description...").
      2) Short "title-like" lines on their own line, each followed by a
         longer description line (common in more spaced-out layouts).
    We take whichever strategy finds more distinct project entries.
    """
    if not projects_text:
        return 0

    body = projects_text.split("\n", 1)[1] if "\n" in projects_text else ""

    # Strategy 1: paragraphs separated by a blank line
    paragraphs = [p.strip() for p in body.split("\n\n") if p.strip()]
    para_count = len(paragraphs)

    # Strategy 2: colon-titled entries anywhere in the text, e.g. "X: ..."
    colon_titles = re.findall(r"(?:^|\n)([A-Z][A-Za-z0-9 /,'&\-\u2013\u2014]{3,100}:)", body)
    colon_count = len(colon_titles)

    # Strategy 3 (fallback): short title-like lines followed by description
    lines = [l.strip() for l in body.split("\n") if l.strip()]
    title_like = [l for l in lines if len(l.split()) <= 8 and not l.endswith(".")]
    line_count = max(1, len(title_like) // 2) if title_like else 0

    # Colon-titled format is the most reliable signal when present
    # (OCR line-break artifacts can inflate paragraph count).
    if colon_count > 0:
        return colon_count
    return max(para_count, line_count)