from dataclasses import dataclass
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

from repositories.shift_repository import ShiftRepository


@dataclass(frozen=True)
class PayrollSummary:
    employee_code: str
    total_minutes: int
    total_pay_agorot: int
    shift_count: int

    @property
    def total_hours(self) -> float:
        return self.total_minutes / 60


class PayrollService:

    def __init__(self, repository: ShiftRepository):
        self.repository = repository
        self.local_timezone = ZoneInfo("Asia/Jerusalem")

    def monthly_summary(self, year: int, month: int):
        if type(year) is not int or not 1 <= year <= 9998:
            raise ValueError("Invalid year")

        if type(month) is not int or not 1 <= month <= 12:
            raise ValueError("Invalid month")

        month_start = datetime(
            year, month, 1,
            tzinfo=self.local_timezone
        )

        if month == 12:
            month_end = datetime(
                year + 1, 1, 1,
                tzinfo=self.local_timezone
            )
        else:
            month_end = datetime(
                year, month + 1, 1,
                tzinfo=self.local_timezone
            )

        month_start = month_start.astimezone(timezone.utc)
        month_end = month_end.astimezone(timezone.utc)

        totals = {}

        for shift in self.repository.get_all():

            if shift.status == "Cancelled":
                continue

            start = datetime.fromisoformat(shift.start_utc)
            end = datetime.fromisoformat(shift.end_utc)

            effective_start = max(start, month_start)
            effective_end = min(end, month_end)

            if effective_end <= effective_start:
                continue

            minutes = int(
                (effective_end - effective_start)
                .total_seconds() // 60
            )

            pay = (
                minutes * shift.hourly_rate_agorot + 30
            ) // 60

            if shift.employee_code not in totals:
                totals[shift.employee_code] = {
                    "minutes": 0,
                    "pay": 0,
                    "count": 0
                }

            record = totals[shift.employee_code]

            record["minutes"] += minutes
            record["pay"] += pay
            record["count"] += 1

        return [
            PayrollSummary(
                employee_code=code,
                total_minutes=record["minutes"],
                total_pay_agorot=record["pay"],
                shift_count=record["count"]
            )
            for code, record in sorted(totals.items())
        ]
