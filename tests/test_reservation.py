import pytest

from conference_booking_assistant.tools.availability import check_room_availability
from conference_booking_assistant.tools.reservation import (
    cancel_reservation,
    cancel_reservations,
    create_reservation,
    create_reservations,
    get_reservations,
)


def test_persists_and_retrieves_reservation(database_path):
    created = create_reservation(
        "alice@company.com",
        "Orchid",
        "Architecture Review",
        "2026-07-10T10:00:00+05:30",
        "2026-07-10T11:30:00+05:30",
        90,
        8,
    )
    retrieved = get_reservations("alice@company.com")
    assert created["reservation_id"] == retrieved["reservations"][0]["reservation_id"]


def test_exact_replay_returns_existing_reservation(database_path):
    arguments = {
        "employee_email": "alice@company.com",
        "room_name": "Orchid",
        "title": "Architecture Review",
        "start_time": "2026-07-10T10:00:00+05:30",
        "end_time": "2026-07-10T11:30:00+05:30",
        "duration_minutes": 90,
        "attendee_count": 8,
    }

    created = create_reservation(**arguments)
    replayed = create_reservation(**arguments)

    assert replayed["reservation_id"] == created["reservation_id"]
    assert replayed["already_existed"] is True


def test_exact_replay_ignores_duration_argument(database_path):
    created = create_reservation(
        "bob@company.com",
        "Lotus",
        "Sales Sync",
        "2026-07-12T09:00:00+05:30",
        "2026-07-12T10:00:00+05:30",
        60,
        5,
    )

    replayed = create_reservation(
        "bob@company.com",
        "Lotus",
        "Sales Sync",
        "2026-07-12T09:00:00+05:30",
        "2026-07-12T10:00:00+05:30",
        1,
        5,
    )

    assert replayed["reservation_id"] == created["reservation_id"]
    assert replayed["duration_minutes"] == 60
    assert replayed["already_existed"] is True


def test_create_reservation_derives_duration_argument(database_path):
    created = create_reservation(
        "alice@company.com",
        "Lotus",
        "Duration Normalized",
        "2026-07-12T11:00:00+05:30",
        "2026-07-12T12:00:00+05:30",
        1,
        5,
    )

    assert created["duration_minutes"] == 60


def test_atomic_recheck_prevents_double_booking(database_path):
    create_reservation(
        "alice@company.com",
        "Orchid",
        "Architecture Review",
        "2026-07-10T10:00:00+05:30",
        "2026-07-10T11:30:00+05:30",
        90,
        8,
    )
    with pytest.raises(ValueError, match="unavailable"):
        create_reservation(
            "alice@company.com",
            "Orchid",
            "Follow-up Review",
            "2026-07-10T10:00:00+05:30",
            "2026-07-10T11:30:00+05:30",
            90,
            8,
        )
    result = check_room_availability(
        "Orchid", "2026-07-10T10:30:00+05:30", "2026-07-10T11:00:00+05:30", 4
    )
    assert result["available"] is False


def test_persistence_revalidates_access(database_path):
    with pytest.raises(ValueError, match="access"):
        create_reservation(
            "bob@company.com", "Boardroom", "Secret", "2026-07-10T10:00:00+05:30",
            "2026-07-10T11:00:00+05:30", 60, 3,
        )


def test_cancel_reservation_releases_slot(database_path):
    created = create_reservation(
        "alice@company.com",
        "Orchid",
        "Architecture Review",
        "2026-07-10T10:00:00+05:30",
        "2026-07-10T11:30:00+05:30",
        90,
        8,
    )

    cancelled = cancel_reservation(reservation_id=created["reservation_id"])
    assert cancelled["status"] == "cancelled"
    assert cancelled["reservation_id"] == created["reservation_id"]

    available = check_room_availability(
        "Orchid",
        "2026-07-10T10:00:00+05:30",
        "2026-07-10T11:30:00+05:30",
        8,
        "Architecture Review",
    )
    assert available["available"] is True

    rebooked = create_reservation(
        "alice@company.com",
        "Orchid",
        "Architecture Review",
        "2026-07-10T10:00:00+05:30",
        "2026-07-10T11:30:00+05:30",
        90,
        8,
    )
    assert rebooked["reservation_id"] != created["reservation_id"]


