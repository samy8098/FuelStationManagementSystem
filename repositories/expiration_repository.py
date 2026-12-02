from contextlib import closing

from database.db import connect, DEFAULT_DB
from models.expiration import ProductBatch


class ExpirationRepository:

    def __init__(self, db_path=DEFAULT_DB):
        self.db_path = db_path

    @staticmethod
    def _to_batch(row):
        return ProductBatch(
            batch_id=row["batch_id"],
            sku=row["sku"],
            product_name=row["name"],
            batch_code=row["batch_code"],
            expiry_date=row["expiry_date"],
            resolved=bool(row["resolved"]),
            resolved_at=row["resolved_at"]
        )

    def add_batch(self, sku, batch_code, expiry_date):
        with closing(connect(self.db_path)) as conn:
            with conn:
                cursor = conn.execute("""
                    INSERT INTO ProductBatches
                    (product_id, batch_code, expiry_date)

                    SELECT product_id, ?, ?
                    FROM Products
                    WHERE sku = ?
                """, (
                    batch_code,
                    expiry_date,
                    sku
                ))

                if cursor.rowcount == 0:
                    raise LookupError("Product not found")

                return cursor.lastrowid

    def get_batch(self, batch_id):
        with closing(connect(self.db_path)) as conn:
            row = conn.execute("""
                SELECT ProductBatches.*,
                       Products.sku,
                       Products.name

                FROM ProductBatches

                INNER JOIN Products
                ON ProductBatches.product_id =
                   Products.product_id

                WHERE batch_id = ?
            """, (batch_id,)).fetchone()

            if row is None:
                return None

            return self._to_batch(row)

    def get_all(self, include_resolved=False):
        with closing(connect(self.db_path)) as conn:
            rows = conn.execute("""
                SELECT ProductBatches.*,
                       Products.sku,
                       Products.name

                FROM ProductBatches

                INNER JOIN Products
                ON ProductBatches.product_id =
                   Products.product_id

                WHERE resolved = 0 OR ? = 1

                ORDER BY expiry_date, batch_id
            """, (
                int(include_resolved),
            )).fetchall()

            return [
                self._to_batch(row)
                for row in rows
            ]

    def resolve_batch(self, batch_id):
        with closing(connect(self.db_path)) as conn:
            with conn:
                cursor = conn.execute("""
                    UPDATE ProductBatches

                    SET resolved = 1,
                        resolved_at = CURRENT_TIMESTAMP

                    WHERE batch_id = ?
                    AND resolved = 0
                """, (batch_id,))

                if cursor.rowcount == 0:
                    row = conn.execute("""
                        SELECT batch_id
                        FROM ProductBatches
                        WHERE batch_id = ?
                    """, (batch_id,)).fetchone()

                    if row is None:
                        raise LookupError("Batch not found")

                    raise ValueError(
                        "Batch already resolved"
                    )
