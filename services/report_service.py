from calendar import monthrange
from datetime import date, datetime, timedelta, timezone
from zoneinfo import ZoneInfo

from models.report import DailyReport, ReportSummary
from repositories.report_repository import ReportRepository


class ReportService:

    def __init__(self, repository: ReportRepository):
        self.repository = repository
        self.timezone = ZoneInfo("Asia/Jerusalem")

    @staticmethod
    def _parse_date(value):
        if not isinstance(value, str):
            raise ValueError("Invalid date")

        try:
            parsed = date.fromisoformat(value)

        except ValueError as error:
            raise ValueError("Invalid date") from error

        if parsed.isoformat() != value:
            raise ValueError("Use YYYY-MM-DD format")

        if not 1900 <= parsed.year <= 9998:
            raise ValueError("Invalid year")

        return parsed

    def _utc_boundary(self, day):
        local = datetime(
            day.year,
            day.month,
            day.day,
            tzinfo=self.timezone
        )

        return local.astimezone(timezone.utc).strftime(
            "%Y-%m-%d %H:%M:%S"
        )

    def _local_date(self, timestamp):
        dt = datetime.fromisoformat(timestamp)

        dt = dt.replace(tzinfo=timezone.utc)

        return dt.astimezone(
            self.timezone
        ).date().isoformat()

    def generate_report(self, start_date, end_date):
        start = self._parse_date(start_date)
        end = self._parse_date(end_date)

        if end < start:
            raise ValueError("Invalid date range")

        days = (end - start).days + 1

        if days > 366:
            raise ValueError(
                "Report cannot exceed 366 days"
            )

        start_utc = self._utc_boundary(start)

        end_utc = self._utc_boundary(
            end + timedelta(days=1)
        )

        store, fuel, purchases, top_products = (
            self.repository.get_report_data(
                start_utc, end_utc
            )
        )

        daily = {}

        for offset in range(days):
            current = start + timedelta(days=offset)

            daily[current.isoformat()] = {
                "store_revenue_agorot": 0,
                "fuel_revenue_agorot": 0,
                "fuel_volume_ml": 0,
                "store_transactions": 0,
                "fuel_transactions": 0,
                "purchase_cost_agorot": 0
            }

        for sale in store:
            day = self._local_date(
                sale["sale_date"]
            )

            daily[day]["store_revenue_agorot"] += (
                sale["total_agorot"]
            )

            daily[day]["store_transactions"] += 1

        for sale in fuel:
            day = self._local_date(
                sale["sale_date"]
            )

            daily[day]["fuel_revenue_agorot"] += (
                sale["total_agorot"]
            )

            daily[day]["fuel_volume_ml"] += (
                sale["volume_ml"]
            )

            daily[day]["fuel_transactions"] += 1

        for purchase in purchases:
            day = self._local_date(
                purchase["received_at"]
            )

            daily[day]["purchase_cost_agorot"] += (
                purchase["total_agorot"]
            )

        reports = tuple(
            DailyReport(date=day, **values)
            for day, values in sorted(daily.items())
        )

        return ReportSummary(
            start_date=start_date,
            end_date=end_date,
            daily_reports=reports,
            top_products=tuple(top_products)
        )

    def monthly_report(self, year, month):
        if type(year) is not int or not 1900 <= year <= 9998:
            raise ValueError("Invalid year")

        if type(month) is not int or not 1 <= month <= 12:
            raise ValueError("Invalid month")

        last_day = monthrange(year, month)[1]

        return self.generate_report(
            f"{year:04d}-{month:02d}-01",
            f"{year:04d}-{month:02d}-{last_day:02d}"
        )