def test_cancel_reservation_with_single_room_match(database_path):
    created = create_reservation(
        "alice@company.com",
        "Lotus",
        "Lotus Sync",
        "2026-07-11T09:00:00+05:30",
        "2026-07-11T10:00:00+05:30",
        60,
        5,
    )

    cancelled = cancel_reservation(room_name="Lotus")

    assert cancelled["status"] == "cancelled"
    assert cancelled["reservation_id"] == created["reservation_id"]
    assert get_reservations(room_name="Lotus")["count"] == 0


def test_get_reservations_matches_room_suffix(database_path):
    created = create_reservation(
        "elaine@company.com",
        "Sapphire",
        "Design Review",
        "2026-07-14T14:00:00+05:30",
        "2026-07-14T15:00:00+05:30",
        60,
        6,
    )

    result = get_reservations(room_name="Sapphire room")

    assert result["count"] == 1
    assert result["reservations"][0]["reservation_id"] == created["reservation_id"]


def test_cancel_reservation_matches_room_suffix(database_path):
    created = create_reservation(
        "alice@company.com",
        "Lotus",
        "Lotus Sync",
        "2026-07-11T09:00:00+05:30",
        "2026-07-11T10:00:00+05:30",
        60,
        5,
    )

    cancelled = cancel_reservation(room_name="Lotus room")

    assert cancelled["status"] == "cancelled"
    assert cancelled["reservation_id"] == created["reservation_id"]
    assert get_reservations(room_name="Lotus")["count"] == 0


def test_cancel_reservation_with_multiple_room_matches_asks_for_id(database_path):
    first = create_reservation(
        "alice@company.com",
        "Lotus",
        "Morning Sync",
        "2026-07-11T09:00:00+05:30",
        "2026-07-11T10:00:00+05:30",
        60,
        5,
    )
    second = create_reservation(
        "alice@company.com",
        "Lotus",
        "Afternoon Sync",
        "2026-07-11T15:00:00+05:30",
        "2026-07-11T16:00:00+05:30",
        60,
        5,
    )

    result = cancel_reservation(room_name="Lotus")

    assert result["status"] == "needs_clarification"
    assert result["count"] == 2
    assert {item["reservation_id"] for item in result["reservations"]} == {
        first["reservation_id"],
        second["reservation_id"],
    }
    assert get_reservations(room_name="Lotus")["count"] == 2


def test_cancel_reservation_without_details_asks_for_identifier(database_path):
    result = cancel_reservation()

    assert result["status"] == "needs_clarification"
    assert "reservation id" in result["reason"]


def test_cancel_multiple_reservations_by_ids(database_path):
    first = create_reservation(
        "alice@company.com",
        "Lotus",
        "Morning Sync",
        "2026-07-12T09:00:00+05:30",
        "2026-07-12T10:00:00+05:30",
        60,
        5,
    )
    second = create_reservation(
        "alice@company.com",
        "Lotus",
        "Afternoon Sync",
        "2026-07-12T15:00:00+05:30",
        "2026-07-12T16:00:00+05:30",
        60,
        5,
    )

    result = cancel_reservations(
        reservation_ids=[first["reservation_id"], second["reservation_id"], 9999]
    )

    assert result["status"] == "cancelled"
    assert result["cancelled_count"] == 2
    assert {item["reservation_id"] for item in result["cancelled"]} == {
        first["reservation_id"],
        second["reservation_id"],
    }
    assert result["not_found_reservation_ids"] == [9999]
    assert get_reservations(room_name="Lotus")["count"] == 0


def test_cancel_multiple_reservations_by_room_names(database_path):
    lotus = create_reservation(
        "alice@company.com",
        "Lotus",
        "Lotus Sync",
        "2026-07-13T09:00:00+05:30",
        "2026-07-13T10:00:00+05:30",
        60,
        5,
    )
    orchid = create_reservation(
        "alice@company.com",
        "Orchid",
        "Orchid Sync",
        "2026-07-13T09:00:00+05:30",
        "2026-07-13T10:00:00+05:30",
        60,
        8,
    )

    result = cancel_reservations(room_names=["Lotus", "Orchid", "MissingRoom"])

    assert result["status"] == "cancelled"
    assert result["cancelled_count"] == 2
    assert {item["reservation_id"] for item in result["cancelled"]} == {
        lotus["reservation_id"],
        orchid["reservation_id"],
    }
    assert result["not_found_room_names"] == ["MissingRoom"]
    assert get_reservations(room_name="Lotus")["count"] == 0
    assert get_reservations(room_name="Orchid")["count"] == 0


