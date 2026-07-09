"""
utils/roadmap.py
----------------
Generate and adapt a week-wise learning roadmap for a student.
"""

from __future__ import annotations

import math
from typing import Any, Dict, List

from utils.loaders import load_roadmaps
from utils.progress_tracker import week_stats

# ── Valid durations tied to roadmaps.json keys ────────────────────────────────
VALID_DURATIONS = (30, 60, 90)


def _duration_key(duration: int) -> str:
    """Convert int duration to the JSON key, e.g. 60 → '60_days'."""
    return f"{duration}_days"


def _distribute_topics(topics: List[str], num_weeks: int) -> List[List[str]]:
    """Spread topics across weeks as evenly as possible."""
    if not topics:
        return [[] for _ in range(num_weeks)]

    per_week = math.ceil(len(topics) / num_weeks)
    weeks: List[List[str]] = []
    for i in range(0, len(topics), per_week):
        weeks.append(topics[i : i + per_week])

    while len(weeks) < num_weeks:
        weeks.append([])

    return weeks[:num_weeks]


def generate_roadmap(
    selected_role: str,
    duration: int,
    missing_skills: List[str] | None = None,
    roadmaps_data: Dict[str, Any] | None = None,
) -> Dict[str, Any]:
    """Build a week-by-week roadmap for the selected role and duration."""
    if duration not in VALID_DURATIONS:
        raise ValueError(f"Duration must be one of {VALID_DURATIONS}, got {duration}.")

    if roadmaps_data is None:
        roadmaps_data = load_roadmaps()

    if selected_role not in roadmaps_data:
        raise ValueError(
            f"Role '{selected_role}' not found in roadmaps. Available: {list(roadmaps_data.keys())}"
        )

    phase_data: Dict[str, Any] = roadmaps_data[selected_role][_duration_key(duration)]
    theme: str = phase_data.get("theme", "")
    base_topics: List[str] = list(phase_data.get("topics", []))

    catchup_topics: List[str] = []
    for skill in (missing_skills or []):
        catchup_topics.append(f"Catch-up: {skill} fundamentals")

    all_topics = catchup_topics + base_topics

    calendar_weeks = math.ceil(duration / 7)
    if all_topics:
        per_week = math.ceil(len(all_topics) / calendar_weeks)
        num_weeks = math.ceil(len(all_topics) / per_week)
    else:
        num_weeks = calendar_weeks
    weekly_buckets = _distribute_topics(all_topics, num_weeks)

    weeks = [
        {"week": idx + 1, "label": f"Week {idx + 1}", "topics": bucket}
        for idx, bucket in enumerate(weekly_buckets)
    ]

    return {
        "role": selected_role,
        "duration": duration,
        "theme": theme,
        "num_weeks": num_weeks,
        "weeks": weeks,
    }


def adapt_roadmap(
    selected_role: str,
    duration: int,
    missing_skills: List[str] | None = None,
    progress_record: Dict[str, Any] | None = None,
    study_hours_per_week: int | None = None,
    roadmaps_data: Dict[str, Any] | None = None,
    baseline_roadmap: Dict[str, Any] | None = None,
    reason: str | None = None,
) -> Dict[str, Any]:
    """Regenerate the roadmap based on current progress and study capacity."""
    if baseline_roadmap is None:
        baseline_roadmap = generate_roadmap(
            selected_role,
            duration,
            missing_skills=missing_skills,
            roadmaps_data=roadmaps_data,
        )

    topic_sequence = [topic for week in baseline_roadmap.get("weeks", []) for topic in week.get("topics", [])]

    pending_topics: List[str] = []
    if progress_record is not None:
        for week in progress_record.get("weeks", []):
            for task in week.get("tasks", []):
                topic = task.get("topic", "")
                if topic and not task.get("done", False):
                    pending_topics.append(topic)

    ordered_topics = pending_topics + [topic for topic in topic_sequence if topic not in pending_topics]

    if not ordered_topics:
        ordered_topics = [topic for week in baseline_roadmap.get("weeks", []) for topic in week.get("topics", [])]

    num_weeks = max(1, math.ceil(duration / 7))
    hours = study_hours_per_week or 10
    load_factor = max(0.8, min(1.35, hours / 10.0))
    target_topics_per_week = max(1, math.ceil(len(ordered_topics) / num_weeks * load_factor))

    buckets: List[List[str]] = []
    idx = 0
    for _ in range(num_weeks):
        if idx >= len(ordered_topics):
            buckets.append([])
            continue
        remaining = len(ordered_topics) - idx
        remaining_weeks = max(1, num_weeks - len(buckets))
        bucket_size = min(target_topics_per_week, max(1, math.ceil(remaining / remaining_weeks)))
        bucket = ordered_topics[idx : idx + bucket_size]
        idx += bucket_size
        buckets.append(bucket)

    weeks = [
        {"week": w + 1, "label": f"Week {w + 1}", "topics": bucket}
        for w, bucket in enumerate(buckets)
    ]

    adapted = {
        "role": baseline_roadmap["role"],
        "duration": duration,
        "theme": baseline_roadmap.get("theme", ""),
        "num_weeks": len(weeks),
        "weeks": weeks,
    }

    if reason is None:
        reason_parts: List[str] = []
        if progress_record is not None:
            incomplete_count = sum(
                1
                for week in progress_record.get("weeks", [])
                for task in week.get("tasks", [])
                if not task.get("done", False)
            )
            if incomplete_count:
                reason_parts.append(f"{incomplete_count} unfinished tasks were carried forward.")
            completed_weeks = sum(1 for week in progress_record.get("weeks", []) if week_stats(week)["status"] == "Completed")
            if completed_weeks:
                reason_parts.append("Earlier wins helped front-load the next topics.")
        if study_hours_per_week is not None:
            reason_parts.append(f"Study hours were set to {study_hours_per_week} per week.")
        if not reason_parts:
            reason_parts.append("Roadmap refreshed to match your current learning pace.")
        reason = " ".join(reason_parts)

    adapted["adaptation_reason"] = reason
    return adapted


def roadmap_as_text(roadmap: Dict[str, Any]) -> str:
    """Render a roadmap dict as plain text."""
    lines: List[str] = [
        f"Role: {roadmap['role']}",
        f"Duration: {roadmap['duration']} days  |  Theme: {roadmap['theme']}",
        "",
    ]
    for week in roadmap["weeks"]:
        lines.append(f"{week['label']}:")
        if week["topics"]:
            for topic in week["topics"]:
                lines.append(f"  • {topic}")
        else:
            lines.append("  • (No topics assigned)")
        lines.append("")

    return "\n".join(lines).rstrip()
