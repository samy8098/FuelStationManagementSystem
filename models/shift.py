from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True)
class Shift:
    shift_id: int
    employee_code: str
    start_utc: str
    end_utc: str
    hourly_rate_agorot: int
    status: str

    @property
    def duration_minutes(self) -> int:
        start = datetime.fromisoformat(self.start_utc)
        end = datetime.fromisoformat(self.end_utc)

        return int((end - start).total_seconds() // 60)

    @property
    def duration_hours(self) -> float:
        return self.duration_minutes / 60

    @property
    def estimated_pay_agorot(self) -> int:
        if self.status == "Cancelled":
            return 0

        return (
            self.duration_minutes
            * self.hourly_rate_agorot + 30
        ) // 60
