"""
utils/progress_tracker.py
--------------------------
Handles all progress tracking logic for LearnMate Lite.

Responsibilities
----------------
- Build a fresh progress record from a generated roadmap + skill-gap output
- Load / save progress records from data/progress.json
- Calculate per-week completion %
- Calculate overall task completion %
- Calculate a live readiness score that improves as the student checks off tasks
- Update individual skill-progress statuses

Data layout in progress.json
------------------------------
{
  "<profile_key>": {                         # key = name::role::duration
    "name":              str,
    "role":              str,
    "duration":          int,
    "initial_readiness": int,
    "weeks": [
      {
        "week":   int,
        "label":  str,
        "tasks":  [{"topic": str, "done": bool}, ...]
      }, ...
    ],
    "skill_status": {                        # missing_skill -> status string
      "SQL":        "Not Started",
      "Power BI":   "Learning",
      ...
    }
  }
}
"""

from __future__ import annotations

import json
import os
from typing import Any, Dict, List

# ── File path ─────────────────────────────────────────────────────────────────
_HERE      = os.path.dirname(os.path.abspath(__file__))
_DATA_DIR  = os.path.join(_HERE, "..", "data")
_PROG_FILE = os.path.normpath(os.path.join(_DATA_DIR, "progress.json"))

# ── Valid skill-status options (ordered) ─────────────────────────────────────
SKILL_STATUSES = ["Not Started", "Learning", "Practicing", "Completed"]

# ── Readiness improvement weights ─────────────────────────────────────────────
# task completion contributes up to 40 % extra readiness headroom;
# skill completion contributes up to 20 %.
# These are applied proportionally so the score never exceeds 100.
_TASK_WEIGHT  = 0.40   # max extra readiness from completing all tasks
_SKILL_WEIGHT = 0.20   # max extra readiness from marking all skills Completed


# ── Persistence helpers ───────────────────────────────────────────────────────

def _load_all_progress() -> Dict[str, Any]:
    """Load the full progress.json file. Returns empty dict if missing."""
    if not os.path.isfile(_PROG_FILE):
        return {}
    try:
        with open(_PROG_FILE, encoding="utf-8") as fh:
            return json.load(fh)
    except (json.JSONDecodeError, OSError):
        return {}


def _save_all_progress(data: Dict[str, Any]) -> None:
    """Write the full progress dict back to progress.json atomically."""
    os.makedirs(_DATA_DIR, exist_ok=True)
    tmp = _PROG_FILE + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(data, fh, indent=2, ensure_ascii=False)
    os.replace(tmp, _PROG_FILE)


def make_profile_key(name: str, role: str, duration: int) -> str:
    """Build a stable string key for a student/role/duration combination."""
    return f"{name.strip().lower()}::{role}::{duration}"


# ── Public: init / load / save ────────────────────────────────────────────────

def init_progress(
    name: str,
    role: str,
    duration: int,
    initial_readiness: int,
    roadmap: Dict[str, Any],
    missing_skills: List[str],
) -> Dict[str, Any]:
    """
    Build a fresh progress record from the generated roadmap.

    Called the first time a student generates a plan, OR when they want to
    reset. Existing data for the same key is overwritten.

    Parameters
    ----------
    name              : student name
    role              : selected career role
    duration          : 30 / 60 / 90
    initial_readiness : gap["readiness_pct"]  (0-100)
    roadmap           : output of generate_roadmap()
    missing_skills    : gap["missing_skills"]

    Returns
    -------
    The newly created record dict (also persisted to disk).
    """
    weeks_data = [
        {
            "week":  w["week"],
            "label": w["label"],
            "tasks": [{"topic": t, "done": False} for t in w["topics"]],
        }
        for w in roadmap["weeks"]
    ]

    skill_status = {skill: "Not Started" for skill in missing_skills}

    record: Dict[str, Any] = {
        "name":              name,
        "role":              role,
        "duration":          duration,
        "initial_readiness": initial_readiness,
        "weeks":             weeks_data,
        "skill_status":      skill_status,
    }

    all_progress = _load_all_progress()
    key = make_profile_key(name, role, duration)
    all_progress[key] = record
    _save_all_progress(all_progress)
    return record


