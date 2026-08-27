"""
app.py
------
AI-Based Resume Analysis and Job Recommendation System
Run with: streamlit run app.py

Flow: upload + auto-parse -> user reviews/corrects detected data ->
each resume-mentioned project is matched to a real GitHub repo and scored
individually -> final score computed from confirmed data.
"""

import streamlit as st
from resume_parser import parse_resume
from github_analyzer import match_resume_projects_to_github, has_advanced_project, set_github_token, has_github_token
from leetcode_analyzer import analyze_leetcode
from scorer import compute_final_score
from job_data import (
    get_domain_list, build_job_search_links,
    suggest_projects, suggest_advanced_project, get_skill_guidance, DOMAIN_SKILLS,
)
import ui

st.set_page_config(page_title="Readiness Scanner", page_icon="◈", layout="wide")
ui.inject_css()

ui.hero(
    "RESUME DIAGNOSTIC SCAN",
    "Readiness Scanner",
    "Upload your resume, pick a domain, and link GitHub + LeetCode — get a scored, evidence-checked readout.",
)

if "parsed" not in st.session_state:
    st.session_state.parsed = False

with st.form("input_form"):
    resume_file = st.file_uploader("Resume (PDF)", type=["pdf"])
    domain = st.selectbox("Target domain", get_domain_list())
    col1, col2 = st.columns(2)
    with col1:
        github_url = st.text_input("GitHub profile", placeholder="e.g. octocat")
    with col2:
        leetcode_url = st.text_input("LeetCode profile", placeholder="e.g. john_doe")
    with st.expander("⚙ Advanced: GitHub personal access token (optional)"):
        st.caption(
            "GitHub allows only 60 unauthenticated requests/hour, which is easy to "
            "exhaust while testing. Adding a personal access token raises this to "
            "5,000/hour. No scopes are needed since this only reads public data. "
            "[Create one here](https://github.com/settings/tokens) → "
            "Generate new token (classic) → no scopes checked → Generate."
        )
        github_token = st.text_input("Personal access token", type="password", placeholder="ghp_...")
    submitted = st.form_submit_button("▸ Run Scan", type="primary", use_container_width=True)

if submitted:
    set_github_token(github_token)
    if not resume_file:
        st.error("Please upload a resume PDF.")
        st.stop()

    with st.spinner("Parsing your resume..."):
        try:
            resume_data = parse_resume(resume_file)
        except RuntimeError as e:
            st.error(str(e))
            st.stop()

    with st.spinner("Matching your resume projects to GitHub..."):
        if github_url:
            project_match_result = match_resume_projects_to_github(
                github_url, resume_data["project_titles"]
            )
        else:
            project_match_result = {
                "matches": [], "overall_score": 0.0,
                "error": "No GitHub profile provided",
            }

    with st.spinner("Analyzing your LeetCode profile..."):
        leetcode_result = analyze_leetcode(leetcode_url) if leetcode_url else {
            "score": 0, "error": "No LeetCode profile provided", "valid": False
        }

    st.session_state.parsed = True
    st.session_state.resume_data = resume_data
    st.session_state.domain = domain
    st.session_state.project_match_result = project_match_result
    st.session_state.leetcode_result = leetcode_result

