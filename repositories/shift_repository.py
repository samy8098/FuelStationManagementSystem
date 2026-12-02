from contextlib import closing

from database.db import connect, DEFAULT_DB
from models.shift import Shift


class ShiftRepository:

    def __init__(self, db_path=DEFAULT_DB):
        self.db_path = db_path

    @staticmethod
    def _to_shift(row):
        return Shift(
            shift_id=row["shift_id"],
            employee_code=row["employee_code"],
            start_utc=row["start_utc"],
            end_utc=row["end_utc"],
            hourly_rate_agorot=row["hourly_rate_agorot"],
            status=row["status"]
        )

    def add(self, employee_code, start_utc, end_utc):
        with closing(connect(self.db_path)) as conn:
            with conn:
                conn.execute("BEGIN IMMEDIATE")

                employee = conn.execute("""
                    SELECT * FROM Employees
                    WHERE employee_code = ?
                """, (employee_code,)).fetchone()

                if employee is None:
                    raise LookupError("Employee not found")

                if not employee["active"]:
                    raise ValueError("Employee is inactive")

                overlapping = conn.execute("""
                    SELECT shift_id FROM Shifts
                    WHERE employee_id = ?
                    AND status = 'Scheduled'
                    AND start_utc < ?
                    AND end_utc > ?
                """, (
                    employee["employee_id"],
                    end_utc,
                    start_utc
                )).fetchone()

                if overlapping is not None:
                    raise ValueError("Overlapping shift")

                cursor = conn.execute("""
                    INSERT INTO Shifts
                    (employee_id, start_utc, end_utc,
                     hourly_rate_agorot)
                    VALUES (?, ?, ?, ?)
                """, (
                    employee["employee_id"],
                    start_utc,
                    end_utc,
                    employee["hourly_rate_agorot"]
                ))

                return cursor.lastrowid

    def get_by_id(self, shift_id):
        with closing(connect(self.db_path)) as conn:
            row = conn.execute("""
                SELECT Shifts.*, Employees.employee_code
                FROM Shifts
                INNER JOIN Employees
                ON Shifts.employee_id = Employees.employee_id
                WHERE shift_id = ?
            """, (shift_id,)).fetchone()

            if row is None:
                return None

            return self._to_shift(row)

    def get_all(self, employee_code=None):
        with closing(connect(self.db_path)) as conn:
            rows = conn.execute("""
                SELECT Shifts.*, Employees.employee_code
                FROM Shifts
                INNER JOIN Employees
                ON Shifts.employee_id = Employees.employee_id
                WHERE (? IS NULL OR employee_code = ?)
                ORDER BY start_utc, shift_id
            """, (
                employee_code,
                employee_code
            )).fetchall()

            return [
                self._to_shift(row)
                for row in rows
            ]

    def cancel(self, shift_id):
        with closing(connect(self.db_path)) as conn:
            with conn:
                cursor = conn.execute("""
                    UPDATE Shifts
                    SET status = 'Cancelled'
                    WHERE shift_id = ?
                """, (shift_id,))

                if cursor.rowcount == 0:
                    raise LookupError("Shift not found")
