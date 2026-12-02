from contextlib import closing

from database.db import connect, DEFAULT_DB
from models.report import ProductSales


class ReportRepository:

    def __init__(self, db_path=DEFAULT_DB):
        self.db_path = db_path

    def get_report_data(self, start, end):
        with closing(connect(self.db_path)) as conn:

            conn.execute("BEGIN")

            store_sales = conn.execute("""
                SELECT sale_id,
                       sale_date,
                       total_agorot
                FROM Sales
                WHERE sale_date >= ?
                AND sale_date < ?
                ORDER BY sale_date
            """, (start, end)).fetchall()

            fuel_sales = conn.execute("""
                SELECT sale_date,
                       volume_ml,
                       total_agorot
                FROM FuelSales
                WHERE sale_date >= ?
                AND sale_date < ?
                ORDER BY sale_date
            """, (start, end)).fetchall()

            purchases = conn.execute("""
                SELECT received_at,
                       total_agorot
                FROM PurchaseOrders
                WHERE status = 'Received'
                AND received_at >= ?
                AND received_at < ?
            """, (start, end)).fetchall()

            top_products = conn.execute("""
                SELECT
                    Products.sku,
                    Products.name,

                    SUM(SaleItems.quantity)
                        AS units_sold,

                    SUM(
                        SaleItems.quantity *
                        SaleItems.unit_price_agorot
                    ) AS revenue_agorot

                FROM SaleItems

                INNER JOIN Products
                ON SaleItems.product_id =
                   Products.product_id

                INNER JOIN Sales
                ON SaleItems.sale_id =
                   Sales.sale_id

                WHERE Sales.sale_date >= ?
                AND Sales.sale_date < ?

                GROUP BY
                    Products.product_id,
                    Products.sku,
                    Products.name

                ORDER BY units_sold DESC,
                         Products.sku ASC

                LIMIT 10
            """, (start, end)).fetchall()

            return (
                [dict(row) for row in store_sales],
                [dict(row) for row in fuel_sales],
                [dict(row) for row in purchases],
                [
                    ProductSales(**dict(row))
                    for row in top_products
                ]
            )
