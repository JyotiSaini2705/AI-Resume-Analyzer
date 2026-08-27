"""
github_analyzer.py
-------------------
Uses the public GitHub REST API to evaluate a user's project activity.
Unauthenticated requests are rate-limited to 60/hour per IP -- fine for
occasional testing, but easy to exhaust during active development/demos.
Call set_github_token() with a personal access token (no scopes needed
for public data) to raise this to 5,000/hour -- see README for how to
generate one.

Two modes:
  - analyze_github(): overall profile stats (repo count, stars, languages)
  - match_resume_projects_to_github(): matches specific resume-mentioned
    project names to actual repos and scores each one individually, since
    most people only list 2-3 real projects on a resume -- scoring should
    reflect the quality of THOSE projects, not just total repo count.
"""

import os
import re
import base64
import difflib
import requests
from datetime import datetime

GITHUB_API = "https://api.github.com"

# Optional personal access token to raise the rate limit from 60/hour to
# 5,000/hour. Picked up from the GITHUB_TOKEN environment variable if set;
# can also be set at runtime via set_github_token() (e.g. from a Streamlit
# input field), which takes precedence.
_GITHUB_TOKEN = os.environ.get("GITHUB_TOKEN", "")


def _build_headers() -> dict:
    headers = {
        "User-Agent": "resume-ai-project",
        "Accept": "application/vnd.github+json",
    }
    if _GITHUB_TOKEN:
        headers["Authorization"] = f"Bearer {_GITHUB_TOKEN}"
    return headers


HEADERS = _build_headers()


def set_github_token(token: str):
    """Sets a personal access token at runtime (e.g. from a UI field) and
    rebuilds HEADERS to use it. Pass an empty string to clear it."""
    global _GITHUB_TOKEN, HEADERS
    _GITHUB_TOKEN = (token or "").strip()
    HEADERS = _build_headers()


def has_github_token() -> bool:
    return bool(_GITHUB_TOKEN)


# How many resume-listed projects we benchmark against for a full score.
# Most resumes list 2-3 real projects, not 10+.
PROJECT_BENCHMARK_COUNT = 3


def extract_username(url_or_username: str) -> str:
    """Accepts either a full GitHub URL or a plain username."""
    url_or_username = url_or_username.strip().rstrip("/")
    if "github.com" in url_or_username:
        return url_or_username.split("github.com/")[-1].split("/")[0]
    return url_or_username


def _diagnose_github_error(resp) -> str:
    """
    Builds an accurate error message from a failed GitHub API response.
    Critically distinguishes 403 (rate-limited -- very common on the free
    unauthenticated tier of 60 requests/hour) from 404 (the username
    genuinely doesn't exist) -- the previous version reported both as
    "user not found", which was actively misleading for the common case.
    """
    if resp.status_code == 404:
        return "GitHub user not found -- double check the username/URL."
    if resp.status_code == 403:
        remaining = resp.headers.get("X-RateLimit-Remaining")
        reset_ts = resp.headers.get("X-RateLimit-Reset")
        if remaining == "0" and reset_ts:
            reset_time = datetime.fromtimestamp(int(reset_ts)).strftime("%H:%M:%S")
            return (
                f"GitHub API rate limit reached (60 requests/hour on the "
                f"free tier). Resets at {reset_time} local server time -- "
                f"try again after that, or add a personal access token."
            )
        return "GitHub API request was forbidden (403) -- likely rate-limited. Try again shortly."
    return f"GitHub API error (status {resp.status_code})."


