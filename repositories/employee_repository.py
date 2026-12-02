from contextlib import closing

from database.db import connect, DEFAULT_DB
from models.employee import Employee


class EmployeeRepository:

    def __init__(self, db_path=DEFAULT_DB):
        self.db_path = db_path

    @staticmethod
    def _to_employee(row):
        return Employee(
            employee_code=row["employee_code"],
            name=row["name"],
            role=row["role"],
            hourly_rate_agorot=row["hourly_rate_agorot"],
            active=bool(row["active"])
        )

    def add(self, employee: Employee):
        with closing(connect(self.db_path)) as conn:
            with conn:
                cursor = conn.execute("""
                    INSERT INTO Employees
                    (employee_code, name, role,
                     hourly_rate_agorot, active)
                    VALUES (?, ?, ?, ?, ?)
                """, (
                    employee.employee_code,
                    employee.name,
                    employee.role,
                    employee.hourly_rate_agorot,
                    int(employee.active)
                ))

                return cursor.lastrowid

    def get_by_code(self, employee_code: str):
        with closing(connect(self.db_path)) as conn:
            row = conn.execute("""
                SELECT * FROM Employees
                WHERE employee_code = ?
            """, (employee_code,)).fetchone()

            if row is None:
                return None

            return self._to_employee(row)

    def get_all(self, include_inactive=False):
        with closing(connect(self.db_path)) as conn:
            rows = conn.execute("""
                SELECT * FROM Employees
                WHERE active = 1 OR ? = 1
                ORDER BY name, employee_code
            """, (int(include_inactive),)).fetchall()

            return [
                self._to_employee(row)
                for row in rows
            ]

    def update(self, employee: Employee):
        with closing(connect(self.db_path)) as conn:
            with conn:
                cursor = conn.execute("""
                    UPDATE Employees
                    SET name = ?,
                        role = ?,
                        hourly_rate_agorot = ?
                    WHERE employee_code = ?
                """, (
                    employee.name,
                    employee.role,
                    employee.hourly_rate_agorot,
                    employee.employee_code
                ))

                if cursor.rowcount == 0:
                    raise LookupError("Employee not found")

    def set_active(self, employee_code: str, active: bool):
        with closing(connect(self.db_path)) as conn:
            with conn:
                cursor = conn.execute("""
                    UPDATE Employees
                    SET active = ?
                    WHERE employee_code = ?
                """, (
                    int(active),
                    employee_code
                ))

                if cursor.rowcount == 0:
                    raise LookupError("Employee not found")
