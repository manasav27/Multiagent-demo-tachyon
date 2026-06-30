from conference_booking_assistant.database.repository import get_employee, get_room, list_rooms


def test_database_seeds_extra_employees(database_path):
    assert get_employee("david@company.com")["full_name"] == "David Menon"
    assert get_employee("elaine@company.com")["department"] == "Design"
    assert get_employee("farah@company.com")["access_level"] == 3


def test_database_seeds_extra_rooms(database_path):
    assert get_room("Sapphire")["capacity"] == 8
    assert get_room("Maple")["min_access_level"] == 2
    assert get_room("Cedar")["location"] == "Bengaluru - Floor 6"


def test_room_search_sees_new_rooms(database_path):
    rooms = list_rooms(minimum_capacity=8)
    room_names = {room["room_name"] for room in rooms}
    assert {"Orchid", "Boardroom", "Sapphire", "Maple", "Cedar"}.issubset(room_names)
