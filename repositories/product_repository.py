from contextlib import closing

from database.db import connect, DEFAULT_DB
from models.product import Product


class ProductRepository:

    def __init__(self, db_path=DEFAULT_DB):
        self.db_path = db_path

    @staticmethod
    def _to_product(row):
        return Product(
            row["sku"],
            row["name"],
            row["price_agorot"],
            row["quantity"],
            row["min_stock"]
        )

    def add(self, product: Product):
        with closing(connect(self.db_path)) as conn:
            with conn:
                cursor = conn.execute("""
                    INSERT INTO Products
                    (sku, name, price_agorot,
                     quantity, min_stock)
                    VALUES (?, ?, ?, ?, ?)
                """, (
                    product.sku,
                    product.name,
                    product.price_agorot,
                    product.quantity,
                    product.min_stock
                ))

                return cursor.lastrowid

    def get_by_sku(self, sku: str):
        with closing(connect(self.db_path)) as conn:
            row = conn.execute("""
                SELECT * FROM Products
                WHERE sku = ?
            """, (sku.strip(),)).fetchone()

            if row is None:
                return None

            return self._to_product(row)

    def get_all(self):
        with closing(connect(self.db_path)) as conn:
            rows = conn.execute("""
                SELECT * FROM Products
                ORDER BY name, sku
            """).fetchall()

            return [
                self._to_product(row)
                for row in rows
            ]

    def search(self, keyword: str):
        with closing(connect(self.db_path)) as conn:
            rows = conn.execute("""
                SELECT * FROM Products
                WHERE instr(lower(name), lower(?)) > 0
                   OR instr(lower(sku), lower(?)) > 0
                ORDER BY name, sku
            """, (keyword, keyword)).fetchall()

            return [
                self._to_product(row)
                for row in rows
            ]

    def update_details(
        self,
        sku: str,
        name: str,
        price_agorot: int,
        min_stock: int
    ):
        product = Product(
            sku, name, price_agorot, 0, min_stock
        )

        with closing(connect(self.db_path)) as conn:
            with conn:
                cursor = conn.execute("""
                    UPDATE Products
                    SET name = ?,
                        price_agorot = ?,
                        min_stock = ?
                    WHERE sku = ?
                """, (
                    product.name,
                    product.price_agorot,
                    product.min_stock,
                    product.sku
                ))

                if cursor.rowcount == 0:
                    raise LookupError("Product not found")

    def adjust_stock(self, sku: str, amount: int):
        if type(amount) is not int or amount == 0:
            raise ValueError("Invalid stock adjustment")

        with closing(connect(self.db_path)) as conn:
            with conn:
                cursor = conn.execute("""
                    UPDATE Products
                    SET quantity = quantity + ?
                    WHERE sku = ?
                    AND quantity + ? >= 0
                """, (amount, sku.strip(), amount))

                if cursor.rowcount == 0:
                    row = conn.execute("""
                        SELECT sku FROM Products
                        WHERE sku = ?
                    """, (sku.strip(),)).fetchone()

                    if row is None:
                        raise LookupError("Product not found")

                    raise ValueError("Insufficient stock")

    def get_low_stock(self):
        with closing(connect(self.db_path)) as conn:
            rows = conn.execute("""
                SELECT * FROM Products
                WHERE quantity <= min_stock
                ORDER BY quantity, sku
            """).fetchall()

            return [
                self._to_product(row)
                for row in rows
            ]