def analyze_github(url_or_username: str, domain_skills: list) -> dict:
    username = extract_username(url_or_username)
    result = {
        "username": username,
        "valid": False,
        "public_repos": 0,
        "total_stars": 0,
        "languages_used": [],
        "matched_skills": [],
        "score": 0.0,
        "error": None,
    }

    try:
        user_resp = requests.get(f"{GITHUB_API}/users/{username}", headers=HEADERS, timeout=10)
        if user_resp.status_code != 200:
            result["error"] = _diagnose_github_error(user_resp)
            return result

        user_data = user_resp.json()
        result["valid"] = True
        result["public_repos"] = user_data.get("public_repos", 0)

        repos_resp = requests.get(
            f"{GITHUB_API}/users/{username}/repos",
            headers=HEADERS,
            params={"per_page": 100, "sort": "updated"},
            timeout=10,
        )
        repos = repos_resp.json() if repos_resp.status_code == 200 else []

        languages = set()
        total_stars = 0
        for repo in repos:
            if repo.get("fork"):
                continue  # skip forked repos, only count original work
            if repo.get("language"):
                languages.add(repo["language"].lower())
            total_stars += repo.get("stargazers_count", 0)

        result["languages_used"] = sorted(languages)
        result["total_stars"] = total_stars

        # match GitHub languages against the domain's required skills
        matched = [s for s in domain_skills if s.lower() in languages]
        result["matched_skills"] = matched

        # --- scoring heuristic (0-10 scale) ---
        repo_score = min(len([r for r in repos if not r.get("fork")]) / 6, 1.0) * 5  # up to 5 pts for repo count
        star_score = min(total_stars / 10, 1.0) * 2                                  # up to 2 pts for stars
        skill_score = (len(matched) / max(len(domain_skills), 1)) * 3               # up to 3 pts for skill match
        result["score"] = round(repo_score + star_score + skill_score, 2)

    except requests.RequestException as e:
        result["error"] = f"Network error while contacting GitHub: {e}"

    return result


def _normalize(text: str) -> str:
    return re.sub(r"[^a-z0-9]", "", text.lower())


def _words(text: str) -> set:
    """Tokenizes into lowercase words, splitting on any non-alphanumeric
    boundary (hyphens, underscores, spaces, punctuation)."""
    return set(re.findall(r"[a-z0-9]+", text.lower()))


# Generic ML/CS project vocabulary that appears in almost every README
# regardless of what the project actually does -- excluded from overlap
# scoring so it can't manufacture a false match the way "prediction" did
# between two otherwise-unrelated projects.
GENERIC_PROJECT_WORDS = {
    "python", "project", "system", "using", "machine", "learning", "data",
    "based", "application", "tool", "algorithm", "algorithms", "approach",
    "developed", "development", "implementation", "implementing", "dataset",
    "datasets", "analysis", "classification", "prediction", "predictive",
    "regression", "model", "models", "modelling", "modeling", "build",
    "built", "creating", "created", "framework", "features", "feature",
}


def _distinctive_words(text: str) -> set:
    return {w for w in _words(text) if len(w) > 3 and w not in GENERIC_PROJECT_WORDS}


def _soft_word_overlap(words_a: set, words_b: set) -> int:
    """
    Counts matching words between two sets, treating near-identical words
    (e.g. British/American spelling like "tumour"/"tumor", or minor plural
    differences like "algorithm"/"algorithms") as a match too. Uses a high
    similarity threshold so it only catches genuine near-duplicates, not
    generic words that happen to share a stem.
    """
    used_b = set()
    count = 0
    for wa in words_a:
        if wa in words_b:
            count += 1
            used_b.add(wa)
            continue
        for wb in words_b:
            if wb in used_b:
                continue
            if difflib.SequenceMatcher(None, wa, wb).ratio() >= 0.72:
                count += 1
                used_b.add(wb)
                break
    return count


def _title_similarity(resume_title: str, repo_name: str, repo_description: str, readme_text: str = "") -> float:
    """
    Combines name-word overlap and description/README keyword overlap to
    judge whether a GitHub repo is likely the same project as a resume
    entry. The one-line repo 'description' is often sparse or missing --
    the README usually actually explains what the project does, so it's
    included as a second, richer source of overlap.

    Uses WORD-level overlap (with light fuzzy matching for spelling
    variants) rather than raw character similarity on the full
    concatenated string -- character-level matching gives misleadingly
    high scores whenever two unrelated names happen to share a common
    suffix like "prediction" or "system", even with zero real semantic
    relationship.
    """
    title_words = _distinctive_words(resume_title)
    repo_name_words = _words(repo_name.replace("-", " ").replace("_", " "))

    name_sim = 0.0
    if title_words:
        name_sim = _soft_word_overlap(title_words, repo_name_words) / len(title_words)

    desc_sim = 0.0
    if repo_description and title_words:
        desc_words = _words(repo_description)
        desc_sim = _soft_word_overlap(title_words, desc_words) / len(title_words)

    readme_sim = 0.0
    if readme_text and title_words:
        readme_words = _words(readme_text)
        readme_sim = _soft_word_overlap(title_words, readme_words) / len(title_words)

    return max(name_sim, desc_sim, readme_sim)


