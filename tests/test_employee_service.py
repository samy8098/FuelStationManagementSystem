import pytest

from database.db import initialize_database
from repositories.employee_repository import EmployeeRepository
from services.employee_service import EmployeeService


@pytest.fixture
def service(tmp_path):
    db_path = tmp_path / "test.db"

    initialize_database(db_path)

    return EmployeeService(
        EmployeeRepository(db_path)
    )


def test_add_employee(service):
    service.add_employee(
        "E001", "Ahmad", "Manager", 4500
    )

    employee = service.find_employee("E001")

    assert employee.name == "Ahmad"
    assert employee.role == "Manager"
    assert employee.hourly_rate_agorot == 4500
    assert employee.active is True


def test_duplicate_employee(service):
    service.add_employee(
        "E001", "Ahmad", "Manager", 4500
    )

    with pytest.raises(ValueError, match="already exists"):
        service.add_employee(
            "E001", "Omar", "Cashier", 3800
        )


def test_invalid_employee(service):
    with pytest.raises(ValueError):
        service.add_employee(
            "", "Ahmad", "Manager", 4500
        )

    with pytest.raises(ValueError):
        service.add_employee(
            "E001", "", "Manager", 4500
        )

    with pytest.raises(ValueError):
        service.add_employee(
            "E001", "Ahmad", "Manager", -100
        )

    with pytest.raises(ValueError):
        service.add_employee(
            "E001", "Ahmad", "Manager", 38.5
        )

    assert service.list_employees() == []


def test_list_employees(service):
    service.add_employee(
        "E001", "Ahmad", "Manager", 4500
    )

    service.add_employee(
        "E002", "Omar", "Cashier", 3800
    )

    assert len(service.list_employees()) == 2


def test_update_employee(service):
    service.add_employee(
        "E001", "Ahmad", "Cashier", 3800
    )

    service.update_employee(
        "E001", "Ahmad", "Manager", 4500
    )

    employee = service.find_employee("E001")

    assert employee.role == "Manager"
    assert employee.hourly_rate_agorot == 4500


def test_employee_status(service):
    service.add_employee(
        "E001", "Ahmad", "Manager", 4500
    )

    service.deactivate_employee("E001")

    assert service.find_employee("E001").active is False
    assert service.list_employees() == []
    assert len(service.list_employees(True)) == 1

    service.activate_employee("E001")

    assert service.find_employee("E001").active is True
    assert len(service.list_employees()) == 1


def test_missing_employee(service):
    assert service.find_employee("E999") is None

    with pytest.raises(LookupError):
        service.deactivate_employee("E999")


def test_employee_persistence(service):
    service.add_employee(
        "E001", "Ahmad", "Manager", 4500
    )

    new_service = EmployeeService(
        EmployeeRepository(service.repository.db_path)
    )

    employee = new_service.find_employee("E001")

    assert employee.name == "Ahmad"
    assert employee.hourly_rate_agorot == 4500
