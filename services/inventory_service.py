import sqlite3

from models.product import Product
from repositories.product_repository import ProductRepository


class InventoryService:

    def __init__(self, repository: ProductRepository):
        self.repository = repository

    @staticmethod
    def _validate_text(value):
        if not isinstance(value, str) or not value.strip():
            raise ValueError("Text field cannot be empty")

        return value.strip()

    @staticmethod
    def _validate_number(value):
        if type(value) is not int or value < 0:
            raise ValueError("Expected a non-negative integer")

    def add_product(
        self,
        sku: str,
        name: str,
        price_agorot: int,
        quantity: int,
        min_stock: int
    ):
        sku = self._validate_text(sku)
        name = self._validate_text(name)

        self._validate_number(price_agorot)
        self._validate_number(quantity)
        self._validate_number(min_stock)

        product = Product(
            sku,
            name,
            price_agorot,
            quantity,
            min_stock
        )

        try:
            return self.repository.add(product)

        except sqlite3.IntegrityError as error:
            if error.sqlite_errorcode == sqlite3.SQLITE_CONSTRAINT_UNIQUE:
                raise ValueError("Product SKU already exists") from error

            raise

    def find_product(self, sku: str):
        sku = self._validate_text(sku)

        return self.repository.get_by_sku(sku)

    def list_products(self):
        return self.repository.get_all()

    def search_products(self, keyword: str):
        return self.repository.search(keyword.strip())

    def update_product(
        self,
        sku: str,
        name: str,
        price_agorot: int,
        min_stock: int
    ):
        sku = self._validate_text(sku)
        name = self._validate_text(name)

        self._validate_number(price_agorot)
        self._validate_number(min_stock)

        self.repository.update_details(
            sku,
            name,
            price_agorot,
            min_stock
        )

    def adjust_stock(self, sku: str, amount: int):
        sku = self._validate_text(sku)

        if type(amount) is not int or amount == 0:
            raise ValueError("Invalid stock adjustment")

        self.repository.adjust_stock(sku, amount)

    def get_low_stock(self):
        return self.repository.get_low_stock()