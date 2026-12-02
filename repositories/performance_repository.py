from contextlib import closing

from database.db import connect, DEFAULT_DB


class PerformanceRepository:

    def __init__(self, db_path=DEFAULT_DB):
        self.db_path = db_path

    def set_category(self, sku, category):
        with closing(connect(self.db_path)) as conn:
            with conn:
                cursor = conn.execute("""
                    INSERT INTO ProductCategories
                    (product_id, category)

                    SELECT product_id, ?
                    FROM Products
                    WHERE sku = ?

                    ON CONFLICT(product_id)
                    DO UPDATE SET category = excluded.category
                """, (category, sku))

                if cursor.rowcount == 0:
                    raise LookupError("Product not found")

    def get_category(self, sku):
        with closing(connect(self.db_path)) as conn:
            row = conn.execute("""
                SELECT COALESCE(
                    ProductCategories.category,
                    'Other'
                ) AS category

                FROM Products

                LEFT JOIN ProductCategories
                ON Products.product_id =
                   ProductCategories.product_id

                WHERE Products.sku = ?
            """, (sku,)).fetchone()

            if row is None:
                raise LookupError("Product not found")

            return row["category"]

    def set_target(self, month_key, metric, value):
        with closing(connect(self.db_path)) as conn:
            with conn:
                conn.execute("""
                    INSERT INTO MonthlyTargets
                    (month_key, metric, target_value)
                    VALUES (?, ?, ?)

                    ON CONFLICT(month_key, metric)
                    DO UPDATE SET
                        target_value = excluded.target_value
                """, (month_key, metric, value))

    def get_month_data(self, month_key, start, end):
        with closing(connect(self.db_path)) as conn:
            conn.execute("BEGIN")

            targets = conn.execute("""
                SELECT metric, target_value
                FROM MonthlyTargets
                WHERE month_key = ?
            """, (month_key,)).fetchall()

            targets = {
                row["metric"]: row["target_value"]
                for row in targets
            }

            revenue = conn.execute("""
                SELECT COALESCE(SUM(total_agorot), 0)
                FROM Sales
                WHERE sale_date >= ?
                AND sale_date < ?
            """, (start, end)).fetchone()[0]

            fuel_volume = conn.execute("""
                SELECT COALESCE(SUM(volume_ml), 0)
                FROM FuelSales
                WHERE sale_date >= ?
                AND sale_date < ?
            """, (start, end)).fetchone()[0]

            rows = conn.execute("""
                SELECT Sales.sale_id,

                    SUM(
                        CASE WHEN category = 'Coffee'
                        THEN quantity ELSE 0 END
                    ) AS coffee,

                    SUM(
                        CASE WHEN category = 'Pastry'
                        THEN quantity ELSE 0 END
                    ) AS pastry

                FROM Sales

                INNER JOIN SaleItems
                ON Sales.sale_id = SaleItems.sale_id

                LEFT JOIN SaleItemCategories
                ON SaleItems.item_id =
                   SaleItemCategories.item_id

                WHERE Sales.sale_date >= ?
                AND Sales.sale_date < ?

                GROUP BY Sales.sale_id
            """, (start, end)).fetchall()

            coffee_units = sum(
                row["coffee"] for row in rows
            )

            pastry_units = sum(
                row["pastry"] for row in rows
            )

            coffee_receipts = sum(
                1 for row in rows
                if row["coffee"] > 0
            )

            combo_receipts = sum(
                1 for row in rows
                if row["coffee"] > 0
                and row["pastry"] > 0
            )

            rate = None

            if coffee_receipts > 0:
                rate = (
                    combo_receipts * 10000
                    + coffee_receipts // 2
                ) // coffee_receipts

            actual = {
                "STORE_REVENUE": revenue,
                "FUEL_VOLUME": fuel_volume,
                "COFFEE_UNITS": coffee_units,
                "PASTRY_UNITS": pastry_units,
                "COFFEE_PASTRY_RATE": rate
            }

            return actual, targets
