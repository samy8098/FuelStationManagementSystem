from datetime import datetime, timezone
from zoneinfo import ZoneInfo

from models.performance import PerformanceMetric
from repositories.performance_repository import (
    PerformanceRepository
)


class PerformanceService:

    METRICS = (
        "STORE_REVENUE",
        "FUEL_VOLUME",
        "COFFEE_UNITS",
        "PASTRY_UNITS",
        "COFFEE_PASTRY_RATE"
    )

    CATEGORIES = (
        "Coffee",
        "Pastry",
        "Other"
    )

    def __init__(self, repository: PerformanceRepository):
        self.repository = repository
        self.timezone = ZoneInfo("Asia/Jerusalem")

    @staticmethod
    def _validate_month(year, month):
        if type(year) is not int or not 1900 <= year <= 9998:
            raise ValueError("Invalid year")

        if type(month) is not int or not 1 <= month <= 12:
            raise ValueError("Invalid month")

        return f"{year:04d}-{month:02d}"

    @staticmethod
    def _validate_sku(sku):
        if not isinstance(sku, str) or not sku.strip():
            raise ValueError("Invalid SKU")

        return sku.strip()

    def set_category(self, sku, category):
        sku = self._validate_sku(sku)

        if category not in self.CATEGORIES:
            raise ValueError("Invalid category")

        self.repository.set_category(sku, category)

    def get_category(self, sku):
        return self.repository.get_category(
            self._validate_sku(sku)
        )

    def set_target(self, year, month, metric, value):
        month_key = self._validate_month(year, month)

        if metric not in self.METRICS:
            raise ValueError("Invalid metric")

        if (
            type(value) is not int
            or not 1 <= value <= 2**63 - 1
        ):
            raise ValueError("Invalid target value")

        if metric == "COFFEE_PASTRY_RATE" and value > 10000:
            raise ValueError("Rate cannot exceed 100%")

        self.repository.set_target(
            month_key, metric, value
        )

    def monthly_report(self, year, month):
        month_key = self._validate_month(year, month)

        start = datetime(
            year, month, 1,
            tzinfo=self.timezone
        )

        if month == 12:
            end = datetime(
                year + 1, 1, 1,
                tzinfo=self.timezone
            )
        else:
            end = datetime(
                year, month + 1, 1,
                tzinfo=self.timezone
            )

        start = start.astimezone(timezone.utc).strftime(
            "%Y-%m-%d %H:%M:%S"
        )

        end = end.astimezone(timezone.utc).strftime(
            "%Y-%m-%d %H:%M:%S"
        )

        actual, targets = self.repository.get_month_data(
            month_key, start, end
        )

        return [
            PerformanceMetric(
                metric=metric,
                actual_value=actual[metric],
                target_value=targets.get(metric)
            )
            for metric in self.METRICS
        ]
