from contextlib import closing

from database.db import connect, DEFAULT_DB
from models.sale import Sale, SaleItem


class SaleRepository:

    def __init__(self, db_path=DEFAULT_DB):
        self.db_path = db_path

    def complete_sale(self, cart: dict[str, int]) -> Sale:
        with closing(connect(self.db_path)) as conn:
            with conn:
                conn.execute("BEGIN IMMEDIATE")

                items = []

                for sku, quantity in cart.items():
                    row = conn.execute("""
                        SELECT * FROM Products
                        WHERE sku = ?
                    """, (sku,)).fetchone()

                    if row is None:
                        raise LookupError(
                            f"Product not found: {sku}"
                        )

                    if quantity > row["quantity"]:
                        raise ValueError(
                            f"Insufficient stock: {sku}"
                        )

                    items.append(SaleItem(
                        product_id=row["product_id"],
                        sku=row["sku"],
                        quantity=quantity,
                        unit_price_agorot=row["price_agorot"]
                    ))

                total = sum(
                    item.total_agorot for item in items
                )

                if total > 2**63 - 1:
                    raise ValueError("Sale total is too large")

                cursor = conn.execute("""
                    INSERT INTO Sales (total_agorot)
                    VALUES (?)
                """, (total,))

                sale_id = cursor.lastrowid

                for item in items:
                    cursor = conn.execute("""
                        UPDATE Products
                        SET quantity = quantity - ?
                        WHERE product_id = ?
                        AND quantity >= ?
                    """, (
                        item.quantity,
                        item.product_id,
                        item.quantity
                    ))

                    if cursor.rowcount != 1:
                        raise ValueError("Stock update failed")

                    conn.execute("""
                        INSERT INTO SaleItems
                        (sale_id, product_id, quantity,
                         unit_price_agorot)
                        VALUES (?, ?, ?, ?)
                    """, (
                        sale_id,
                        item.product_id,
                        item.quantity,
                        item.unit_price_agorot
                    ))

                row = conn.execute("""
                    SELECT sale_date FROM Sales
                    WHERE sale_id = ?
                """, (sale_id,)).fetchone()

                return Sale(
                    sale_id,
                    row["sale_date"],
                    tuple(items)
                )

    def get_sale(self, sale_id: int):
        with closing(connect(self.db_path)) as conn:
            row = conn.execute("""
                SELECT * FROM Sales
                WHERE sale_id = ?
            """, (sale_id,)).fetchone()

            if row is None:
                return None

            rows = conn.execute("""
                SELECT SaleItems.*, Products.sku
                FROM SaleItems
                INNER JOIN Products
                ON SaleItems.product_id = Products.product_id
                WHERE sale_id = ?
                ORDER BY item_id
            """, (sale_id,)).fetchall()

            items = tuple(
                SaleItem(
                    item["product_id"],
                    item["sku"],
                    item["quantity"],
                    item["unit_price_agorot"]
                )
                for item in rows
            )

            return Sale(
                row["sale_id"],
                row["sale_date"],
                items
            )
