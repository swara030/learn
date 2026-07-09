"""
utils/skill_gap.py
------------------
Compute the skill gap between what a student already knows and what a
target role requires.

Returns
-------
- matched_skills   : skills the student has that the role needs
- missing_skills   : skills the role needs that the student lacks
- readiness_pct    : int 0–100 (matched / total required * 100)
"""

from __future__ import annotations

from typing import Any, Dict, List

from utils.loaders import load_roles


# ── Internal helpers ──────────────────────────────────────────────────────────

def _normalise(text: str) -> str:
    """Lowercase and strip whitespace."""
    return text.lower().strip()


def _skill_matches(student_skill: str, role_skill: str) -> bool:
    """
    Return True when *student_skill* is considered a match for *role_skill*.

    The check is intentionally generous for beginners:
    - exact match after normalisation, OR
    - student skill is a substring of the role skill, OR
    - role skill is a substring of the student skill.

    This handles entries like ``"SQL (basic)"`` matching ``"SQL"``, or
    ``"Power BI or Tableau"`` matching ``"Power BI"``.
    """
    s = _normalise(student_skill)
    r = _normalise(role_skill)
    return s == r or s in r or r in s


# ── Public API ────────────────────────────────────────────────────────────────

def compute_skill_gap(
    selected_role: str,
    student_skills: List[str],
    roles_data: Dict[str, Any] | None = None,
) -> Dict[str, Any]:
    """
    Analyse the skill gap for *selected_role* given the student's current
    skills.

    Parameters
    ----------
    selected_role : str
        One of the four supported role names, e.g. ``"Data Analyst"``.
    student_skills : list[str]
        Skills the student already has.
    roles_data : dict | None
        Pre-loaded roles dict.  Loaded automatically when ``None``.

    Returns
    -------
    dict with keys:
        ``role``            – str, the selected role name
        ``matched_skills``  – list[str], required skills the student has
        ``missing_skills``  – list[str], required skills the student lacks
        ``readiness_pct``   – int 0–100
        ``total_required``  – int, total number of required skills for the role
    """
    if roles_data is None:
        roles_data = load_roles()

    if selected_role not in roles_data:
        raise ValueError(
            f"Role '{selected_role}' not found. "
            f"Available roles: {list(roles_data.keys())}"
        )

    required_skills: List[str] = roles_data[selected_role].get("required_skills", [])

    matched: List[str] = []
    missing: List[str] = []

    for role_skill in required_skills:
        # Check if any of the student's skills match this required skill
        is_matched = any(
            _skill_matches(student_skill, role_skill)
            for student_skill in student_skills
        )
        if is_matched:
            matched.append(role_skill)
        else:
            missing.append(role_skill)

    total = len(required_skills)
    readiness_pct = round((len(matched) / total) * 100) if total > 0 else 0

    return {
        "role":           selected_role,
        "matched_skills": matched,
        "missing_skills": missing,
        "readiness_pct":  readiness_pct,
        "total_required": total,
    }


def get_readiness_label(readiness_pct: int) -> str:
    """
    Map a readiness percentage to a human-friendly label.

    Parameters
    ----------
    readiness_pct : int
        Output of ``compute_skill_gap()["readiness_pct"]``.

    Returns
    -------
    str
        One of: ``"Beginner"``, ``"Developing"``, ``"Intermediate"``,
        ``"Advanced"``.
    """
    if readiness_pct >= 75:
        return "Advanced"
    if readiness_pct >= 50:
        return "Intermediate"
    if readiness_pct >= 25:
        return "Developing"
    return "Beginner"
