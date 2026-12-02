import pytest

from database.db import initialize_database
from repositories.employee_repository import EmployeeRepository
from repositories.shift_repository import ShiftRepository
from services.employee_service import EmployeeService
from services.shift_service import ShiftService
from services.payroll_service import PayrollService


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

    repository = ShiftRepository(db_path)

    return (
        employees,
        ShiftService(repository),
        PayrollService(repository)
    )


def test_monthly_hours(setup):
    _, shifts, payroll = setup

    for day in (1, 2, 3):
        shifts.schedule_shift(
            "E001",
            f"2026-12-{day:02d}T06:00+02:00",
            f"2026-12-{day:02d}T14:00+02:00"
        )

    result = payroll.monthly_summary(2026, 12)

    assert result[0].total_hours == 24
    assert result[0].total_pay_agorot == 96000
    assert result[0].shift_count == 3


def test_multiple_employees(setup):
    _, shifts, payroll = setup

    for code in ("E001", "E002"):
        shifts.schedule_shift(
            code,
            "2026-12-01T06:00+02:00",
            "2026-12-01T14:00+02:00"
        )

    result = payroll.monthly_summary(2026, 12)

    assert len(result) == 2
    assert result[0].total_pay_agorot == 32000
    assert result[1].total_pay_agorot == 30400


def test_cancelled_shift(setup):
    _, shifts, payroll = setup

    shift_id = shifts.schedule_shift(
        "E001",
        "2026-12-01T06:00+02:00",
        "2026-12-01T14:00+02:00"
    )

    shifts.cancel_shift(shift_id)

    assert payroll.monthly_summary(2026, 12) == []


def test_cross_month_shift(setup):
    _, shifts, payroll = setup

    shifts.schedule_shift(
        "E001",
        "2026-12-31T22:00+02:00",
        "2027-01-01T06:00+02:00"
    )

    december = payroll.monthly_summary(2026, 12)
    january = payroll.monthly_summary(2027, 1)

    assert december[0].total_hours == 2
    assert december[0].total_pay_agorot == 8000

    assert january[0].total_hours == 6
    assert january[0].total_pay_agorot == 24000


def test_empty_month(setup):
    _, _, payroll = setup

    assert payroll.monthly_summary(2026, 12) == []


def test_historical_rate(setup):
    employees, shifts, payroll = setup

    shifts.schedule_shift(
        "E001",
        "2026-12-01T06:00+02:00",
        "2026-12-01T14:00+02:00"
    )

    employees.update_employee(
        "E001", "Ahmad", "Cashier", 5000
    )

    result = payroll.monthly_summary(2026, 12)

    assert result[0].total_pay_agorot == 32000


def test_fractional_hours(setup):
    _, shifts, payroll = setup

    shifts.schedule_shift(
        "E001",
        "2026-12-01T06:00+02:00",
        "2026-12-01T13:30+02:00"
    )

    result = payroll.monthly_summary(2026, 12)

    assert result[0].total_hours == 7.5
    assert result[0].total_pay_agorot == 30000


def test_invalid_month(setup):
    _, _, payroll = setup

    with pytest.raises(ValueError):
        payroll.monthly_summary(2026, 13)
