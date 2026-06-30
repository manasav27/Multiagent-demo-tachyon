"""Meeting duration computation tool."""

from typing import Any

from ..database.repository import parse_iso_datetime


def calculate_meeting_duration(start_time: str, end_time: str) -> dict[str, Any]:
    """Calculate exact meeting duration from two ISO-8601 date-times.

    Args:
        start_time: ISO-8601 meeting start date-time.
        end_time: ISO-8601 meeting end date-time.

    Returns:
        Duration in minutes plus a display-friendly hours/minutes breakdown.
    """
    try:
        start = parse_iso_datetime(start_time)
        end = parse_iso_datetime(end_time)
    except ValueError as error:
        return {"valid": False, "reason": f"Invalid date-time: {error}"}
    seconds = (end - start).total_seconds()
    if seconds <= 0:
        return {"valid": False, "reason": "End time must be after start time."}
    if seconds % 60:
        return {"valid": False, "reason": "Meeting boundaries must use whole minutes."}
    minutes = int(seconds // 60)
    hours, remaining_minutes = divmod(minutes, 60)
    return {
        "valid": True,
        "duration_minutes": minutes,
        "hours": hours,
        "remaining_minutes": remaining_minutes,
        "display": f"{hours}h {remaining_minutes}m" if hours else f"{remaining_minutes}m",
    }