def load_progress(
    name: str,
    role: str,
    duration: int,
) -> Dict[str, Any] | None:
    """
    Load an existing progress record, or return None if not found.
    """
    key = make_profile_key(name, role, duration)
    return _load_all_progress().get(key)


def save_progress(
    name: str,
    role: str,
    duration: int,
    record: Dict[str, Any],
) -> None:
    """Persist an updated record back to disk."""
    all_progress = _load_all_progress()
    key = make_profile_key(name, role, duration)
    all_progress[key] = record
    _save_all_progress(all_progress)


def sync_progress_with_roadmap(
    name: str,
    role: str,
    duration: int,
    record: Dict[str, Any],
    roadmap: Dict[str, Any],
    missing_skills: List[str] | None = None,
) -> Dict[str, Any]:
    """Refresh a saved progress record to match a new roadmap while preserving completed tasks."""
    existing_done = {}
    for week in record.get("weeks", []):
        for task in week.get("tasks", []):
            topic = task.get("topic", "")
            if topic:
                existing_done[topic] = task.get("done", False)

    weeks_data = [
        {
            "week": w["week"],
            "label": w["label"],
            "tasks": [
                {"topic": topic, "done": existing_done.get(topic, False)}
                for topic in w.get("topics", [])
            ],
        }
        for w in roadmap.get("weeks", [])
    ]

    skill_status = dict(record.get("skill_status", {}))
    for skill in missing_skills or []:
        skill_status.setdefault(skill, "Not Started")

    updated = dict(record)
    updated.update(
        {
            "name": name,
            "role": role,
            "duration": duration,
            "weeks": weeks_data,
            "skill_status": skill_status,
        }
    )
    save_progress(name, role, duration, updated)
    return updated


# ── Calculation helpers ───────────────────────────────────────────────────────

def week_stats(week: Dict[str, Any]) -> Dict[str, Any]:
    """
    Return completion stats for a single week dict.

    Returns
    -------
    dict with keys: total, done, pct (int 0-100), status (str)
    """
    tasks = week.get("tasks", [])
    total = len(tasks)
    done  = sum(1 for t in tasks if t.get("done", False))
    pct   = round((done / total) * 100) if total > 0 else 0

    if pct == 0:
        status = "Not Started"
    elif pct == 100:
        status = "Completed"
    else:
        status = "In Progress"

    return {"total": total, "done": done, "pct": pct, "status": status}


def overall_stats(record: Dict[str, Any]) -> Dict[str, Any]:
    """
    Aggregate completion stats across all weeks.

    Returns
    -------
    dict with keys:
        total_tasks, completed_tasks, overall_pct,
        total_weeks, completed_weeks,
        current_readiness, initial_readiness, improvement
    """
    total_tasks     = 0
    completed_tasks = 0
    completed_weeks = 0

    for week in record.get("weeks", []):
        ws = week_stats(week)
        total_tasks     += ws["total"]
        completed_tasks += ws["done"]
        if ws["status"] == "Completed":
            completed_weeks += 1

    total_weeks  = len(record.get("weeks", []))
    overall_pct  = round((completed_tasks / total_tasks) * 100) if total_tasks > 0 else 0

    # ── Skill completion ratio ─────────────────────────────────────────────
    skill_status = record.get("skill_status", {})
    total_skills     = len(skill_status)
    completed_skills = sum(1 for s in skill_status.values() if s == "Completed")
    skill_ratio      = (completed_skills / total_skills) if total_skills > 0 else 0

    # ── Live readiness score ───────────────────────────────────────────────
    # Start from initial_readiness, add proportional boosts, cap at 100.
    initial   = record.get("initial_readiness", 0)
    task_boost  = round(_TASK_WEIGHT  * (overall_pct / 100) * 100)
    skill_boost = round(_SKILL_WEIGHT * skill_ratio * 100)
    current_readiness = min(100, initial + task_boost + skill_boost)
    improvement       = current_readiness - initial

    return {
        "total_tasks":       total_tasks,
        "completed_tasks":   completed_tasks,
        "overall_pct":       overall_pct,
        "total_weeks":       total_weeks,
        "completed_weeks":   completed_weeks,
        "initial_readiness": initial,
        "current_readiness": current_readiness,
        "improvement":       improvement,
    }
