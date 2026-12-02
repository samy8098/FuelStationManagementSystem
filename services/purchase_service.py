import sqlite3

from models.purchase import Supplier
from repositories.purchase_repository import PurchaseRepository


class PurchaseService:

    def __init__(self, repository: PurchaseRepository):
        self.repository = repository

    @staticmethod
    def _text(value, required=True):
        if not isinstance(value, str):
            raise ValueError("Expected text")

        value = value.strip()

        if required and not value:
            raise ValueError("Text field is required")

        return value

    @staticmethod
    def _integer(value, minimum, maximum):
        if (
            type(value) is not int
            or not minimum <= value <= maximum
        ):
            raise ValueError("Invalid integer value")

    def add_supplier(
        self, supplier_code, name,
        phone="", email=""
    ):
        supplier = Supplier(
            self._text(supplier_code),
            self._text(name),
            self._text(phone, False),
            self._text(email, False)
        )

        try:
            return self.repository.add_supplier(supplier)

        except sqlite3.IntegrityError as error:
            if error.sqlite_errorcode == sqlite3.SQLITE_CONSTRAINT_UNIQUE:
                raise ValueError(
                    "Supplier code already exists"
                ) from error

            raise

    def list_suppliers(self):
        return self.repository.get_suppliers()

    def create_order(self, supplier_code, items):
        supplier_code = self._text(supplier_code)

        if not isinstance(items, dict) or not items:
            raise ValueError("Order cannot be empty")

        validated = {}

        for sku, details in items.items():
            sku = self._text(sku)

            if (
                not isinstance(details, tuple)
                or len(details) != 2
            ):
                raise ValueError("Invalid order item")

            quantity, cost = details

            self._integer(quantity, 1, 1000000000)
            self._integer(cost, 0, 1000000)

            if sku in validated:
                raise ValueError("Duplicate order item")

            validated[sku] = (quantity, cost)

        return self.repository.create_order(
            supplier_code,
            validated
        )

    def get_order(self, order_id):
        self._integer(order_id, 1, 2**63 - 1)

        return self.repository.get_order(order_id)

    def list_orders(self):
        return self.repository.get_orders()

    def receive_order(self, order_id):
        self._integer(order_id, 1, 2**63 - 1)

        self.repository.receive_order(order_id)

    def cancel_order(self, order_id):
        self._integer(order_id, 1, 2**63 - 1)

        self.repository.cancel_order(order_id)
