from conference_booking_assistant.tools.duration import calculate_meeting_duration


def test_calculates_duration(database_path):
    result = calculate_meeting_duration(
        "2026-07-10T10:00:00+05:30", "2026-07-10T11:30:00+05:30"
    )
    assert result == {
        "valid": True,
        "duration_minutes": 90,
        "hours": 1,
        "remaining_minutes": 30,
        "display": "1h 30m",
    }


def test_rejects_reverse_interval(database_path):
    result = calculate_meeting_duration(
        "2026-07-10T11:00:00+05:30", "2026-07-10T10:00:00+05:30"
    )
    assert result["valid"] is False
