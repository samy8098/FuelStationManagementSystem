import pytest

from database.db import initialize_database
from repositories.employee_repository import EmployeeRepository
from repositories.shift_repository import ShiftRepository
from services.employee_service import EmployeeService
from services.shift_service import ShiftService


@pytest.fixture
def setup(tmp_path):
    db_path = tmp_path / "test.db"
    initialize_database(db_path)

    employees = EmployeeService(
        EmployeeRepository(db_path)
    )

    employees.add_employee(
        "E001", "Ahmad", "Cashier", 4000
    )

    employees.add_employee(
        "E002", "Omar", "Cashier", 3800
    )

    shifts = ShiftService(ShiftRepository(db_path))

    return employees, shifts


def test_schedule_shift(setup):
    _, shifts = setup

    shift_id = shifts.schedule_shift(
        "E001",
        "2026-12-01T06:00+02:00",
        "2026-12-01T14:00+02:00"
    )

    shift = shifts.get_shift(shift_id)

    assert shift.employee_code == "E001"
    assert shift.duration_hours == 8
    assert shift.estimated_pay_agorot == 32000
    assert shift.status == "Scheduled"


def test_overnight_shift(setup):
    _, shifts = setup

    shift_id = shifts.schedule_shift(
        "E001",
        "2026-12-01T22:00+02:00",
        "2026-12-02T06:00+02:00"
    )

    assert shifts.get_shift(shift_id).duration_hours == 8


def test_overlapping_shift(setup):
    _, shifts = setup

    shifts.schedule_shift(
        "E001",
        "2026-12-01T06:00+02:00",
        "2026-12-01T14:00+02:00"
    )

    with pytest.raises(ValueError, match="Overlapping"):
        shifts.schedule_shift(
            "E001",
            "2026-12-01T12:00+02:00",
            "2026-12-01T20:00+02:00"
        )

    assert len(shifts.list_shifts()) == 1


def test_adjacent_shifts(setup):
    _, shifts = setup

    shifts.schedule_shift(
        "E001",
        "2026-12-01T06:00+02:00",
        "2026-12-01T14:00+02:00"
    )

    shifts.schedule_shift(
        "E001",
        "2026-12-01T14:00+02:00",
        "2026-12-01T22:00+02:00"
    )

    assert len(shifts.list_shifts()) == 2


def test_different_employees(setup):
    _, shifts = setup

    for code in ("E001", "E002"):
        shifts.schedule_shift(
            code,
            "2026-12-01T06:00+02:00",
            "2026-12-01T14:00+02:00"
        )

    assert len(shifts.list_shifts()) == 2
    assert len(shifts.list_shifts("E001")) == 1


def test_inactive_employee(setup):
    employees, shifts = setup

    employees.deactivate_employee("E001")

    with pytest.raises(ValueError, match="inactive"):
        shifts.schedule_shift(
            "E001",
            "2026-12-01T06:00+02:00",
            "2026-12-01T14:00+02:00"
        )


def test_missing_employee(setup):
    _, shifts = setup

    with pytest.raises(LookupError):
        shifts.schedule_shift(
            "E999",
            "2026-12-01T06:00+02:00",
            "2026-12-01T14:00+02:00"
        )


@pytest.mark.parametrize("start,end", [
    (
        "invalid",
        "2026-12-01T14:00+02:00"
    ),
    (
        "2026-12-01T14:00+02:00",
        "2026-12-01T06:00+02:00"
    ),
    (
        "2026-12-01T06:00",
        "2026-12-01T14:00"
    )
])
def test_invalid_shift_time(setup, start, end):
    _, shifts = setup

    with pytest.raises(ValueError):
        shifts.schedule_shift("E001", start, end)


def test_cancel_shift(setup):
    _, shifts = setup

    shift_id = shifts.schedule_shift(
        "E001",
        "2026-12-01T06:00+02:00",
        "2026-12-01T14:00+02:00"
    )

    shifts.cancel_shift(shift_id)

    shift = shifts.get_shift(shift_id)

    assert shift.status == "Cancelled"
    assert shift.estimated_pay_agorot == 0

    shifts.schedule_shift(
        "E001",
        "2026-12-01T06:00+02:00",
        "2026-12-01T14:00+02:00"
    )

    assert len(shifts.list_shifts()) == 2


def test_historical_hourly_rate(setup):
    employees, shifts = setup

    shift_id = shifts.schedule_shift(
        "E001",
        "2026-12-01T06:00+02:00",
        "2026-12-01T14:00+02:00"
    )

    employees.update_employee(
        "E001", "Ahmad", "Cashier", 5000
    )

    shift = shifts.get_shift(shift_id)

    assert shift.hourly_rate_agorot == 4000
    assert shift.estimated_pay_agorot == 32000