def test_cancel_multiple_reservations_matches_room_suffixes(database_path):
    lotus = create_reservation(
        "alice@company.com",
        "Lotus",
        "Lotus Sync",
        "2026-07-13T09:00:00+05:30",
        "2026-07-13T10:00:00+05:30",
        60,
        5,
    )
    orchid = create_reservation(
        "alice@company.com",
        "Orchid",
        "Orchid Sync",
        "2026-07-13T09:00:00+05:30",
        "2026-07-13T10:00:00+05:30",
        60,
        8,
    )

    result = cancel_reservations(
        room_names=["Lotus room", "Orchid conference room", "Missing room"]
    )

    assert result["status"] == "cancelled"
    assert result["cancelled_count"] == 2
    assert {item["reservation_id"] for item in result["cancelled"]} == {
        lotus["reservation_id"],
        orchid["reservation_id"],
    }
    assert result["not_found_room_names"] == ["Missing room"]


def test_cancel_multiple_reservations_without_targets_asks_for_identifier(database_path):
    result = cancel_reservations()

    assert result["status"] == "needs_clarification"
    assert result["cancelled_count"] == 0
    assert "reservation ids or room names" in result["reason"]


def test_create_multiple_reservations(database_path):
    result = create_reservations(
        [
            {
                "employee_email": "alice@company.com",
                "room_name": "Lotus",
                "title": "Lotus Sync",
                "start_time": "2026-07-14T09:00:00+05:30",
                "end_time": "2026-07-14T10:00:00+05:30",
                "duration_minutes": 60,
                "attendee_count": 5,
            },
            {
                "employee_email": "alice@company.com",
                "room_name": "Orchid",
                "title": "Orchid Sync",
                "start_time": "2026-07-14T09:00:00+05:30",
                "end_time": "2026-07-14T10:00:00+05:30",
                "duration_minutes": 60,
                "attendee_count": 8,
            },
        ]
    )

    assert result["status"] == "confirmed"
    assert result["confirmed_count"] == 2
    assert result["failed_count"] == 0
    assert get_reservations(room_name="Lotus")["count"] == 1
    assert get_reservations(room_name="Orchid")["count"] == 1


def test_create_multiple_reservations_derives_duration(database_path):
    result = create_reservations(
        [
            {
                "employee_email": "alice@company.com",
                "room_name": "Lotus",
                "title": "Lotus Sync",
                "start_time": "2026-07-14T11:00:00+05:30",
                "end_time": "2026-07-14T12:30:00+05:30",
                "attendee_count": 5,
            }
        ]
    )

    assert result["status"] == "confirmed"
    assert result["confirmed"][0]["duration_minutes"] == 90


def test_create_multiple_reservations_normalizes_duration(database_path):
    result = create_reservations(
        [
            {
                "employee_email": "alice@company.com",
                "room_name": "Lotus",
                "title": "Normalized Batch",
                "start_time": "2026-07-14T13:00:00+05:30",
                "end_time": "2026-07-14T14:00:00+05:30",
                "duration_minutes": 1,
                "attendee_count": 5,
            }
        ]
    )

    assert result["status"] == "confirmed"
    assert result["confirmed"][0]["duration_minutes"] == 60


def test_create_multiple_reservations_rejects_more_than_three(database_path):
    booking = {
        "employee_email": "alice@company.com",
        "room_name": "Lotus",
        "title": "Too Many",
        "start_time": "2026-07-15T09:00:00+05:30",
        "end_time": "2026-07-15T10:00:00+05:30",
        "duration_minutes": 60,
        "attendee_count": 5,
    }

    result = create_reservations([booking, booking, booking, booking])

    assert result["status"] == "rejected"
    assert result["confirmed_count"] == 0
    assert "up to 3 reservations" in result["reason"]


def test_create_multiple_reservations_reports_failed_items(database_path):
    result = create_reservations(
        [
            {
                "employee_email": "alice@company.com",
                "room_name": "Lotus",
                "title": "Valid",
                "start_time": "2026-07-16T09:00:00+05:30",
                "end_time": "2026-07-16T10:00:00+05:30",
                "duration_minutes": 60,
                "attendee_count": 5,
            },
            {
                "employee_email": "bob@company.com",
                "room_name": "Boardroom",
                "title": "Invalid Access",
                "start_time": "2026-07-16T09:00:00+05:30",
                "end_time": "2026-07-16T10:00:00+05:30",
                "duration_minutes": 60,
                "attendee_count": 3,
            },
        ]
    )

    assert result["status"] == "partial"
    assert result["confirmed_count"] == 1
    assert result["failed_count"] == 1
    assert "access" in result["failed"][0]["reason"]
