"""
app.py
------
LearnMate Lite — AI Career Path & Skill Gap Advisor
Streamlit entry point  (UI-upgraded version)
"""

import re

import pandas as pd
import streamlit as st

from utils.loaders import load_all
from utils.fit_score import get_top_roles
from utils.skill_gap import compute_skill_gap, get_readiness_label
from utils.roadmap import generate_roadmap, roadmap_as_text, adapt_roadmap
from utils.progress_tracker import (
    init_progress,
    load_progress,
    save_progress,
    sync_progress_with_roadmap,
    week_stats,
    overall_stats,
    SKILL_STATUSES,
)
from utils.granite_helper import get_granite_response, is_granite_available

# ── Page config ───────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="LearnMate — AI Career Readiness Platform",
    page_icon="🎓",
    layout="wide",
)

# ── Global CSS ────────────────────────────────────────────────────────────────
st.markdown(
    """
    <style>
    /* ══ Base typography ══ */
    html, body, [class*="css"] {
        font-family: "Segoe UI", system-ui, sans-serif;
        font-size: 15px;
        color: #1f2328;
    }

    /* ══ Section banner — coloured left-border strip ══ */
    .sec-banner {
        display: flex;
        align-items: center;
        gap: 14px;
        padding: 1.1rem 1.5rem;
        border-radius: 14px;
        margin-bottom: 1.4rem;
        border-left: 5px solid #2563eb;
    }
    .sec-banner-blue   { background:#eff6ff; border-color:#2563eb; }
    .sec-banner-purple { background:#f5f3ff; border-color:#7c3aed; }
    .sec-banner-green  { background:#f0fdf4; border-color:#059669; }
    .sec-banner-amber  { background:#fffbeb; border-color:#d97706; }
    .sec-banner-indigo { background:#eef2ff; border-color:#4f46e5; }
    .sec-banner-rose   { background:#fff1f2; border-color:#e11d48; }
    .sec-banner-icon { font-size: 1.7rem; line-height: 1; }
    .sec-banner-body {}
    .sec-banner-title {
        font-size: 1.15rem;
        font-weight: 800;
        color: #1e3a5f;
        line-height: 1.25;
        margin: 0 0 2px 0;
    }
    .sec-banner-sub {
        font-size: 0.88rem;
        color: #57606a;
        line-height: 1.5;
        margin: 0;
    }

    /* ══ Hero banner ══ */
    .hero-banner {
        background: linear-gradient(135deg, #1e3a5f 0%, #2563eb 100%);
        border-radius: 18px;
        padding: 2.8rem 3rem 2.4rem 3rem;
        margin-bottom: 2rem;
        color: #ffffff;
    }
    .hero-banner h1 {
        font-size: 2.8rem;
        font-weight: 800;
        margin: 0 0 0.4rem 0;
        letter-spacing: -0.8px;
        line-height: 1.1;
        color: #ffffff;
    }
    .hero-banner .subtitle {
        font-size: 1.2rem;
        font-weight: 500;
        opacity: 0.92;
        margin-bottom: 0.8rem;
        line-height: 1.4;
    }
    .hero-banner .desc {
        font-size: 1rem;
        opacity: 0.82;
        margin-bottom: 1.4rem;
        line-height: 1.65;
        max-width: 660px;
    }
    .role-pill {
        display: inline-block;
        background: rgba(255,255,255,0.18);
        border: 1px solid rgba(255,255,255,0.4);
        border-radius: 24px;
        padding: 5px 16px;
        font-size: 0.88rem;
        font-weight: 600;
        margin: 3px 5px 3px 0;
    }

    /* ══ Dashboard stat cards (top 3) ══ */
    .stat-card {
        background: #ffffff;
        border: 1.5px solid #e5e7eb;
        border-radius: 16px;
        padding: 1.4rem 1.5rem 1.3rem;
        text-align: center;
        height: 100%;
        position: relative;
        overflow: hidden;
    }
    .stat-card::before {
        content: "";
        position: absolute;
        top: 0; left: 0; right: 0;
        height: 4px;
        background: #2563eb;
        border-radius: 16px 16px 0 0;
    }
    .stat-card.green::before  { background: #059669; }
    .stat-card.purple::before { background: #7c3aed; }
    .stat-card .sc-label {
        font-size: 0.75rem;
        font-weight: 700;
        text-transform: uppercase;
        letter-spacing: 1.1px;
        color: #6b7280;
        margin-bottom: 0.45rem;
    }
    .stat-card .sc-value {
        font-size: 1.6rem;
        font-weight: 800;
        color: #1e3a5f;
        line-height: 1.2;
        margin-bottom: 0.25rem;
    }
    .stat-card .sc-sub {
        font-size: 0.83rem;
        color: #6b7280;
        line-height: 1.4;
    }

    /* ══ Role match cards ══ */
    .role-card {
        background: #ffffff;
        border: 1.5px solid #e5e7eb;
        border-radius: 16px;
        padding: 1.4rem 1.4rem 1.2rem;
        height: 100%;
    }
    .role-card.best {
        border-color: #2563eb;
        border-width: 2.5px;
        background: #eff6ff;
    }
    .role-card .role-name {
        font-size: 1.05rem;
        font-weight: 700;
        color: #1e3a5f;
        margin: 0.35rem 0 0.3rem;
        line-height: 1.3;
    }
    .role-card .role-score {
        font-size: 2.2rem;
        font-weight: 800;
        color: #2563eb;
        line-height: 1;
        margin-bottom: 0.5rem;
    }
    .role-card .role-desc {
        font-size: 0.84rem;
        color: #57606a;
        line-height: 1.6;
    }

    /* ══ Category badges ══ */
    .cat-badge {
        display: inline-block;
        border-radius: 20px;
        padding: 3px 11px;
        font-size: 0.7rem;
        font-weight: 700;
        letter-spacing: 0.4px;
    }
    .cat-data    { background:#ede9fe; color:#5b21b6; }
    .cat-software{ background:#dbeafe; color:#1e40af; }
    .cat-cloud   { background:#d1fae5; color:#065f46; }
    .cat-product { background:#fef3c7; color:#92400e; }
    .cat-default { background:#f3f4f6; color:#374151; }

    /* ══ Selected role box ══ */
    .selected-role-box {
        background: #eff6ff;
        border-left: 5px solid #2563eb;
        border-radius: 0 14px 14px 0;
        padding: 1.3rem 1.7rem 1.2rem;
        margin-bottom: 1rem;
    }
    .selected-role-box .sr-label {
        font-size: 0.73rem;
        font-weight: 700;
        text-transform: uppercase;
        letter-spacing: 1px;
        color: #2563eb;
        margin-bottom: 0.3rem;
    }
    .selected-role-box .sr-name {
        font-size: 1.5rem;
        font-weight: 800;
        color: #1e3a5f;
        margin-bottom: 0.3rem;
        line-height: 1.2;
    }
    .selected-role-box .sr-sub {
        font-size: 0.9rem;
        color: #4b5563;
        line-height: 1.5;
    }

    /* ══ Role description box ══ */
    .role-desc-box {
        background: #f8faff;
        border: 1.5px solid #dbeafe;
        border-radius: 12px;
        padding: 1.1rem 1.4rem;
        font-size: 0.95rem;
        color: #374151;
        line-height: 1.75;
    }

    /* ══ Skill tags ══ */
    .skill-tag-green {
        display: inline-block;
        background: #dcfce7;
        color: #166534;
        border: 1px solid #bbf7d0;
        border-radius: 24px;
        padding: 4px 14px;
        font-size: 0.86rem;
        font-weight: 600;
        margin: 3px 4px;
        line-height: 1.5;
    }
    .skill-tag-red {
        display: inline-block;
        background: #fff7ed;
        color: #9a3412;
        border: 1px solid #fed7aa;
        border-radius: 24px;
        padding: 4px 14px;
        font-size: 0.86rem;
        font-weight: 600;
        margin: 3px 4px;
        line-height: 1.5;
    }
    .skill-section-box {
        background: #f9fafb;
        border: 1.5px solid #e5e7eb;
        border-radius: 14px;
        padding: 1.2rem 1.3rem;
        min-height: 90px;
    }
    .skill-box-title {
        font-size: 0.9rem;
        font-weight: 700;
        margin-bottom: 10px;
        line-height: 1.4;
    }

    /* ══ Callout box ══ */
    .callout-box {
        background: #fffbeb;
        border: 1.5px solid #fde68a;
        border-left: 5px solid #f59e0b;
        border-radius: 0 12px 12px 0;
        padding: 0.9rem 1.4rem;
        margin-bottom: 1.2rem;
        font-size: 0.95rem;
        color: #78350f;
        line-height: 1.65;
    }

    /* ══ Roadmap topic row ══ */
    .topic-row {
        display: flex;
        align-items: flex-start;
        gap: 10px;
        background: #ffffff;
        border: 1px solid #e5e7eb;
        border-radius: 10px;
        padding: 0.65rem 1rem;
        margin-bottom: 0.45rem;
        font-size: 0.93rem;
        color: #374151;
        line-height: 1.5;
    }
    .topic-row.catchup {
        background: #fffbeb;
        border-color: #fde68a;
        color: #78350f;
    }
    .topic-dot { font-size: 0.85rem; margin-top: 2px; flex-shrink: 0; }

    /* ══ Progress tracker summary cards ══ */
    .pt-summary-card {
        background: #f0fdf4;
        border: 1.5px solid #bbf7d0;
        border-radius: 16px;
        padding: 1.3rem 1.2rem 1.1rem;
        text-align: center;
        height: 100%;
    }
    .pt-summary-card .pt-label {
        font-size: 0.73rem;
        font-weight: 700;
        text-transform: uppercase;
        letter-spacing: 1px;
        color: #166534;
        margin-bottom: 0.4rem;
    }
    .pt-summary-card .pt-value {
        font-size: 1.75rem;
        font-weight: 800;
        color: #14532d;
        line-height: 1.15;
        margin-bottom: 0.15rem;
    }
    .pt-summary-card .pt-sub {
        font-size: 0.82rem;
        color: #166534;
        opacity: 0.85;
        line-height: 1.4;
    }
    .pt-status-pill {
        display: inline-block;
        border-radius: 20px;
        padding: 3px 12px;
        font-size: 0.76rem;
        font-weight: 700;
        letter-spacing: 0.3px;
    }
    .pt-status-ns  { background:#f3f4f6; color:#6b7280; }
    .pt-status-ip  { background:#fefce8; color:#854d0e; border:1px solid #fde68a; }
    .pt-status-done{ background:#dcfce7; color:#166534; border:1px solid #bbf7d0; }
    .pt-readiness-card {
        background: #eff6ff;
        border: 1.5px solid #bfdbfe;
        border-radius: 14px;
        padding: 1.2rem 1.5rem;
    }
    .pt-readiness-item {
        font-size: 0.88rem;
        color: #1e40af;
        line-height: 1.7;
        padding: 3px 0;
    }

    /* ══ Resource & project cards ══ */
    .res-card {
        background: #f8faff;
        border: 1.5px solid #dbeafe;
        border-radius: 14px;
        padding: 1.4rem 1.5rem;
    }
    .proj-card {
        background: #fafafa;
        border: 1.5px solid #e5e7eb;
        border-radius: 14px;
        padding: 1.4rem 1.5rem;
    }
    .res-item {
        display: flex;
        align-items: flex-start;
        gap: 10px;
        padding: 0.65rem 0;
        border-bottom: 1px solid #e5e7eb;
        font-size: 0.92rem;
        line-height: 1.5;
    }
    .res-item:last-child { border-bottom: none; }
    .res-dot { color: #2563eb; font-weight: 800; margin-top: 2px; flex-shrink: 0; }
    .tool-chip {
        display: inline-block;
        background: #f3f4f6;
        border: 1px solid #d1d5db;
        border-radius: 8px;
        padding: 4px 12px;
        font-size: 0.84rem;
        color: #374151;
        font-weight: 500;
        margin: 3px 4px 3px 0;
    }

    /* ══ Sub-section heading inside a section ══ */
    .sub-heading {
        font-size: 0.95rem;
        font-weight: 700;
        color: #1e3a5f;
        margin: 1.1rem 0 0.6rem 0;
        padding-bottom: 4px;
        border-bottom: 2px solid #e5e7eb;
    }

    /* ══ Footer ══ */
    .footer {
        text-align: center;
        color: #9ca3af;
        font-size: 0.85rem;
        padding: 2rem 0 1rem 0;
        border-top: 1px solid #e5e7eb;
        margin-top: 2.5rem;
        line-height: 1.7;
    }

    /* ══ Sidebar ══ */
    section[data-testid="stSidebar"] {
        background: #f8faff;
    }
    section[data-testid="stSidebar"] .stTextInput label,
    section[data-testid="stSidebar"] .stTextArea label,
    section[data-testid="stSidebar"] .stSlider label,
    section[data-testid="stSidebar"] .stSelectbox label,
    section[data-testid="stSidebar"] .stMultiSelect label {
        font-size: 0.88rem !important;
        font-weight: 700 !important;
        color: #374151 !important;
    }
    section[data-testid="stSidebar"] .stTextInput,
    section[data-testid="stSidebar"] .stTextArea,
    section[data-testid="stSidebar"] .stSlider,
    section[data-testid="stSidebar"] .stSelectbox,
    section[data-testid="stSidebar"] .stMultiSelect {
        margin-bottom: 0.4rem;
    }
    /* ══ Streamlit metric value sizing ══ */
    [data-testid="stMetricValue"] {
        font-size: 1.55rem !important;
        font-weight: 800 !important;
    }
    [data-testid="stMetricLabel"] {
        font-size: 0.82rem !important;
        font-weight: 600 !important;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

# ── Load all data once (cached) ───────────────────────────────────────────────
@st.cache_data(show_spinner=False)
def load_data():
    return load_all()


data = load_data()

# ── Sidebar dropdown options ─────────────────────────────────────────────────
_BRANCH_OPTIONS = [
    "Select your branch…",
    "Computer Science / IT Engineering",
    "Electronics & Communication Engineering",
    "Mechanical Engineering",
    "Civil Engineering",
    "Electrical Engineering",
    "Information Technology",
    "Data Science / AI & ML",
    "Commerce / Business Administration (BBA/MBA)",
    "Arts / Humanities",
    "Science (Physics / Chemistry / Maths)",
    "Other (type below)",
]

_INTEREST_OPTIONS = [
    "Working with data and numbers",
    "Building websites and apps",
    "Artificial intelligence and machine learning",
    "Cloud computing and infrastructure",
    "Cybersecurity and ethical hacking",
    "Business analysis and strategy",
    "Product management and design",
    "Automation and scripting",
    "Software testing and quality",
    "Data visualisation and dashboards",
    "Backend / server-side programming",
    "Other (type below)",
]

_SKILL_OPTIONS = [
    "Python",
    "SQL",
    "Excel",
    "HTML",
    "CSS",
    "JavaScript",
    "React",
    "Node.js",
    "Java",
    "C / C++",
    "Docker",
    "Git",
    "Power BI / Tableau",
    "Machine Learning (scikit-learn)",
    "TensorFlow / PyTorch",
    "Linux / Shell Scripting",
    "AWS / Azure / GCP",
    "Postman / API Testing",
    "JIRA",
    "Agile / Scrum",
    "Other (type below)",
]

_GOAL_OPTIONS = [
    "Select a goal…",
    "Get a Data Analyst internship",
    "Get a Data Scientist internship",
    "Become an AI / ML Engineer",
    "Get a Frontend Developer job",
    "Get a Backend Developer job",
    "Become a Full Stack Developer",
    "Get a DevOps / Cloud Engineer role",
    "Work in Cybersecurity",
    "Become a Business Analyst",
    "Become a Product Manager",
    "Get a QA / Test Engineer role",
    "Switch careers into tech",
    "Build portfolio projects for placement",
    "Learn programming from scratch",
    "Other (type below)",
]


def _parse_list(raw: object) -> list[str]:
    if isinstance(raw, list):
        return [item.strip() for item in raw if item.strip()]
    if not raw:
        return []
    parts = [item.strip() for item in str(raw).split(",") if item.strip()]
    return parts


def _safe_int(text: object, default: int) -> int:
    if isinstance(text, (int, float)):
        return int(text)
    if isinstance(text, str):
        match = re.search(r"(\d+)", text)
        if match:
            return int(match.group(1))
    return default


def _duration_from_text(text: object) -> int:
    value = _safe_int(text, 60)
    if value in (30, 60, 90):
        return value
    if value <= 45:
        return 30
    if value <= 75:
        return 60
    return 90


def _build_pathway_reason(pathway_result: dict, gap: dict, profile: dict) -> dict:
    strengths = ", ".join(gap.get("matched_skills", [])[:3]) or "foundational basics"
    focus = ", ".join(gap.get("missing_skills", [])[:3]) or "hands-on practice"
    reason = (
        f"This pathway fits your interest in {', '.join(profile.get('interests', [])[:2]) or 'your chosen domain'} "
        f"and your current strengths in {strengths}."
    )
    return {
        "reason": reason,
        "strengths": strengths,
        "focus": focus,
    }


def _mentor_summary_text(profile: dict, pathway: dict, gap: dict) -> str:
    if is_granite_available():
        prompt = (
            f"Act as a warm AI learning mentor. Briefly explain why the {pathway['role']} pathway is a good fit "
            f"for a learner with interests in {', '.join(profile.get('interests', [])[:3]) or 'their domain'}, "
            f"current skills {', '.join(profile.get('skills', [])[:3]) or 'in progress'}, and goal '{profile.get('goal', 'growth')}'. "
            f"Keep it concise and motivating."
        )
        try:
            return get_granite_response(prompt)
        except Exception:
            pass
    return (
        f"Your best next step is to lean into {pathway['role']} with a steady rhythm of practice. "
        f"You already have a strong base in {', '.join(gap.get('matched_skills', [])[:3]) or 'core basics'} and should focus on {', '.join(gap.get('missing_skills', [])[:3]) or 'practical projects'} first."
    )


def _mentor_update_text(profile: dict, roadmap: dict, pt: dict, gap: dict) -> str:
    if is_granite_available():
        prompt = (
            f"Act as an encouraging AI mentor. Explain briefly why the roadmap changed for a learner with "
            f"{profile.get('hours_per_week', 8)} study hours per week, duration {profile.get('duration', 60)} days, "
            f"and progress {overall_stats(pt)['overall_pct']}% complete. Mention the most important adjustment in one short paragraph."
        )
        try:
            return get_granite_response(prompt)
        except Exception:
            pass
    return (
        f"The plan was refreshed because your current pacing and remaining tasks suggest a lighter weekly load. "
        f"You still have the core focus areas of {', '.join(gap.get('missing_skills', [])[:3]) or 'your next milestones'} to work through."
    )


def _multiselect_with_other(
    label: str,
    options: list,
    key_prefix: str,
    help_text: str = "",
) -> str:
    """
    Render a multiselect for choices + a text_input when 'Other' is selected.
    Returns a comma-joined string of the final selections.
    """
    chosen = st.multiselect(
        label,
        options=options,
        default=[],
        help=help_text,
        key=f"{key_prefix}_ms",
    )
    result_items = [c for c in chosen if c != "Other (type below)"]
    if "Other (type below)" in chosen:
        custom = st.text_input(
            f"Your custom {label.lower()} (comma-separated):",
            placeholder="Type here…",
            key=f"{key_prefix}_other",
        )
        if custom.strip():
            result_items += [x.strip() for x in custom.split(",") if x.strip()]
    return ", ".join(result_items)


def _selectbox_with_other(
    label: str,
    options: list,
    key_prefix: str,
    placeholder: str = "",
    help_text: str = "",
) -> str:
    """
    Render a selectbox + optional text_input when 'Other (type below)' is picked.
    Returns the final string value.
    """
    chosen = st.selectbox(
        label,
        options=options,
        index=0,
        help=help_text,
        key=f"{key_prefix}_sb",
    )
    if chosen in ("Other (type below)", "Select your branch…", "Select a goal…"):
        custom = st.text_input(
            f"Type your {label.lower()}:",
            placeholder=placeholder,
            key=f"{key_prefix}_other",
        )
        return custom.strip()
    return chosen or ""


# ── Sidebar — mentor workspace ───────────────────────────────────────────────
with st.sidebar:
    st.markdown(
        """
        <div style="display:flex;align-items:center;gap:12px;margin-bottom:6px;padding:4px 0;">
            <span style="font-size:2.4rem;line-height:1;">🎓</span>
            <div>
                <div style="font-size:1.25rem;font-weight:800;color:#1e3a5f;line-height:1.2;">LearnMate Lite</div>
                <div style="font-size:0.82rem;color:#6b7280;font-weight:500;margin-top:1px;">AI Learning Coach</div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    st.divider()
    st.markdown(
        "<p style='font-size:1.0rem;font-weight:700;color:#1e3a5f;margin-bottom:6px;'>🧭 How the experience works</p>"
        "<p style='font-size:0.82rem;color:#6b7280;line-height:1.45;'>The AI mentor starts the conversation, turns your answers into a profile, then generates a personalised pathway and roadmap.</p>",
        unsafe_allow_html=True,
    )
    if st.button("Reset mentor chat", use_container_width=True):
        for key in ["mentor_profile", "mentor_messages", "mentor_step", "profile_ready", "plan_generated"]:
            st.session_state.pop(key, None)
        st.rerun()

# ── Mentor chat flow ────────────────────────────────────────────────────────
MENTOR_QUESTIONS = [
    ("domain", "What domain or topic interests you most right now?"),
    ("skills", "What current skills do you already have?"),
    ("goal", "What goal do you want this learning plan to help you reach?"),
    ("hours_per_week", "How many hours can you study each week?"),
    ("duration", "How long do you want to learn for? Choose 30, 60 or 90 days."),
    ("learning_style", "How do you like to learn? (optional: hands-on, visual, structured)"),
]


def _reset_mentor_state() -> None:
    st.session_state["mentor_profile"] = {
        "name": "Learner",
        "domain": "",
        "interests": [],
        "skills": [],
        "goal": "",
        "hours_per_week": 8,
        "duration": 60,
        "learning_style": "",
    }
    st.session_state["mentor_messages"] = [
        {
            "role": "assistant",
            "content": "Hi! I’m your AI learning mentor. I’ll ask a few questions so I can shape a personalised pathway for you.",
        }
    ]
    st.session_state["mentor_step"] = 0
    st.session_state["profile_ready"] = False
    st.session_state["plan_generated"] = False


if "mentor_profile" not in st.session_state:
    _reset_mentor_state()

profile = st.session_state["mentor_profile"]

st.markdown(
    """
    <div class="hero-banner">
        <h1>🎓 LearnMate</h1>
        <div class="subtitle">AI Learning Coach for Personalised Course Pathways</div>
        <div class="desc">
            Start with a short chat, turn your answers into a learner profile, and receive a pathway recommendation,
            a roadmap, and adaptive guidance as your progress changes.
        </div>
        <div>
            <span class="role-pill">🧠 AI Mentor Chat</span>
            <span class="role-pill">🛣️ Recommended Pathways</span>
            <span class="role-pill">📈 Adaptive Roadmaps</span>
        </div>
    </div>
    """,
    unsafe_allow_html=True,
)

st.markdown(
    "<div class='sec-banner sec-banner-blue'>"
    "<div class='sec-banner-icon'>💬</div>"
    "<div class='sec-banner-body'>"
    "<p class='sec-banner-title'>1 · AI Mentor Chat</p>"
    "<p class='sec-banner-sub'>Tell your mentor about your interests, skills, and learning goals, then refine the profile before generating your plan.</p>"
    "</div></div>",
    unsafe_allow_html=True,
)

if not st.session_state.get("profile_ready", False):
    for message in st.session_state["mentor_messages"]:
        with st.chat_message(message["role"]):
            st.write(message["content"])

    current_question = MENTOR_QUESTIONS[st.session_state["mentor_step"]][1]
    st.caption(f"Mentor: {current_question}")

    user_reply = st.chat_input("Reply to your mentor")
    if user_reply is not None and user_reply.strip():
        field_key, _ = MENTOR_QUESTIONS[st.session_state["mentor_step"]]
        reply_text = user_reply.strip()
        st.session_state["mentor_messages"].append({"role": "user", "content": reply_text})

        if field_key == "domain":
            profile["domain"] = reply_text
            profile["interests"] = _parse_list(reply_text)
        elif field_key == "skills":
            profile["skills"] = _parse_list(reply_text)
        elif field_key == "goal":
            profile["goal"] = reply_text
        elif field_key == "hours_per_week":
            profile["hours_per_week"] = _safe_int(reply_text, 8)
        elif field_key == "duration":
            profile["duration"] = _duration_from_text(reply_text)
        elif field_key == "learning_style":
            profile["learning_style"] = reply_text

        st.session_state["mentor_step"] += 1
        if st.session_state["mentor_step"] >= len(MENTOR_QUESTIONS):
            profile["name"] = profile.get("name", "Learner")
            st.session_state["profile_ready"] = True
            st.session_state["plan_generated"] = True
            st.session_state["mentor_messages"].append(
                {
                    "role": "assistant",
                    "content": "Perfect — I’ve captured your profile. I’m preparing your recommended pathway and roadmap now.",
                }
            )
        else:
            next_question = MENTOR_QUESTIONS[st.session_state["mentor_step"]][1]
            st.session_state["mentor_messages"].append({"role": "assistant", "content": next_question})
        st.rerun()

    st.stop()

# ── Parse comma-separated inputs ─────────────────────────────────────────────
def parse_csv(raw: str) -> list[str]:
    return _parse_list(raw)


student_skills = parse_csv(profile.get("skills", []))
student_interests = parse_csv(profile.get("interests", []))

if not profile.get("goal", "").strip():
    st.warning("Please complete the mentor chat so I can generate your plan.", icon="⚠️")
    st.stop()

# ── Compute results ───────────────────────────────────────────────────────────
pathway_candidates = get_top_roles(
    student_skills,
    student_interests,
    profile["goal"],
    top_n=4,
    roles_data=data["roles"],
)
selected_role = pathway_candidates[0]["role"]
if "selected_pathway" in st.session_state:
    selected_role = st.session_state["selected_pathway"]

# Build richer pathway reasoning
pathway_details = []
for candidate in pathway_candidates:
    role_gap = compute_skill_gap(candidate["role"], student_skills, roles_data=data["roles"])
    pathway_details.append(
        {
            "role": candidate["role"],
            "score": candidate["score"],
            "description": candidate["description"],
            "reason": _build_pathway_reason(candidate, role_gap, profile)["reason"],
            "strengths": _build_pathway_reason(candidate, role_gap, profile)["strengths"],
            "focus": _build_pathway_reason(candidate, role_gap, profile)["focus"],
            "gap": role_gap,
        }
    )

best_pathway = pathway_details[0]
selected_pathway = next((item for item in pathway_details if item["role"] == selected_role), best_pathway)
selected_role = selected_pathway["role"]
st.session_state["selected_pathway"] = selected_role

gap = compute_skill_gap(selected_role, student_skills, roles_data=data["roles"])
roadmap = generate_roadmap(
    selected_role,
    profile["duration"],
    missing_skills=gap["missing_skills"],
    roadmaps_data=data["roadmaps"],
)
rm_text = roadmap_as_text(roadmap)
roadmap_reason = roadmap.get("adaptation_reason", "Your plan is tailored to your current profile and pace.")

name = profile.get("name", "Learner")
background = profile.get("domain", "")
goal = profile.get("goal", "")
duration = profile.get("duration", 60)
hours_per_week = profile.get("hours_per_week", 8)
hours_per_day = round(hours_per_week / 7, 1)

# ── Page hero header (post-generation) ───────────────────────────────────────
st.markdown(
    f"""
    <div class="hero-banner" style="padding:2rem 2.8rem;">
        <div style="font-size:0.78rem;font-weight:700;opacity:0.7;letter-spacing:1.4px;text-transform:uppercase;margin-bottom:5px;">AI Career Plan for</div>
        <h1 style="font-size:2.4rem;margin:0 0 0.35rem 0;letter-spacing:-0.5px;">{name}</h1>
        <div style="font-size:0.95rem;opacity:0.85;line-height:1.65;">
            {background or "—"} &nbsp;·&nbsp; {goal} &nbsp;·&nbsp; {hours_per_week} hrs/week &nbsp;·&nbsp; {duration}-day plan
        </div>
    </div>
    """,
    unsafe_allow_html=True,
)

# ── Editable learner profile card ──────────────────────────────────────────
with st.expander("✏️ Edit learner profile", expanded=False):
    with st.form("profile_editor"):
        name_input = st.text_input("Name", value=name)
        domain_input = st.text_input("Interest / domain", value=background)
        skills_input = st.text_area("Skills", value=", ".join(student_skills))
        goal_input = st.text_input("Goal", value=goal)
        hours_input = st.number_input("Study hours per week", min_value=1, max_value=40, value=int(hours_per_week))
        duration_input = st.selectbox("Duration (days)", [30, 60, 90], index=[30, 60, 90].index(int(duration)))
        style_input = st.text_input("Learning style", value=profile.get("learning_style", ""))
        submitted = st.form_submit_button("Update profile")
        if submitted:
            profile["name"] = name_input.strip() or "Learner"
            profile["domain"] = domain_input.strip()
            profile["interests"] = _parse_list(domain_input)
            profile["skills"] = _parse_list(skills_input)
            profile["goal"] = goal_input.strip()
            profile["hours_per_week"] = int(hours_input)
            profile["duration"] = int(duration_input)
            profile["learning_style"] = style_input.strip()
            st.session_state["mentor_profile"] = profile
            st.session_state["profile_ready"] = True
            st.rerun()

# ── Dashboard stat cards ──────────────────────────────────────────────────────
best_score = selected_pathway["score"]
readiness_label_top = get_readiness_label(gap["readiness_pct"])

sc1, sc2, sc3 = st.columns(3)
with sc1:
    st.markdown(
        f"<div class='stat-card'>"
        f"<div class='sc-label'>Recommended Pathway</div>"
        f"<div class='sc-value'>{selected_role}</div>"
        f"<div class='sc-sub'>Fit score: {best_score} / 100</div>"
        f"</div>",
        unsafe_allow_html=True,
    )
with sc2:
    st.markdown(
        f"<div class='stat-card green'>"
        f"<div class='sc-label'>Readiness Score</div>"
        f"<div class='sc-value'>{gap['readiness_pct']} %</div>"
        f"<div class='sc-sub'>Level: {readiness_label_top}</div>"
        f"</div>",
        unsafe_allow_html=True,
    )
with sc3:
    st.markdown(
        f"<div class='stat-card purple'>"
        f"<div class='sc-label'>Roadmap Scope</div>"
        f"<div class='sc-value'>{duration} Days</div>"
        f"<div class='sc-sub'>{roadmap['num_weeks']} weeks · {hours_per_week} hrs/week</div>"
        f"</div>",
        unsafe_allow_html=True,
    )

st.markdown("<br>", unsafe_allow_html=True)


# ════════════════════════════════════════════════════════════════════════════
# SECTION 1 — Recommended Learning Pathways
# ════════════════════════════════════════════════════════════════════════════
st.markdown(
    "<div class='sec-banner sec-banner-blue'>"
    "<div class='sec-banner-icon'>🛣️</div>"
    "<div class='sec-banner-body'>"
    "<p class='sec-banner-title'>2 · Recommended Learning Pathways</p>"
    "<p class='sec-banner-sub'>Your mentor has ranked the best learning pathways based on your interests, skills, and goals.</p>"
    "</div></div>",
    unsafe_allow_html=True,
)

_CAT_CSS = {
    "Data & Analytics":       "cat-data",
    "Software & Development": "cat-software",
    "Cloud & Infrastructure": "cat-cloud",
    "Product & Business":     "cat-product",
}

selected_pathway_name = st.selectbox(
    "Choose a pathway to explore",
    options=[item["role"] for item in pathway_details],
    index=[item["role"] for item in pathway_details].index(selected_role),
)
selected_pathway = next((item for item in pathway_details if item["role"] == selected_pathway_name), pathway_details[0])
st.session_state["selected_pathway"] = selected_pathway["role"]

selected_role = selected_pathway["role"]
gap = compute_skill_gap(selected_role, student_skills, roles_data=data["roles"])
roadmap = generate_roadmap(
    selected_role,
    profile["duration"],
    missing_skills=gap["missing_skills"],
    roadmaps_data=data["roadmaps"],
)
roadmap_reason = roadmap.get("adaptation_reason", "Your plan is tailored to your current profile and pace.")

for item in pathway_details:
    role_entry = data["roles"].get(item["role"], {})
    category = role_entry.get("category", "")
    cat_css = _CAT_CSS.get(category, "cat-default")
    card_class = "role-card best" if item["role"] == selected_pathway["role"] else "role-card"
    st.markdown(
        f"<div class='{card_class}'>"
        f"<span class='cat-badge {cat_css}'>{category}</span>"
        f"<div class='role-name'>🎯 {item['role']}</div>"
        f"<div class='role-score'>{item['score']}<span style='font-size:0.9rem;font-weight:500;color:#6b7280;'> / 100</span></div>"
        f"<div class='role-desc'><strong>Why this pathway:</strong> {item['reason']}</div>"
        f"<div class='role-desc' style='margin-top:0.55rem;'><strong>Strengths to build on:</strong> {item['strengths']}</div>"
        f"<div class='role-desc' style='margin-top:0.55rem;'><strong>Focus areas:</strong> {item['focus']}</div>"
        f"</div>",
        unsafe_allow_html=True,
    )
    if item["role"] == selected_pathway["role"]:
        st.caption("This is your currently selected pathway for roadmap generation.")
        st.progress(item["score"] / 100)
        with st.expander("View detailed pathway summary"):
            st.markdown(
                f"**Why this pathway is recommended:** {item['reason']}\n\n"
                f"**Your strengths:** {item['strengths']}\n\n"
                f"**Best focus areas:** {item['focus']}"
            )

st.divider()


# ════════════════════════════════════════════════════════════════════════════
# SECTION 2 — Skill Gap Analysis
# ════════════════════════════════════════════════════════════════════════════
st.markdown(
    "<div class='sec-banner sec-banner-green'>"
    "<div class='sec-banner-icon'>🔍</div>"
    "<div class='sec-banner-body'>"
    "<p class='sec-banner-title'>3 · Skill Gap Analysis</p>"
    "<p class='sec-banner-sub'>See exactly where you stand and which skills to focus on next.</p>"
    "</div></div>",
    unsafe_allow_html=True,
)

readiness_label = get_readiness_label(gap["readiness_pct"])

col_a, col_b, col_c = st.columns(3)
col_a.metric("Readiness Score", f"{gap['readiness_pct']} %", help="Matched skills ÷ total required skills")
col_b.metric("Level", readiness_label)
col_c.metric("Skills to Learn", len(gap["missing_skills"]))

st.progress(gap["readiness_pct"] / 100, text=f"Readiness: {gap['readiness_pct']} %  —  {readiness_label}")
st.markdown("<br>", unsafe_allow_html=True)

col_left, col_right = st.columns(2)

with col_left:
    matched_tags = "".join(
        f"<span class='skill-tag-green'>✔ {s}</span>"
        for s in gap["matched_skills"]
    ) or "<span style='color:#9ca3af;font-size:0.83rem;'>None matched yet — that's okay!</span>"
    st.markdown(
        f"<div class='skill-section-box'>"
        f"<div class='skill-box-title' style='color:#166534;'>✅ Skills You Already Have</div>"
        f"{matched_tags}"
        f"</div>",
        unsafe_allow_html=True,
    )

with col_right:
    if gap["missing_skills"]:
        missing_tags = "".join(
            f"<span class='skill-tag-red'>📌 {s}</span>"
            for s in gap["missing_skills"]
        )
        st.markdown(
            f"<div class='skill-section-box'>"
            f"<div class='skill-box-title' style='color:#9a3412;'>📌 Skills to Learn</div>"
            f"{missing_tags}"
            f"</div>",
            unsafe_allow_html=True,
        )
    else:
        st.balloons()
        st.success("🎉 You already have all the required skills for this role!", icon="✅")

st.divider()


# ════════════════════════════════════════════════════════════════════════════
# SECTION 4 — Personalised Roadmap
# ════════════════════════════════════════════════════════════════════════════
st.markdown(
    "<div class='sec-banner sec-banner-amber'>"
    "<div class='sec-banner-icon'>🗺️</div>"
    "<div class='sec-banner-body'>"
    f"<p class='sec-banner-title'>4 · Your Personalised Roadmap</p>"
    f"<p class='sec-banner-sub'><strong>{duration}-day plan</strong> &nbsp;·&nbsp; Theme: <em>{roadmap['theme']}</em> &nbsp;·&nbsp; {roadmap['num_weeks']} weeks &nbsp;·&nbsp; ~{hours_per_day} hr/day</p>"
    "</div></div>",
    unsafe_allow_html=True,
)

# Suggested focus callout
first_week = next((w for w in roadmap["weeks"] if w["topics"]), None)
if first_week:
    focus_topic = first_week["topics"][0]
    st.markdown(
        f"<div class='callout-box'>💡 <strong>Suggested Focus This Week:</strong> {focus_topic}</div>",
        unsafe_allow_html=True,
    )

# ── Adaptive roadmap controls ───────────────────────────────────────────────
with st.container():
    col_a, col_b = st.columns([2, 1])
    with col_a:
        st.caption("Adjust the plan when your study hours, duration, or progress changes.")
    with col_b:
        if st.button("🔄 Update My Plan", use_container_width=True):
            _prog_key = f"pt_record_{name}_{selected_role}_{duration}"
            existing = load_progress(name, selected_role, duration) or init_progress(
                name=name,
                role=selected_role,
                duration=duration,
                initial_readiness=gap["readiness_pct"],
                roadmap=roadmap,
                missing_skills=gap["missing_skills"],
            )
            st.session_state[_prog_key] = existing
            roadmap = adapt_roadmap(
                selected_role,
                duration,
                missing_skills=gap["missing_skills"],
                progress_record=existing,
                study_hours_per_week=hours_per_week,
                baseline_roadmap=roadmap,
            )
            roadmap_reason = roadmap.get("adaptation_reason", "Roadmap refreshed.")
            st.session_state[_prog_key] = sync_progress_with_roadmap(
                name,
                selected_role,
                duration,
                existing,
                roadmap,
                gap["missing_skills"],
            )
            st.success("Roadmap updated.", icon="✅")
            st.rerun()

if roadmap_reason:
    st.info(f"🧭 {roadmap_reason}")

_week_tab_labels = []
for week in roadmap["weeks"]:
    n = len(week["topics"])
    _week_tab_labels.append(f"{week['label']}  ({n})")

_roadmap_tabs = st.tabs(_week_tab_labels)
for _ti, (_rtab, week) in enumerate(zip(_roadmap_tabs, roadmap["weeks"])):
    with _rtab:
        topics = week["topics"]
        catchup_count = sum(1 for t in topics if t.startswith("Catch-up:"))
        if catchup_count:
            st.caption(f"🔁 {catchup_count} catch-up topic{'s' if catchup_count != 1 else ''} this week")
        rows_html = ""
        for topic in topics:
            if topic.startswith("Catch-up:"):
                rows_html += f"<div class='topic-row catchup'><span class='topic-dot'>🔁</span>{topic}</div>"
            else:
                rows_html += f"<div class='topic-row'><span class='topic-dot'>▸</span>{topic}</div>"
        st.markdown(rows_html, unsafe_allow_html=True)

st.divider()


# ════════════════════════════════════════════════════════════════════════════
# SECTION 5 — Progress Tracker
# ════════════════════════════════════════════════════════════════════════════
st.markdown(
    "<div class='sec-banner sec-banner-indigo'>"
    "<div class='sec-banner-icon'>📈</div>"
    "<div class='sec-banner-body'>"
    "<p class='sec-banner-title'>5 · Progress Tracker</p>"
    "<p class='sec-banner-sub'>Track your learning week by week, update skill status, and watch your readiness grow.</p>"
    "</div></div>",
    unsafe_allow_html=True,
)

# ── Load or initialise progress record ───────────────────────────────────────
_prog_key = f"pt_record_{name}_{selected_role}_{duration}"

if _prog_key not in st.session_state:
    existing = load_progress(name, selected_role, duration)
    if existing is None:
        existing = init_progress(
            name              = name,
            role              = selected_role,
            duration          = duration,
            initial_readiness = gap["readiness_pct"],
            roadmap           = roadmap,
            missing_skills    = gap["missing_skills"],
        )
    st.session_state[_prog_key] = existing

pt = st.session_state[_prog_key]

# Reset button
with st.expander("⚙️ Tracker options", expanded=False):
    if st.button("🔄 Reset progress for this plan", key="pt_reset"):
        fresh = init_progress(
            name              = name,
            role              = selected_role,
            duration          = duration,
            initial_readiness = gap["readiness_pct"],
            roadmap           = roadmap,
            missing_skills    = gap["missing_skills"],
        )
        st.session_state[_prog_key] = fresh
        pt = fresh
        st.success("Progress reset.", icon="✅")

# ── A. Summary cards ─────────────────────────────────────────────────────────
ov = overall_stats(pt)

ptc1, ptc2, ptc3, ptc4 = st.columns(4)
with ptc1:
    st.markdown(
        f"<div class='pt-summary-card'>"
        f"<div class='pt-label'>Overall Progress</div>"
        f"<div class='pt-value'>{ov['overall_pct']} %</div>"
        f"<div class='pt-sub'>{ov['completed_tasks']} / {ov['total_tasks']} tasks done</div>"
        f"</div>",
        unsafe_allow_html=True,
    )
with ptc2:
    st.markdown(
        f"<div class='pt-summary-card'>"
        f"<div class='pt-label'>Current Readiness</div>"
        f"<div class='pt-value'>{ov['current_readiness']} %</div>"
        f"<div class='pt-sub'>{get_readiness_label(ov['current_readiness'])}</div>"
        f"</div>",
        unsafe_allow_html=True,
    )
with ptc3:
    st.markdown(
        f"<div class='pt-summary-card'>"
        f"<div class='pt-label'>Weeks Completed</div>"
        f"<div class='pt-value'>{ov['completed_weeks']} / {ov['total_weeks']}</div>"
        f"<div class='pt-sub'>{ov['total_weeks'] - ov['completed_weeks']} remaining</div>"
        f"</div>",
        unsafe_allow_html=True,
    )
with ptc4:
    impr = ov['improvement']
    impr_str = f"+{impr}" if impr >= 0 else str(impr)
    st.markdown(
        f"<div class='pt-summary-card'>"
        f"<div class='pt-label'>Readiness Gained</div>"
        f"<div class='pt-value'>{impr_str} %</div>"
        f"<div class='pt-sub'>started at {ov['initial_readiness']} %</div>"
        f"</div>",
        unsafe_allow_html=True,
    )

st.markdown("<br>", unsafe_allow_html=True)
st.progress(
    ov["overall_pct"] / 100,
    text=f"Overall: {ov['overall_pct']} %  ·  Readiness: {ov['initial_readiness']} % → {ov['current_readiness']} %",
)
st.markdown("<br>", unsafe_allow_html=True)

# ── B. Weekly checklist ──────────────────────────────────────────────────────
st.markdown("<p class='sub-heading'>📅 Weekly Task Checklist</p>", unsafe_allow_html=True)

_changed = False

_pt_tab_labels = []
for week in pt["weeks"]:
    ws_lbl = week_stats(week)
    icon   = "✅" if ws_lbl["status"] == "Completed" else ("🔄" if ws_lbl["status"] == "In Progress" else "⬜")
    _pt_tab_labels.append(f"{icon} {week['label']}")

_pt_tabs = st.tabs(_pt_tab_labels)

for wi, (_tab, week) in enumerate(zip(_pt_tabs, pt["weeks"])):
    with _tab:
        ws = week_stats(week)
        pill_class = (
            "pt-status-done" if ws["status"] == "Completed"
            else "pt-status-ip" if ws["status"] == "In Progress"
            else "pt-status-ns"
        )
        hdr_col, _ = st.columns([1, 3])
        with hdr_col:
            st.markdown(
                f"<span class='pt-status-pill {pill_class}'>{ws['status']}</span>",
                unsafe_allow_html=True,
            )
        st.progress(ws["pct"] / 100, text=f"{ws['pct']} %  ·  {ws['done']} / {ws['total']} tasks done")
        st.markdown("<br>", unsafe_allow_html=True)
        for ti, task in enumerate(week["tasks"]):
            new_val = st.checkbox(
                task["topic"],
                value=task["done"],
                key=f"pt_task_{wi}_{ti}",
            )
            if new_val != task["done"]:
                pt["weeks"][wi]["tasks"][ti]["done"] = new_val
                _changed = True

if _changed:
    save_progress(name, selected_role, duration, pt)
    st.session_state[_prog_key] = pt

st.markdown("<br>", unsafe_allow_html=True)

# ── C. Skill Progress ────────────────────────────────────────────────────────
st.markdown("<p class='sub-heading'>🧠 Skill Progress Tracker</p>", unsafe_allow_html=True)

if pt["skill_status"]:
    _skill_changed = False
    skill_cols = st.columns(2)
    for si, (skill, status) in enumerate(pt["skill_status"].items()):
        with skill_cols[si % 2]:
            new_status = st.selectbox(
                skill,
                options=SKILL_STATUSES,
                index=SKILL_STATUSES.index(status),
                key=f"pt_skill_{si}",
            )
            if new_status != status:
                pt["skill_status"][skill] = new_status
                _skill_changed = True
    if _skill_changed:
        save_progress(name, selected_role, duration, pt)
        st.session_state[_prog_key] = pt
else:
    st.success("🎉 No missing skills — you already have everything needed for this role!", icon="✅")

st.markdown("<br>", unsafe_allow_html=True)

# ── D. Readiness Improvement ─────────────────────────────────────────────────
st.markdown("<p class='sub-heading'>📊 Readiness Improvement</p>", unsafe_allow_html=True)

ov2 = overall_stats(pt)
ri_c1, ri_c2, ri_c3 = st.columns(3)
with ri_c1:
    st.metric("Initial Readiness", f"{ov2['initial_readiness']} %")
with ri_c2:
    st.metric("Current Readiness", f"{ov2['current_readiness']} %")
with ri_c3:
    delta_str = f"+{ov2['improvement']} %" if ov2["improvement"] >= 0 else f"{ov2['improvement']} %"
    st.metric("Improvement Gained", delta_str, delta=delta_str)

st.markdown(
    f"<div class='pt-readiness-card'>"
    f"<div style='font-size:0.78rem;font-weight:700;text-transform:uppercase;letter-spacing:0.8px;color:#1d4ed8;margin-bottom:0.6rem;'>How your readiness score improves</div>"
    f"<div class='pt-readiness-item'>✔ <strong>Task completion</strong> — checking off weekly topics adds up to <strong>+40 %</strong> extra readiness.</div>"
    f"<div class='pt-readiness-item'>✔ <strong>Skill status</strong> — marking skills as Completed adds up to <strong>+20 %</strong> extra readiness.</div>"
    f"<div class='pt-readiness-item'>✔ Score is <strong>capped at 100 %</strong> and updates live as you progress.</div>"
    f"</div>",
    unsafe_allow_html=True,
)

st.divider()


# ════════════════════════════════════════════════════════════════════════════
# SECTION 6 — AI Mentor Insights
# ════════════════════════════════════════════════════════════════════════════
st.markdown(
    "<div class='sec-banner sec-banner-rose'>"
    "<div class='sec-banner-icon'>🧠</div>"
    "<div class='sec-banner-body'>"
    "<p class='sec-banner-title'>6 · AI Mentor Insights</p>"
    "<p class='sec-banner-sub'>A mentor-style summary of why this pathway fits you and how the plan evolved.</p>"
    "</div></div>",
    unsafe_allow_html=True,
)

mentor_summary = _mentor_summary_text(profile, selected_pathway, gap)
mentor_update = _mentor_update_text(profile, roadmap, pt, gap)
st.info(mentor_summary)
st.caption("Why the roadmap changed")
st.write(mentor_update)

st.divider()


# ════════════════════════════════════════════════════════════════════════════
# SECTION 7 — Resources + Mini Projects
# ════════════════════════════════════════════════════════════════════════════
st.markdown(
    "<div class='sec-banner sec-banner-rose'>"
    "<div class='sec-banner-icon'>📚</div>"
    "<div class='sec-banner-body'>"
    "<p class='sec-banner-title'>6 · Resources &amp; Mini Projects</p>"
    "<p class='sec-banner-sub'>Free courses to study and portfolio projects to build — tailored to your selected role.</p>"
    "</div></div>",
    unsafe_allow_html=True,
)

role_resources = data["resources"].get(selected_role, {})
free_resources = role_resources.get("free_resources", [])
tools          = role_resources.get("tools", [])
role_projects  = data["projects"].get(selected_role, {})
mini_projects  = role_projects.get("mini_projects", [])

res_col, proj_col = st.columns([1, 1], gap="large")

# ── Resources ─────────────────────────────────────────────────────────────────
with res_col:
    st.markdown("<div class='res-card'>", unsafe_allow_html=True)
    st.markdown("<p class='sub-heading' style='margin-top:0;'>📖 Free Learning Resources</p>", unsafe_allow_html=True)
    res_html = ""
    for res in free_resources:
        level_badge = f"&nbsp;<span style='background:#ede9fe;color:#5b21b6;border-radius:6px;padding:2px 8px;font-size:0.75rem;font-weight:700;'>{res['level']}</span>" if res.get("level") else ""
        type_badge  = f"&nbsp;<span style='background:#dbeafe;color:#1e40af;border-radius:6px;padding:2px 8px;font-size:0.75rem;font-weight:700;'>{res['type']}</span>"  if res.get("type")  else ""
        res_html += (
            f"<div class='res-item'>"
            f"<span class='res-dot'>›</span>"
            f"<div><a href='{res['url']}' target='_blank' style='font-weight:600;color:#2563eb;text-decoration:none;'>{res['title']}</a>"
            f"{type_badge}{level_badge}</div>"
            f"</div>"
        )
    st.markdown(res_html, unsafe_allow_html=True)

    st.markdown("<p class='sub-heading'>🛠️ Tools to Install</p>", unsafe_allow_html=True)
    tools_html = "".join(f"<span class='tool-chip'>{t}</span>" for t in tools)
    st.markdown(tools_html, unsafe_allow_html=True)
    st.markdown("</div>", unsafe_allow_html=True)

# ── Mini Projects ─────────────────────────────────────────────────────────────
with proj_col:
    st.markdown("<div class='proj-card'>", unsafe_allow_html=True)
    st.markdown("<p class='sub-heading' style='margin-top:0;'>🗂️ Mini Projects</p>", unsafe_allow_html=True)
    st.caption("Build these to strengthen your portfolio.")
    for project in mini_projects:
        diff_color = "#166534" if "Beginner" in project["difficulty"] else "#92400e"
        diff_bg    = "#dcfce7" if "Beginner" in project["difficulty"] else "#fff7ed"
        with st.expander(f"🔨  {project['title']}"):
            st.markdown(
                f"<span style='background:{diff_bg};border-radius:8px;padding:3px 12px;"
                f"font-size:0.82rem;font-weight:700;color:{diff_color};'>{project['difficulty']}</span>"
                f"&nbsp;&nbsp;<span style='font-size:0.85rem;color:#6b7280;'>⏱ ~{project['estimated_hours']} hrs</span>",
                unsafe_allow_html=True,
            )
            st.markdown(
                f"<div style='font-size:0.93rem;color:#374151;margin-top:10px;line-height:1.75;'>{project['description']}</div>",
                unsafe_allow_html=True,
            )
            st.caption(f"📦 Dataset hint: {project['dataset_hint']}")
            skills_chips = "".join(
                f"<span class='tool-chip'>{s}</span>"
                for s in project.get("skills_practiced", [])
            )
            st.markdown(
                f"<div style='margin-top:8px;font-size:0.82rem;color:#6b7280;font-weight:600;margin-bottom:4px;'>Skills practiced:</div>{skills_chips}",
                unsafe_allow_html=True,
            )
    st.markdown("</div>", unsafe_allow_html=True)

# ── Footer ────────────────────────────────────────────────────────────────────
st.markdown(
    "<div class='footer'>"
    "🎓 <strong>LearnMate</strong> &nbsp;·&nbsp; AI Career Readiness Platform"
    "&nbsp;·&nbsp; Powered by Streamlit"
    "</div>",
    unsafe_allow_html=True,
)