def _fetch_repo_readme_text(username: str, repo_name: str) -> str:
    """
    Fetches and decodes a repo's README content (GitHub returns it as
    base64-encoded JSON). A repo's one-line 'description' field is often
    too sparse to match against -- the README usually actually explains
    what the project does. Returns "" if there's no README or on error.
    Truncated to keep word-overlap comparisons from being skewed by long
    boilerplate (badges, install instructions, license text, etc).
    """
    try:
        resp = requests.get(
            f"{GITHUB_API}/repos/{username}/{repo_name}/readme",
            headers=HEADERS, timeout=8,
        )
        if resp.status_code != 200:
            return ""
        content_b64 = resp.json().get("content", "")
        text = base64.b64decode(content_b64).decode("utf-8", errors="ignore")
        return text[:3000]
    except (requests.RequestException, ValueError):
        return ""


# Keyword signals used to classify a project's apparent difficulty level.
# Heuristic and imperfect by nature (can't run the code or read every
# file), but combined with repo size gives a reasonable signal.
ADVANCED_KEYWORDS = [
    "microservice", "distributed system", "kubernetes", "ci/cd",
    "continuous integration", "oauth", "authentication", "websocket",
    "real-time", "scalable", "scalability", "load balancing", "caching",
    "redis", "concurrency", "multithread", "asynchronous", "graphql",
    "api gateway", "deep learning", "neural network", "transformer",
    "large language model", "reinforcement learning", "computer vision",
    "natural language processing", "distributed training",
    "model deployment", "mlops", "kafka", "message queue",
    "elasticsearch", "sharding", "system design", "design pattern",
    "unit test", "integration test", "test coverage", "cloud native",
    "serverless", "ensemble", "hyperparameter tuning", "fault tolerance",
    "high availability", "production-grade", "end-to-end pipeline",
]
BEGINNER_KEYWORDS = [
    "tutorial", "clone", "simple", "basic", "beginner", "practice",
    "student project", "first project", "hello world", "todo list",
    "todo app", "calculator app", "guess the number", "rock paper scissors",
    "portfolio website", "personal website", "landing page",
    "static website", "learning project", "course project", "assignment",
    "mini project", "cli tool", "command line tool",
]


def classify_project_level(repo: dict, readme_text: str) -> str:
    """
    Classifies a matched project as 'beginner', 'medium', or 'advanced'
    using keyword signals from its description/README plus repo size as a
    rough proxy for code substance.
    """
    text = f"{repo.get('description') or ''} {readme_text}".lower()
    size_kb = repo.get("size", 0)

    adv_hits = sum(1 for kw in ADVANCED_KEYWORDS if kw in text)
    beg_hits = sum(1 for kw in BEGINNER_KEYWORDS if kw in text)

    if adv_hits >= 2 or (adv_hits >= 1 and size_kb > 2000):
        return "advanced"
    if beg_hits >= 2 and adv_hits == 0:
        return "beginner"
    if adv_hits >= 1 or size_kb > 800:
        return "medium"
    return "beginner"


def score_single_repo(repo: dict, readme_text: str, has_readme: bool) -> tuple:
    """
    Scores one repo within a band determined by its difficulty level, per
    the user's requested scale:
      beginner -> 7.0-8.0, medium -> 8.0-9.0, advanced -> 9.0-10.0
    Position within the band is set by existing quality signals (has a
    description, has a README, code substance via size, community
    validation via stars, has a detected language).
    Returns (score, level).
    """
    level = classify_project_level(repo, readme_text)

    quality = 0.0
    if repo.get("description"):
        quality += 0.2
    if has_readme:
        quality += 0.2
    size_kb = repo.get("size", 0)
    quality += min(size_kb / 1000, 1.0) * 0.3
    stars = repo.get("stargazers_count", 0)
    quality += min(stars / 5, 1.0) * 0.2
    if repo.get("language"):
        quality += 0.1
    quality = min(quality, 1.0)

    band = {"beginner": (7.0, 8.0), "medium": (8.0, 9.0), "advanced": (9.0, 10.0)}
    lo, hi = band[level]
    score = round(lo + quality * (hi - lo), 2)
    return score, level


