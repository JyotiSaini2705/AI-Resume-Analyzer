"""
ui.py
-----
Visual layer for the app -- a "diagnostic scanner" aesthetic: dark
charcoal panels, a signal-amber accent, monospace data readouts (scores,
percentages) contrasted against a clean sans display/body face. Kept
separate from app.py so the scoring logic stays easy to read.

Palette:
    Void (bg)        #0C1116
    Panel            #141B22
    Line             #26313B
    Signal Amber     #F2A93C  -- primary accent
    Verified Teal    #2FD9B5  -- qualifies / matched
    Alert Coral      #FF6B5E  -- gap / missing
    Text Bright      #EDF2F6
    Text Muted       #7C8A97

Type:
    Display -- Space Grotesk (headings, eyebrows)
    Body    -- Inter (descriptions, labels)
    Mono    -- IBM Plex Mono (scores, percentages, resume-line templates)
"""

import streamlit as st

TEAL = "#2FD9B5"
AMBER = "#F2A93C"
CORAL = "#FF6B5E"
MUTED = "#7C8A97"
BRIGHT = "#EDF2F6"
PANEL = "#141B22"
LINE = "#26313B"


def status_color(score: float) -> str:
    if score >= 7.5:
        return TEAL
    if score >= 5:
        return AMBER
    return CORAL


def inject_css():
    st.markdown("""
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Space+Grotesk:wght@500;600;700&family=Inter:wght@400;500;600&family=IBM+Plex+Mono:wght@500;600&display=swap');

    html, body, [class*="css"] { font-family: 'Inter', sans-serif; }

    [data-testid="stAppViewContainer"] { background: #0C1116; }
    [data-testid="stHeader"] { background: rgba(12,17,22,0); }
    .block-container { padding-top: 2.5rem; padding-left: 3rem; padding-right: 3rem; max-width: 1200px; }

    /* Eyebrow + hero title */
    .eyebrow {
        font-family: 'IBM Plex Mono', monospace;
        font-size: 0.72rem;
        letter-spacing: 0.18em;
        color: #F2A93C;
        text-transform: uppercase;
        margin-bottom: 0.4rem;
    }
    .hero-title {
        font-family: 'Space Grotesk', sans-serif;
        font-weight: 700;
        font-size: 2.1rem;
        color: #EDF2F6;
        margin: 0 0 0.3rem 0;
        line-height: 1.15;
    }
    .hero-sub {
        font-family: 'Inter', sans-serif;
        color: #7C8A97;
        font-size: 0.95rem;
        margin-bottom: 1.6rem;
    }

    /* Section labels */
    .section-label {
        font-family: 'IBM Plex Mono', monospace;
        font-size: 0.7rem;
        letter-spacing: 0.14em;
        color: #7C8A97;
        text-transform: uppercase;
        border-top: 1px solid #26313B;
        padding-top: 1.4rem;
        margin: 1.6rem 0 0.8rem 0;
    }

    /* Cards */
    .scan-card {
        background: #141B22;
        border: 1px solid #26313B;
        border-radius: 10px;
        padding: 1.1rem 1.3rem;
        margin-bottom: 0.7rem;
    }

    /* Native widget theming via stable data-testid hooks */
    [data-testid="stFileUploader"], [data-testid="stForm"] {
        background: #141B22;
        border: 1px solid #26313B;
        border-radius: 10px;
        padding: 1.2rem;
    }
    [data-testid="stExpander"] {
        background: #141B22;
        border: 1px solid #26313B;
        border-radius: 10px;
    }
    button[kind="primary"], button[kind="primaryFormSubmit"] {
        font-family: 'Space Grotesk', sans-serif !important;
        font-weight: 600 !important;
        letter-spacing: 0.02em;
    }
    div[data-baseweb="tag"] {
        background-color: #1C2530 !important;
        border: 1px solid #2FD9B5 !important;
    }

    /* Verdict badge */
    .verdict {
        font-family: 'IBM Plex Mono', monospace;
        font-size: 0.85rem;
        letter-spacing: 0.05em;
        text-align: center;
        padding: 0.3rem 0.9rem;
        border-radius: 999px;
        display: inline-block;
    }

    /* Metric readout tiles */
    .tile-label {
        font-family: 'IBM Plex Mono', monospace;
        font-size: 0.66rem;
        letter-spacing: 0.1em;
        color: #7C8A97;
        text-transform: uppercase;
        margin-bottom: 0.3rem;
    }
    .tile-value {
        font-family: 'IBM Plex Mono', monospace;
        font-size: 1.4rem;
        font-weight: 600;
    }
    .tile-bar-bg {
        background: #26313B;
        border-radius: 3px;
        height: 4px;
        margin-top: 0.5rem;
        overflow: hidden;
    }
    .tile-bar-fill {
        height: 100%;
        border-radius: 3px;
    }

    /* Skill pills */
    .pill {
        display: inline-block;
        font-family: 'IBM Plex Mono', monospace;
        font-size: 0.72rem;
        padding: 0.22rem 0.6rem;
        border-radius: 999px;
        margin: 0.15rem 0.3rem 0.15rem 0;
    }
    .pill-matched { background: rgba(47,217,181,0.12); color: #2FD9B5; border: 1px solid rgba(47,217,181,0.4); }
    .pill-missing { background: rgba(255,107,94,0.10); color: #FF6B5E; border: 1px solid rgba(255,107,94,0.35); }

    /* Project match badges */
    .match-badge {
        font-family: 'IBM Plex Mono', monospace;
        font-size: 0.68rem;
        padding: 0.15rem 0.5rem;
        border-radius: 5px;
        letter-spacing: 0.05em;
    }
    .badge-matched { background: rgba(47,217,181,0.12); color: #2FD9B5; }
    .badge-nomatch { background: rgba(255,107,94,0.10); color: #FF6B5E; }
    </style>
    """, unsafe_allow_html=True)


