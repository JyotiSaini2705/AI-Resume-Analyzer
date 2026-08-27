# AI-Based Resume Analysis and Job Recommendation System

An end-to-end system that analyzes a candidate's resume, cross-checks the
projects it claims against their real GitHub repos, factors in LeetCode
problem-solving and certifications, and either recommends targeted jobs
(if the fit score is strong) or specific skills/projects to build next
(if it isn't yet).

## Project structure

| File | Purpose |
|---|---|
| `app.py` | Streamlit UI tying everything together |
| `ui.py` | Visual layer — theme CSS, the radial score gauge, metric tiles, skill pills, project cards |
| `resume_parser.py` | PDF text extraction (+ OCR fallback), CGPA/skills/project-title/certification extraction |
| `github_analyzer.py` | GitHub REST API calls, resume-project ↔ repo matching, per-project quality/level scoring |
| `leetcode_analyzer.py` | LeetCode GraphQL queries for solved-problem stats |
| `scorer.py` | Combines all signals into one domain-weighted final score |
| `job_data.py` | Domain → required skills, per-domain scoring weights, job-search links, project/skill suggestions |
| `.streamlit/config.toml` | Dark theme config |

## How it works

1. **Resume parsing** (`resume_parser.py`)
   - Extracts text via `pdfplumber`; if that returns nothing (common with
     image-based/Canva-exported PDFs), falls back to OCR (`pytesseract`)
     on a rendered image of each page.
   - Extracts **CGPA** (handles `CGPA: 8.5`, `GPA: 3.8/4.0`,
     `Percentage: 85%`, and more, normalizing everything to a /10 scale).
   - Extracts **skills**, matched against a per-domain skill dictionary
     with synonym/abbreviation handling (e.g. "ML" ↔ "Machine Learning",
     "sklearn" ↔ "scikit-learn") and word-boundary matching (so "git"
     doesn't false-match inside "digital" or "GitHub").
   - Extracts **project titles** from the Projects section, handling three
     common resume formats: `Title: description`, `Title | Tech, Stack`,
     and `Title` followed by a `Tools:` line.
   - Extracts **certifications** from the Certifications section.

2. **GitHub matching** (`github_analyzer.py`)
   - For each resume-listed project, finds the best-matching GitHub repo
     using word-level name/description/README similarity (not raw
     character matching, which caused false positives like two unrelated
     "...Prediction"-named repos matching each other).
   - Matching is done **globally** (best-fit-first across every
     title × repo pair), not one title at a time in resume order — this
     avoids a weak early match "stealing" a repo that a later project
     actually deserves.
   - Each matched project is scored 0-10 within a band set by its
     classified difficulty level: **beginner 7-8, medium 8-9, advanced
     9-10** (classified via keyword signals + repo size), with position
     in the band set by description/README/stars/size quality signals.
   - Unmatched resume projects get baseline credit (3/10) rather than
     zero, since we can't verify code that isn't public.
   - If none of the matched projects reach "advanced," the UI suggests a
     domain-specific advanced project idea.

3. **LeetCode analysis** (`leetcode_analyzer.py`) — queries LeetCode's
   GraphQL endpoint (tries the newer `/u/username` profile API first,
   falls back to the older one) for solved-problem counts by difficulty,
   weighted so 300 (difficulty-weighted) problems solved = a full 10/10.

4. **Scoring** (`scorer.py`) — combines everything into one 0-10 score
   using **domain-specific weights** (see `job_data.DOMAIN_WEIGHTS`):
   - **Default** (Data Science, AI/ML, Web Dev, Android Dev): Skills 35% ·
     Projects 30% · CGPA 15% · LeetCode 20%
   - **Certification-focused** (Cybersecurity, Cloud/DevOps, Data
     Analyst): Skills 35% · Projects 25% · CGPA 15% · LeetCode 5% ·
     Certifications 20% — these fields lean more on hands-on/verified
     credentials than algorithmic-interview grinding, so LeetCode barely
     counts and certifications take its place.

5. **Recommendation** (`job_data.py`)
   - Score **< 7.5** → for each missing skill: specific tools to learn +
     a ready-to-adapt resume-line template, plus project ideas.
   - Score **≥ 7.5** → live job-search links (LinkedIn, Naukri, Indeed)
     pre-filtered for the domain.

6. **UI** (`app.py`, `ui.py`) — a "diagnostic scanner" themed Streamlit
   app (dark charcoal panels, signal-amber accent, monospace data
   readouts, a radial score gauge) with a **review/correction step**:
   after auto-parsing, the detected CGPA, skills, and certifications are
   shown as editable fields. You confirm or fix them before the score is
   calculated — no automated parser can be 100% accurate on every
   possible resume layout, so this step guarantees the *final score* is
   always accurate, since it's calculated from human-confirmed data.

## Setup

```bash
pip install -r requirements.txt
streamlit run app.py
```

### Important: install the Tesseract OCR engine

Some resumes are exported as **image-based PDFs** (common when made in Canva
or similar design tools) — they look like normal text but have no real text
layer underneath. To handle these, the parser falls back to OCR, which
needs the Tesseract engine installed separately from the Python packages:

- **Windows:** download and run the installer from
  https://github.com/UB-Mannheim/tesseract/wiki (keep the default install
  location, `C:\Program Files\Tesseract-OCR\`). The app auto-detects this
  path even if it's not added to your system PATH.
- **Mac:** `brew install tesseract`
- **Linux:** `sudo apt install tesseract-ocr`

If a resume fails to parse with a "Tesseract OCR engine isn't installed"
error, this is the fix.

Then open the local URL Streamlit prints (usually http://localhost:8501),
upload a resume PDF, pick a domain, and optionally add your GitHub/LeetCode
usernames.

## Notes for your report

- **CGPA extraction** uses regex patterns covering CGPA, GPA (4.0-scale
  auto-normalized to /10), and percentage-based grades.
- **Skill matching** uses a curated skill dictionary per domain
  (`job_data.py`) with synonym/abbreviation handling, rather than a
  trained classifier — this keeps the system explainable, which is
  usually valued in academic evaluation. As a future improvement, this
  could be replaced with a fine-tuned NER model.
- **Project-repo matching** is keyword/word-overlap based, not a
  semantic embedding model — it can be fooled by very generic project
  names/descriptions with no distinctive vocabulary, though the generic-
  word filter and README-based matching substantially reduce this.
- **Project level classification** (beginner/medium/advanced) is a
  keyword + repo-size heuristic, not real code analysis — it can't tell
  if someone wrote genuinely sophisticated code without using any
  "advanced" terminology in their README, or vice versa. Worth stating
  explicitly as a limitation.
- **GitHub API** is rate-limited to 60 requests/hour per IP when
  unauthenticated, and README fetching (one extra call per repo) uses
  this up faster than repo-listing alone. The app has an optional
  **GitHub personal access token** field (under "Advanced" in the input
  form) that raises this to 5,000/hour — no scopes are needed since it
  only reads public data. Generate one at
  https://github.com/settings/tokens → "Generate new token (classic)" →
  leave all scope checkboxes unchecked → Generate. You can also set it
  once via the `GITHUB_TOKEN` environment variable instead of pasting it
  into the UI each time.
- **LeetCode** has no official public API; this uses the same GraphQL
  endpoints LeetCode's own site uses. If it ever breaks, it's because
  LeetCode changed their internal schema — a known limitation to mention
  in your report's "Limitations" section.
- Only public GitHub/LeetCode profiles work, since no login is used.

## Possible future improvements

- Swap keyword-based skill/project matching for semantic matching using
  `sentence-transformers` for more robust handling of paraphrased or
  very differently-worded project descriptions.
- Add resume-quality checks (formatting, action verbs, quantified impact).
- Cache GitHub/LeetCode calls to avoid hitting rate limits during demos.
- Let users compare their score against an "ideal" profile for the domain.
- Let the person adjust domain scoring weights manually, on top of the
  built-in per-domain defaults.