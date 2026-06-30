from conference_booking_assistant.tools.access import verify_employee_access


def test_grants_sufficient_access(database_path):
    result = verify_employee_access("alice@company.com", "Orchid")
    assert result["allowed"] is True


def test_denies_insufficient_access(database_path):
    result = verify_employee_access("bob@company.com", "Boardroom")
    assert result["allowed"] is False


def test_denies_inactive_employee(database_path):
    result = verify_employee_access("inactive@company.com", "Lotus")
    assert result["allowed"] is False