def has_advanced_project(matches: list) -> bool:
    """True if at least one resume project matched a GitHub repo classified
    as 'advanced'. Used to prompt the user to add a more ambitious project
    when everything on their resume is beginner/medium level."""
    return any(m.get("level") == "advanced" for m in matches)


def match_resume_projects_to_github(url_or_username: str, resume_project_titles: list) -> dict:
    """
    For each project title mentioned in the resume, finds the best-matching
    GitHub repo (if any) and scores that specific repo. Returns per-project
    detail plus an overall score benchmarked against PROJECT_BENCHMARK_COUNT
    projects (most resumes list 2-3 real projects, not many).
    """
    username = extract_username(url_or_username)
    result = {
        "username": username,
        "matches": [],   # list of {resume_title, matched_repo, similarity, score}
        "overall_score": 0.0,
        "error": None,
    }

    if not resume_project_titles:
        result["error"] = "No project titles detected on the resume to match."
        return result

    try:
        repos_resp = requests.get(
            f"{GITHUB_API}/users/{username}/repos",
            headers=HEADERS,
            params={"per_page": 100},
            timeout=10,
        )
        if repos_resp.status_code != 200:
            result["error"] = _diagnose_github_error(repos_resp)
            return result

        repos = [r for r in repos_resp.json() if not r.get("fork")]
        if not repos:
            result["error"] = "No public non-fork repositories found for this GitHub account."
            return result

        # Prefetch each repo's README once (cached) -- a repo's one-line
        # "description" field is often missing or too sparse to match
        # against, but the README usually actually explains the project.
        # Fetched once per repo up front rather than per title comparison.
        readme_cache = {repo["name"]: _fetch_repo_readme_text(username, repo["name"]) for repo in repos}

        # Build the FULL similarity matrix (every title x every repo) and
        # assign matches globally, best-fit-first -- not one title at a
        # time in resume order. Sequential per-title assignment lets an
        # earlier, weaker match "steal" a repo that a later title actually
        # fits much better (e.g. resume order happens to put a vague
        # project before the one that's a near-exact name match).
        MATCH_THRESHOLD = 0.35
        candidates = []  # (similarity, title, repo)
        for title in resume_project_titles:
            for repo in repos:
                sim = _title_similarity(
                    title, repo["name"], repo.get("description") or "",
                    readme_cache.get(repo["name"], ""),
                )
                if sim >= MATCH_THRESHOLD:
                    candidates.append((sim, title, repo))
        candidates.sort(key=lambda c: c[0], reverse=True)

        assigned_title_to_repo = {}
        used_repo_names = set()
        for sim, title, repo in candidates:
            if title in assigned_title_to_repo or repo["name"] in used_repo_names:
                continue
            assigned_title_to_repo[title] = (repo, sim)
            used_repo_names.add(repo["name"])

        for title in resume_project_titles:
            if title in assigned_title_to_repo:
                repo, sim = assigned_title_to_repo[title]
                has_readme = bool(readme_cache.get(repo["name"]))
                repo_score, level = score_single_repo(repo, readme_cache.get(repo["name"], ""), has_readme)
                result["matches"].append({
                    "resume_title": title,
                    "matched_repo": repo["name"],
                    "repo_url": repo.get("html_url"),
                    "similarity": round(sim, 2),
                    "score": repo_score,
                    "level": level,
                })
            else:
                # Resume lists a project but no matching repo was found --
                # give partial credit since we can't verify code quality.
                result["matches"].append({
                    "resume_title": title,
                    "matched_repo": None,
                    "repo_url": None,
                    "similarity": 0.0,
                    "score": 3.0,  # baseline credit for a described-but-unverified project
                    "level": "unverified",
                })

        # Benchmark against PROJECT_BENCHMARK_COUNT: average the scored
        # projects, but only count up to the benchmark so having 3 solid
        # projects reaches a full score, not diluted by more or fewer.
        scores = [m["score"] for m in result["matches"]][:PROJECT_BENCHMARK_COUNT]
        result["overall_score"] = round(sum(scores) / min(len(resume_project_titles), PROJECT_BENCHMARK_COUNT), 2) if scores else 0.0

    except requests.RequestException as e:
        result["error"] = f"Network error while contacting GitHub: {e}"

    return result