import sqlite3

from models.employee import Employee
from repositories.employee_repository import EmployeeRepository


class EmployeeService:

    def __init__(self, repository: EmployeeRepository):
        self.repository = repository

    @staticmethod
    def _validate_code(employee_code):
        if (
            not isinstance(employee_code, str)
            or not employee_code.strip()
        ):
            raise ValueError("Employee code is required")

        return employee_code.strip()

    def add_employee(
        self,
        employee_code: str,
        name: str,
        role: str,
        hourly_rate_agorot: int
    ):
        employee = Employee(
            employee_code,
            name,
            role,
            hourly_rate_agorot
        )

        try:
            return self.repository.add(employee)

        except sqlite3.IntegrityError as error:
            if error.sqlite_errorcode == sqlite3.SQLITE_CONSTRAINT_UNIQUE:
                raise ValueError("Employee code already exists") from error

            raise

    def find_employee(self, employee_code: str):
        employee_code = self._validate_code(employee_code)

        return self.repository.get_by_code(employee_code)

    def list_employees(self, include_inactive=False):
        return self.repository.get_all(include_inactive)

    def update_employee(
        self,
        employee_code: str,
        name: str,
        role: str,
        hourly_rate_agorot: int
    ):
        employee = Employee(
            employee_code,
            name,
            role,
            hourly_rate_agorot
        )

        self.repository.update(employee)

    def deactivate_employee(self, employee_code: str):
        employee_code = self._validate_code(employee_code)

        self.repository.set_active(employee_code, False)

    def activate_employee(self, employee_code: str):
        employee_code = self._validate_code(employee_code)

        self.repository.set_active(employee_code, True)
