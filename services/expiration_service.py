import sqlite3

from datetime import date, datetime
from zoneinfo import ZoneInfo

from repositories.expiration_repository import (
    ExpirationRepository
)


class ExpirationService:

    def __init__(self, repository: ExpirationRepository):
        self.repository = repository
        self.timezone = ZoneInfo("Asia/Jerusalem")

    @staticmethod
    def _text(value):
        if not isinstance(value, str) or not value.strip():
            raise ValueError("Text field is required")

        return value.strip()

    @staticmethod
    def _validate_id(batch_id):
        if type(batch_id) is not int or batch_id <= 0:
            raise ValueError("Invalid batch ID")

    @staticmethod
    def _validate_date(value):
        if not isinstance(value, str):
            raise ValueError("Invalid expiration date")

        try:
            parsed = date.fromisoformat(value)

        except ValueError as error:
            raise ValueError(
                "Invalid expiration date"
            ) from error

        if parsed.isoformat() != value:
            raise ValueError(
                "Use YYYY-MM-DD date format"
            )

        return parsed.isoformat()

    def today(self):
        return datetime.now(self.timezone).date()

    def add_batch(self, sku, batch_code, expiry_date):
        sku = self._text(sku)
        batch_code = self._text(batch_code)
        expiry_date = self._validate_date(expiry_date)

        try:
            return self.repository.add_batch(
                sku, batch_code, expiry_date
            )

        except sqlite3.IntegrityError as error:
            if error.sqlite_errorcode == (
                sqlite3.SQLITE_CONSTRAINT_UNIQUE
            ):
                raise ValueError(
                    "Batch already exists"
                ) from error

            raise

    def get_batch(self, batch_id):
        self._validate_id(batch_id)

        return self.repository.get_batch(batch_id)

    def list_batches(self, include_resolved=False):
        return self.repository.get_all(
            include_resolved
        )

    def get_alerts(self, warning_days=7, today=None):
        if (
            type(warning_days) is not int
            or warning_days < 0
        ):
            raise ValueError("Invalid warning period")

        if today is None:
            today = self.today()

        if type(today) is not date:
            raise ValueError("Invalid reference date")

        return [
            batch for batch in self.list_batches()
            if batch.days_remaining(today) <= warning_days
        ]

    def resolve_batch(self, batch_id):
        self._validate_id(batch_id)

        self.repository.resolve_batch(batch_id)