if st.session_state.parsed:
    resume_data = st.session_state.resume_data
    domain = st.session_state.domain
    project_match_result = st.session_state.project_match_result
    leetcode_result = st.session_state.leetcode_result

    ui.section_label("Review & Correct")
    st.caption("Automatic extraction can misread unusual resume formats — confirm before scoring.")

    all_possible_skills = sorted({s for skills in DOMAIN_SKILLS.values() for s in skills})

    with st.container():
        confirmed_cgpa = st.number_input(
            "CGPA (out of 10)", min_value=0.0, max_value=10.0,
            value=float(resume_data["cgpa"]), step=0.1,
        )
        confirmed_skills = st.multiselect(
            "Skills", options=all_possible_skills, default=resume_data["skills"],
        )
        confirmed_certifications = st.text_area(
            "Certifications (one per line)",
            value="\n".join(resume_data.get("certifications", [])),
            height=100,
            help="Detected from the resume's Certifications section. Add, remove, or fix lines as needed.",
        )
        confirmed_certifications = [c.strip() for c in confirmed_certifications.split("\n") if c.strip()]

    ui.section_label("Projects Matched Against GitHub")
    if project_match_result.get("error"):
        st.warning(f"GitHub: {project_match_result['error']}")
    elif not project_match_result["matches"]:
        st.info("No projects detected in the resume's PROJECTS section.")
    else:
        for m in project_match_result["matches"]:
            ui.project_match_card(
                m["resume_title"], m["matched_repo"], m.get("repo_url"),
                m["similarity"], m["score"], m.get("level"),
            )
        st.caption(f"Overall project score (benchmarked against 3 projects): **{project_match_result['overall_score']}/10**")

        if not has_advanced_project(project_match_result["matches"]):
            st.info(
                "None of your matched projects reached **advanced** level. "
                "Consider adding one to strengthen your profile:"
            )
            for idea in suggest_advanced_project(domain):
                st.write(f"- {idea}")

    ui.section_label("LeetCode")
    if leetcode_result.get("error"):
        st.warning(f"LeetCode: {leetcode_result['error']}")
    else:
        st.markdown(
            f"<span style=\"font-family:'IBM Plex Mono',monospace; color:#EDF2F6;\">"
            f"{leetcode_result.get('total_solved', 0)} problems solved</span>",
            unsafe_allow_html=True,
        )

    st.write("")
    if st.button("✓ Confirm & Calculate Score", type="primary", use_container_width=True):
        result = compute_final_score(
            cgpa=confirmed_cgpa,
            resume_skills=confirmed_skills,
            domain=domain,
            project_match_result=project_match_result,
            leetcode_result=leetcode_result,
            certifications=confirmed_certifications,
        )

        ui.section_label("Diagnostic Result")
        ui.score_gauge(result["final_score"])
        ui.verdict_badge(result["qualifies"])

        # Only show tiles for components that actually count toward this
        # domain's score (weight > 0) -- e.g. Cybersecurity de-emphasizes
        # LeetCode in favor of Certifications, so show that instead.
        tile_defs = [
            ("Skills", "skill_match_score", "skills"),
            ("Projects", "project_quality_score", "projects"),
            ("CGPA", "cgpa_score", "cgpa"),
            ("LeetCode", "leetcode_score", "leetcode"),
            ("Certifications", "certification_score", "certifications"),
        ]
        active_tiles = [(label, key) for label, key, wkey in tile_defs if result["weights"].get(wkey, 0) > 0]
        cols = st.columns(len(active_tiles))
        for col, (label, key) in zip(cols, active_tiles):
            with col:
                ui.metric_tile(label, result["breakdown"][key])

        weight_pct = {k: f"{v:.0%}" for k, v in result["weights"].items() if v > 0}
        st.caption(f"Weights for {domain}: " + " · ".join(f"{k.title()} {v}" for k, v in weight_pct.items()))

        ui.section_label("Skills Matched")
        ui.skill_pills(result["matched_skills"], kind="matched")

        if result["qualifies"]:
            ui.section_label("Recommended Jobs")
            links = build_job_search_links(domain)
            for site, link in links.items():
                st.markdown(f"- [{site}]({link})")
        else:
            ui.section_label("Skills To Add")
            ui.skill_pills(result["missing_skills"], kind="missing")

            if result["missing_skills"]:
                st.write("")
                for s in get_skill_guidance(result["missing_skills"]):
                    with st.expander(f"🔧 {s['skill'].title()}"):
                        st.write(f"**Tools/libraries to learn:** {', '.join(s['tools'])}")
                        st.write("**Resume line template:**")
                        st.code(s["resume_line"], language=None)

            ui.section_label("Suggested Projects To Build")
            for idea in suggest_projects(domain, result["missing_skills"]):
                st.write(f"- {idea}")