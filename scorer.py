"""
scorer.py
---------
Combines resume, GitHub, and LeetCode signals into one final score (0-10)
using a transparent, domain-aware weighted formula -- easy to explain in
a project report.

Weights vary by domain (see job_data.DOMAIN_WEIGHTS): technical-interview
-heavy domains weight LeetCode normally, while domains where hands-on
credentials matter more than algorithm grinding (Cybersecurity, Cloud/
DevOps, Data Analyst) shift that weight to certifications instead.
"""

from job_data import get_required_skills, get_domain_weights, CERT_RELEVANCE_KEYWORDS


def skill_match_score(resume_skills: list, domain: str) -> tuple:
    required = set(s.lower() for s in get_required_skills(domain))
    have = set(s.lower() for s in resume_skills)
    matched = required & have
    missing = required - have
    score = (len(matched) / len(required)) * 10 if required else 0
    return round(score, 2), sorted(matched), sorted(missing)


def project_quality_score(project_match_result: dict) -> float:
    """
    Uses the per-project GitHub-matched scores (see
    github_analyzer.match_resume_projects_to_github), already benchmarked
    against ~3 resume-listed projects -- this rewards a few well-built,
    verifiable projects rather than sheer repo count.
    """
    if not project_match_result or project_match_result.get("error"):
        return 0.0
    return round(project_match_result.get("overall_score", 0.0), 2)


def certification_score(certifications: list, domain: str) -> float:
    """
    Scores certifications on a 0-10 scale: a base score for simply having
    a reasonable number of them, plus a bonus for ones relevant to the
    selected domain (e.g. a CEH cert counts for more in Cybersecurity than
    an unrelated one does).
    """
    if not certifications:
        return 0.0

    base = min(len(certifications) / 4, 1.0) * 7  # up to 7 pts for volume

    keywords = CERT_RELEVANCE_KEYWORDS.get(domain, [])
    relevant_count = sum(
        1 for c in certifications if any(kw in c.lower() for kw in keywords)
    )
    bonus = min(relevant_count / 2, 1.0) * 3  # up to 3 pts for relevance

    return round(min(base + bonus, 10.0), 2)


def compute_final_score(cgpa: float, resume_skills: list, domain: str,
                         project_match_result: dict, leetcode_result: dict,
                         certifications: list = None) -> dict:

    certifications = certifications or []
    weights = get_domain_weights(domain)

    skill_score, matched_skills, missing_skills = skill_match_score(resume_skills, domain)
    proj_score = project_quality_score(project_match_result)
    cgpa_score = min(cgpa, 10.0)
    leetcode_score = leetcode_result.get("score", 0.0)
    cert_score = certification_score(certifications, domain)

    final = (
        skill_score * weights["skills"] +
        proj_score * weights["projects"] +
        cgpa_score * weights["cgpa"] +
        leetcode_score * weights["leetcode"] +
        cert_score * weights["certifications"]
    )
    final = round(final, 2)

    return {
        "final_score": final,
        "breakdown": {
            "skill_match_score": skill_score,
            "project_quality_score": proj_score,
            "cgpa_score": cgpa_score,
            "leetcode_score": leetcode_score,
            "certification_score": cert_score,
        },
        "weights": weights,
        "matched_skills": matched_skills,
        "missing_skills": missing_skills,
        "qualifies": final >= 7.5,
    }