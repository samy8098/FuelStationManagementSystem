from contextlib import closing

from database.db import connect, DEFAULT_DB
from models.purchase import (
    Supplier,
    PurchaseOrder,
    PurchaseOrderItem
)


class PurchaseRepository:

    def __init__(self, db_path=DEFAULT_DB):
        self.db_path = db_path

    def add_supplier(self, supplier: Supplier):
        with closing(connect(self.db_path)) as conn:
            with conn:
                cursor = conn.execute("""
                    INSERT INTO Suppliers
                    (supplier_code, name, phone, email)
                    VALUES (?, ?, ?, ?)
                """, (
                    supplier.supplier_code,
                    supplier.name,
                    supplier.phone,
                    supplier.email
                ))

                return cursor.lastrowid

    def get_suppliers(self):
        with closing(connect(self.db_path)) as conn:
            rows = conn.execute("""
                SELECT supplier_code, name, phone, email
                FROM Suppliers
                ORDER BY name, supplier_code
            """).fetchall()

            return [
                Supplier(**dict(row))
                for row in rows
            ]

    def create_order(self, supplier_code, items):
        with closing(connect(self.db_path)) as conn:
            with conn:
                conn.execute("BEGIN IMMEDIATE")

                supplier = conn.execute("""
                    SELECT supplier_id FROM Suppliers
                    WHERE supplier_code = ?
                """, (supplier_code,)).fetchone()

                if supplier is None:
                    raise LookupError("Supplier not found")

                order_items = []

                for sku, (quantity, cost) in items.items():
                    product = conn.execute("""
                        SELECT product_id FROM Products
                        WHERE sku = ?
                    """, (sku,)).fetchone()

                    if product is None:
                        raise LookupError(
                            f"Product not found: {sku}"
                        )

                    order_items.append(
                        PurchaseOrderItem(
                            product["product_id"],
                            sku,
                            quantity,
                            cost
                        )
                    )

                total = sum(
                    item.total_agorot
                    for item in order_items
                )

                if total > 2**63 - 1:
                    raise ValueError("Order total is too large")

                cursor = conn.execute("""
                    INSERT INTO PurchaseOrders
                    (supplier_id, total_agorot)
                    VALUES (?, ?)
                """, (
                    supplier["supplier_id"],
                    total
                ))

                order_id = cursor.lastrowid

                for item in order_items:
                    conn.execute("""
                        INSERT INTO PurchaseOrderItems
                        (order_id, product_id,
                         quantity, unit_cost_agorot)
                        VALUES (?, ?, ?, ?)
                    """, (
                        order_id,
                        item.product_id,
                        item.quantity,
                        item.unit_cost_agorot
                    ))

                return order_id

    def _get_order(self, conn, order_id):
        row = conn.execute("""
            SELECT PurchaseOrders.*,
                   Suppliers.supplier_code
            FROM PurchaseOrders
            INNER JOIN Suppliers
            ON PurchaseOrders.supplier_id =
               Suppliers.supplier_id
            WHERE order_id = ?
        """, (order_id,)).fetchone()

        if row is None:
            return None

        rows = conn.execute("""
            SELECT PurchaseOrderItems.product_id,
                   Products.sku,
                   PurchaseOrderItems.quantity,
                   PurchaseOrderItems.unit_cost_agorot
            FROM PurchaseOrderItems
            INNER JOIN Products
            ON PurchaseOrderItems.product_id =
               Products.product_id
            WHERE order_id = ?
            ORDER BY item_id
        """, (order_id,)).fetchall()

        items = tuple(
            PurchaseOrderItem(**dict(item))
            for item in rows
        )

        return PurchaseOrder(
            order_id=row["order_id"],
            supplier_code=row["supplier_code"],
            order_date=row["order_date"],
            received_at=row["received_at"],
            status=row["status"],
            total_agorot=row["total_agorot"],
            items=items
        )

    def get_order(self, order_id):
        with closing(connect(self.db_path)) as conn:
            return self._get_order(conn, order_id)

    def get_orders(self):
        with closing(connect(self.db_path)) as conn:
            conn.execute("BEGIN")

            rows = conn.execute("""
                SELECT order_id FROM PurchaseOrders
                ORDER BY order_id DESC
            """).fetchall()

            return [
                self._get_order(conn, row["order_id"])
                for row in rows
            ]

    def receive_order(self, order_id):
        with closing(connect(self.db_path)) as conn:
            with conn:
                conn.execute("BEGIN IMMEDIATE")

                order = self._get_order(conn, order_id)

                if order is None:
                    raise LookupError("Order not found")

                if order.status != "Pending":
                    raise ValueError("Order is not pending")

                for item in order.items:
                    conn.execute("""
                        UPDATE Products
                        SET quantity = quantity + ?
                        WHERE product_id = ?
                    """, (
                        item.quantity,
                        item.product_id
                    ))

                conn.execute("""
                    UPDATE PurchaseOrders
                    SET status = 'Received',
                        received_at = CURRENT_TIMESTAMP
                    WHERE order_id = ?
                """, (order_id,))

    def cancel_order(self, order_id):
        with closing(connect(self.db_path)) as conn:
            with conn:
                conn.execute("BEGIN IMMEDIATE")

                order = self._get_order(conn, order_id)

                if order is None:
                    raise LookupError("Order not found")

                if order.status != "Pending":
                    raise ValueError("Order is not pending")

                conn.execute("""
                    UPDATE PurchaseOrders
                    SET status = 'Cancelled'
                    WHERE order_id = ?
                """, (order_id,))
