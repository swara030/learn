"""
utils/loaders.py
----------------
Safe UTF-8 JSON loaders for LearnMate Lite data files.
Each function returns the parsed dictionary, or raises a
clear RuntimeError so the Streamlit app can surface the
problem without an unhandled traceback.
"""

import json
import os
from typing import Any, Dict

# ── Resolve the project root regardless of where the script is executed ──────
_HERE = os.path.dirname(os.path.abspath(__file__))
_DATA_DIR = os.path.join(_HERE, "..", "data")


def _load_json(filename: str) -> Dict[str, Any]:
    """
    Internal helper — load *filename* from the data/ directory using
    UTF-8 encoding.

    Parameters
    ----------
    filename : str
        Name of the JSON file inside data/ (e.g. ``"roles.json"``).

    Returns
    -------
    dict
        Parsed JSON content.

    Raises
    ------
    RuntimeError
        If the file is not found or cannot be decoded as valid JSON.
    """
    path = os.path.normpath(os.path.join(_DATA_DIR, filename))
    if not os.path.isfile(path):
        raise RuntimeError(
            f"Data file not found: '{path}'. "
            "Ensure the data/ directory is present at the project root."
        )
    try:
        with open(path, encoding="utf-8") as fh:
            return json.load(fh)
    except json.JSONDecodeError as exc:
        raise RuntimeError(
            f"Failed to parse '{filename}' as valid JSON. "
            f"Details: {exc}"
        ) from exc


# ── Public loaders ────────────────────────────────────────────────────────────

def load_roles() -> Dict[str, Any]:
    """
    Load career role definitions from ``data/roles.json``.

    Each key is a role name (e.g. ``"Data Analyst"``).
    Values contain: description, interests, required_skills,
    core_skills, goal_keywords.

    Returns
    -------
    dict[str, Any]
    """
    return _load_json("roles.json")


def load_resources() -> Dict[str, Any]:
    """
    Load learning resources from ``data/resources.json``.

    Each key is a role name.
    Values contain: free_resources (list of dicts), tools (list of str).

    Returns
    -------
    dict[str, Any]
    """
    return _load_json("resources.json")


def load_projects() -> Dict[str, Any]:
    """
    Load mini project ideas from ``data/projects.json``.

    Each key is a role name.
    Values contain: mini_projects (list of dicts with title, description,
    skills_practiced, difficulty, estimated_hours, dataset_hint).

    Returns
    -------
    dict[str, Any]
    """
    return _load_json("projects.json")


def load_roadmaps() -> Dict[str, Any]:
    """
    Load learning roadmaps from ``data/roadmaps.json``.

    Each key is a role name.
    Values contain: 30_days, 60_days, 90_days — each with a theme
    and a list of topics.

    Returns
    -------
    dict[str, Any]
    """
    return _load_json("roadmaps.json")


def load_all() -> Dict[str, Dict[str, Any]]:
    """
    Convenience loader — returns all four data files in one call.

    Returns
    -------
    dict with keys: ``"roles"``, ``"resources"``, ``"projects"``, ``"roadmaps"``
    """
    return {
        "roles": load_roles(),
        "resources": load_resources(),
        "projects": load_projects(),
        "roadmaps": load_roadmaps(),
    }
