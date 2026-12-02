from datetime import datetime, timezone

from repositories.shift_repository import ShiftRepository


class ShiftService:

    def __init__(self, repository: ShiftRepository):
        self.repository = repository

    @staticmethod
    def _normalize_datetime(value):
        if not isinstance(value, str):
            raise ValueError("Invalid date and time")

        try:
            dt = datetime.fromisoformat(value)
        except ValueError as error:
            raise ValueError("Invalid date and time") from error

        if dt.utcoffset() is None:
            raise ValueError("Timezone offset is required")

        if dt.second != 0 or dt.microsecond != 0:
            raise ValueError("Use minute precision")

        return dt.astimezone(timezone.utc).isoformat(
            timespec="minutes"
        )

    def schedule_shift(
        self,
        employee_code: str,
        start: str,
        end: str
    ):
        if (
            not isinstance(employee_code, str)
            or not employee_code.strip()
        ):
            raise ValueError("Employee code is required")

        start_utc = self._normalize_datetime(start)
        end_utc = self._normalize_datetime(end)

        if end_utc <= start_utc:
            raise ValueError("Shift end must be after start")

        return self.repository.add(
            employee_code.strip(),
            start_utc,
            end_utc
        )

    def get_shift(self, shift_id: int):
        if type(shift_id) is not int or shift_id <= 0:
            raise ValueError("Invalid shift ID")

        return self.repository.get_by_id(shift_id)

    def list_shifts(self, employee_code=None):
        return self.repository.get_all(employee_code)

    def cancel_shift(self, shift_id: int):
        if type(shift_id) is not int or shift_id <= 0:
            raise ValueError("Invalid shift ID")

        self.repository.cancel(shift_id)
