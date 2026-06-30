from conference_booking_assistant.tools.availability import check_room_availability
from conference_booking_assistant.tools.reservation import create_reservation


def test_available_room(database_path):
    result = check_room_availability(
        "Orchid",
        "2026-07-10T10:00:00+05:30",
        "2026-07-10T11:00:00+05:30",
        8,
        "Architecture Review",
    )
    assert result["available"] is True
    assert result["title"] == "Architecture Review"
    assert result["start_time"] == "2026-07-10T10:00:00+05:30"
    assert result["end_time"] == "2026-07-10T11:00:00+05:30"
    assert result["attendee_count"] == 8


def test_capacity_is_enforced(database_path):
    result = check_room_availability(
        "Lotus", "2026-07-10T10:00:00+05:30", "2026-07-10T11:00:00+05:30", 7
    )
    assert result["available"] is False
    assert result["alternative_rooms"]
    assert all(room["room_name"] != "Lotus" for room in result["alternative_rooms"])
    assert any(room["room_name"] == "Sapphire" for room in result["alternative_rooms"])


def test_conflict_returns_alternative_rooms(database_path):
    create_reservation(
        "alice@company.com",
        "Orchid",
        "Architecture Review",
        "2026-07-10T10:00:00+05:30",
        "2026-07-10T11:00:00+05:30",
        60,
        8,
    )

    result = check_room_availability(
        "Orchid", "2026-07-10T10:00:00+05:30", "2026-07-10T11:00:00+05:30", 8
    )

    assert result["available"] is False
    assert result["conflicts"]
    assert result["alternative_rooms"]
    assert all(room["room_name"] != "Orchid" for room in result["alternative_rooms"])
    assert any(room["room_name"] == "Sapphire" for room in result["alternative_rooms"])
