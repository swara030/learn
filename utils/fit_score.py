"""
utils/fit_score.py
------------------
Compute a role-fit score for a student profile against every role
in data/roles.json.

Scoring weights
---------------
- Skill overlap       60 %  (student's known skills vs role required_skills)
- Interest overlap    25 %  (student's interests vs role interests)
- Goal keyword match  15 %  (student's career goal text vs role goal_keywords)

Each component is normalised to [0, 1] before weighting, so the final
score is always in [0, 100].
"""

from __future__ import annotations

from typing import Any, Dict, List

from utils.loaders import load_roles

# ── Weights (must sum to 1.0) ─────────────────────────────────────────────────
_W_SKILLS    = 0.60
_W_INTERESTS = 0.25
_W_GOAL      = 0.15


# ── Internal helpers ──────────────────────────────────────────────────────────

def _normalise(text: str) -> str:
    """Lowercase and strip a single string for fuzzy comparison."""
    return text.lower().strip()


def _token_set(items: List[str]) -> set:
    """
    Return a flat set of lowercase tokens from a list of phrases.
    Each phrase is split on whitespace so multi-word entries still
    contribute individual tokens (e.g. 'Power BI' → {'power', 'bi'}).
    """
    tokens: set = set()
    for item in items:
        for word in _normalise(item).split():
            tokens.add(word)
    return tokens


def _overlap_ratio(student_tokens: set, role_tokens: set) -> float:
    """
    Jaccard-style overlap: |intersection| / |role_tokens|.

    Divides by the *role* set size so the score measures how much of
    what the role needs the student already covers — not the other way
    around.  Returns 0.0 when role_tokens is empty.
    """
    if not role_tokens:
        return 0.0
    return len(student_tokens & role_tokens) / len(role_tokens)


def _goal_match_ratio(career_goal: str, goal_keywords: List[str]) -> float:
    """
    Check how many of the role's goal_keywords appear (as substrings)
    in the student's free-text career goal.  Returns |matches| / |keywords|.
    """
    if not goal_keywords:
        return 0.0
    goal_lower = _normalise(career_goal)
    hits = sum(1 for kw in goal_keywords if _normalise(kw) in goal_lower)
    return hits / len(goal_keywords)


# ── Public API ────────────────────────────────────────────────────────────────

def compute_fit_scores(
    student_skills: List[str],
    student_interests: List[str],
    career_goal: str,
    roles_data: Dict[str, Any] | None = None,
) -> List[Dict[str, Any]]:
    """
    Score every role and return them sorted best → worst.

    Parameters
    ----------
    student_skills : list[str]
        Skills the student already has (e.g. ``["Python", "Excel", "SQL"]``).
    student_interests : list[str]
        Interests selected from the profile form.
    career_goal : str
        Free-text career goal entered by the student.
    roles_data : dict | None
        Pre-loaded roles dictionary.  If ``None``, loaded automatically
        via :func:`utils.loaders.load_roles`.

    Returns
    -------
    list[dict]
        Each entry has keys:
        ``role``, ``score`` (int 0–100), ``description``,
        ``skill_score``, ``interest_score``, ``goal_score``.
        Sorted descending by ``score``.
    """
    if roles_data is None:
        roles_data = load_roles()

    student_skill_tokens    = _token_set(student_skills)
    student_interest_tokens = _token_set(student_interests)

    results: List[Dict[str, Any]] = []

    for role_name, role in roles_data.items():
        skill_ratio    = _overlap_ratio(
            student_skill_tokens,
            _token_set(role.get("required_skills", [])),
        )
        interest_ratio = _overlap_ratio(
            student_interest_tokens,
            _token_set(role.get("interests", [])),
        )
        goal_ratio     = _goal_match_ratio(
            career_goal,
            role.get("goal_keywords", []),
        )

        raw_score = (
            _W_SKILLS    * skill_ratio
            + _W_INTERESTS * interest_ratio
            + _W_GOAL      * goal_ratio
        )

        results.append(
            {
                "role":           role_name,
                "score":          round(raw_score * 100),
                "description":    role.get("description", ""),
                # per-component scores (0–100) for display/debug
                "skill_score":    round(skill_ratio    * 100),
                "interest_score": round(interest_ratio * 100),
                "goal_score":     round(goal_ratio     * 100),
            }
        )

    results.sort(key=lambda x: x["score"], reverse=True)
    return results


def get_top_roles(
    student_skills: List[str],
    student_interests: List[str],
    career_goal: str,
    top_n: int = 3,
    roles_data: Dict[str, Any] | None = None,
) -> List[Dict[str, Any]]:
    """
    Convenience wrapper — returns only the top *n* scored roles.

    Parameters
    ----------
    top_n : int
        Number of roles to return (default 3).

    Returns
    -------
    list[dict]
        Same structure as :func:`compute_fit_scores`, truncated to *top_n*.
    """
    all_scores = compute_fit_scores(
        student_skills, student_interests, career_goal, roles_data
    )
    return all_scores[:top_n]
