from dataclasses import dataclass
from datetime import date


@dataclass(frozen=True)
class ProductBatch:
    batch_id: int
    sku: str
    product_name: str
    batch_code: str
    expiry_date: str
    resolved: bool
    resolved_at: str | None

    def days_remaining(self, today: date) -> int:
        expiry = date.fromisoformat(self.expiry_date)

        return (expiry - today).days

    def status(
        self, today: date, warning_days: int = 7
    ) -> str:

        if self.resolved:
            return "Resolved"

        days = self.days_remaining(today)

        if days < 0:
            return "Expired"

        if days == 0:
            return "Expires Today"

        if days <= warning_days:
            return "Expiring Soon"

        return "Valid"