def hero(eyebrow: str, title: str, subtitle: str):
    st.markdown(f"""
    <div class="eyebrow">{eyebrow}</div>
    <div class="hero-title">{title}</div>
    <div class="hero-sub">{subtitle}</div>
    """, unsafe_allow_html=True)


def section_label(text: str):
    st.markdown(f'<div class="section-label">{text}</div>', unsafe_allow_html=True)


def score_gauge(score: float, max_score: float = 10.0):
    """Signature element: a radial 'diagnostic dial' readout for the final score."""
    color = status_color(score)
    pct = max(0, min(score / max_score, 1.0)) * 100
    st.markdown(f"""
    <div style="display:flex; justify-content:center; margin: 0.4rem 0 0.6rem 0;">
      <div style="
          width:176px; height:176px; border-radius:50%;
          background: conic-gradient({color} {pct}%, #26313B 0);
          display:flex; align-items:center; justify-content:center;
      ">
        <div style="
            width:138px; height:138px; border-radius:50%; background:#0C1116;
            display:flex; flex-direction:column; align-items:center; justify-content:center;
        ">
          <span style="font-family:'IBM Plex Mono',monospace; font-size:2.3rem; font-weight:600; color:{color};">{score:.2f}</span>
          <span style="font-family:'IBM Plex Mono',monospace; font-size:0.75rem; color:#7C8A97; letter-spacing:0.08em;">/ {max_score:.0f}.00</span>
        </div>
      </div>
    </div>
    """, unsafe_allow_html=True)


def verdict_badge(qualifies: bool):
    if qualifies:
        html = f'<span class="verdict" style="background:rgba(47,217,181,0.12); color:{TEAL}; border:1px solid rgba(47,217,181,0.4);">✓ READY — STRONG DOMAIN FIT</span>'
    else:
        html = f'<span class="verdict" style="background:rgba(255,107,94,0.10); color:{CORAL}; border:1px solid rgba(255,107,94,0.35);">⚠ NOT YET READY — GAPS FOUND</span>'
    st.markdown(f'<div style="text-align:center; margin-bottom:1.2rem;">{html}</div>', unsafe_allow_html=True)


def metric_tile(label: str, value: float, max_value: float = 10.0):
    color = status_color(value)
    pct = max(0, min(value / max_value, 1.0)) * 100
    st.markdown(f"""
    <div class="scan-card" style="text-align:center; padding:0.9rem 0.6rem;">
        <div class="tile-label">{label}</div>
        <div class="tile-value" style="color:{color};">{value:.1f}</div>
        <div class="tile-bar-bg"><div class="tile-bar-fill" style="width:{pct}%; background:{color};"></div></div>
    </div>
    """, unsafe_allow_html=True)


def skill_pills(skills: list, kind: str = "matched"):
    css_class = "pill-matched" if kind == "matched" else "pill-missing"
    if not skills:
        st.markdown(f'<span style="font-family:\'IBM Plex Mono\',monospace; font-size:0.8rem; color:{MUTED};">— none —</span>', unsafe_allow_html=True)
        return
    html = "".join(f'<span class="pill {css_class}">{s}</span>' for s in skills)
    st.markdown(html, unsafe_allow_html=True)


def project_match_card(resume_title: str, matched_repo, repo_url, similarity: float, score: float, level: str = None):
    color = status_color(score)
    level_badges = {
        "beginner": f'<span class="match-badge" style="background:rgba(242,169,60,0.12); color:{AMBER};">BEGINNER</span>',
        "medium": f'<span class="match-badge" style="background:rgba(242,169,60,0.18); color:{AMBER};">MEDIUM</span>',
        "advanced": f'<span class="match-badge" style="background:rgba(47,217,181,0.15); color:{TEAL};">ADVANCED</span>',
    }
    level_badge = level_badges.get(level, "")

    if matched_repo:
        badge = f'<span class="match-badge badge-matched">MATCHED · {similarity:.0%} SIMILARITY</span>'
        detail = f'<a href="{repo_url}" style="color:{MUTED}; font-family:\'IBM Plex Mono\',monospace; font-size:0.78rem;" target="_blank">↗ {matched_repo}</a>'
    else:
        badge = '<span class="match-badge badge-nomatch">NO MATCH FOUND</span>'
        detail = f'<span style="color:{MUTED}; font-family:\'IBM Plex Mono\',monospace; font-size:0.78rem;">baseline credit applied</span>'

    st.markdown(f"""
    <div class="scan-card">
        <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:0.4rem;">
            <span style="font-family:'Space Grotesk',sans-serif; font-weight:600; color:{BRIGHT}; font-size:0.95rem;">{resume_title}</span>
            <span style="font-family:'IBM Plex Mono',monospace; font-weight:600; color:{color}; font-size:1rem;">{score:.1f}</span>
        </div>
        <div style="display:flex; justify-content:space-between; align-items:center;">
            <span>{badge} {level_badge}</span>
            {detail}
        </div>
    </div>
    """, unsafe_allow_html=True)
