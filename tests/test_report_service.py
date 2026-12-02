from contextlib import closing

import pytest

from database.db import connect, initialize_database
from models.product import Product

from repositories.product_repository import ProductRepository
from repositories.sale_repository import SaleRepository
from repositories.fuel_repository import FuelRepository
from repositories.purchase_repository import PurchaseRepository
from repositories.report_repository import ReportRepository

from services.sales_service import SalesService
from services.fuel_service import FuelService
from services.purchase_service import PurchaseService
from services.report_service import ReportService


@pytest.fixture
def setup(tmp_path):
    db_path = tmp_path / "test.db"

    initialize_database(db_path)

    products = ProductRepository(db_path)

    products.add(
        Product("P001", "Coffee", 1000, 100, 5)
    )

    products.add(
        Product("P002", "Water", 600, 100, 5)
    )

    sales = SalesService(
        SaleRepository(db_path)
    )

    fuel = FuelService(
        FuelRepository(db_path)
    )

    fuel.add_fuel_type(
        "95", "Gasoline 95", 720
    )

    fuel.add_tank(
        "T001", "95", 200000, 100000
    )

    purchases = PurchaseService(
        PurchaseRepository(db_path)
    )

    purchases.add_supplier(
        "S001", "Test Supplier"
    )

    reports = ReportService(
        ReportRepository(db_path)
    )

    return products, sales, fuel, purchases, reports, db_path


def stamp_data(db_path):
    with closing(connect(db_path)) as conn:
        with conn:
            conn.execute("""
                UPDATE Sales
                SET sale_date = '2026-12-10 10:00:00'
            """)

            conn.execute("""
                UPDATE FuelSales
                SET sale_date = '2026-12-10 10:00:00'
            """)

            conn.execute("""
                UPDATE PurchaseOrders
                SET received_at = '2026-12-10 10:00:00'
                WHERE status = 'Received'
            """)


def test_total_revenue(setup):
    _, sales, fuel, _, reports, db_path = setup

    sales.complete_sale({
        "P001": 2,
        "P002": 3
    })

    fuel.sell_fuel("T001", 25000)

    stamp_data(db_path)

    report = reports.monthly_report(2026, 12)

    assert report.store_revenue_agorot == 3800
    assert report.fuel_revenue_agorot == 18000
    assert report.total_revenue_agorot == 21800

    assert report.fuel_liters == 25

    assert report.store_transactions == 1
    assert report.fuel_transactions == 1


def test_daily_report(setup):
    _, sales, _, _, reports, db_path = setup

    sales.complete_sale({"P001": 2})

    stamp_data(db_path)

    report = reports.generate_report(
        "2026-12-09",
        "2026-12-11"
    )

    assert len(report.daily_reports) == 3

    assert report.daily_reports[0].store_revenue_agorot == 0
    assert report.daily_reports[1].store_revenue_agorot == 2000
    assert report.daily_reports[2].store_revenue_agorot == 0


def test_date_boundary(setup):
    _, sales, _, _, reports, db_path = setup

    first = sales.complete_sale({"P001": 1})
    second = sales.complete_sale({"P001": 2})
    third = sales.complete_sale({"P001": 3})

    with closing(connect(db_path)) as conn:
        with conn:
            for sale, timestamp in (
                (first, "2026-11-30 21:59:59"),
                (second, "2026-11-30 22:00:00"),
                (third, "2026-12-01 22:00:00")
            ):
                conn.execute("""
                    UPDATE Sales
                    SET sale_date = ?
                    WHERE sale_id = ?
                """, (
                    timestamp,
                    sale.sale_id
                ))

    report = reports.generate_report(
        "2026-12-01",
        "2026-12-01"
    )

    assert report.store_revenue_agorot == 2000
    assert report.store_transactions == 1


def test_top_products(setup):
    _, sales, _, _, reports, db_path = setup

    sales.complete_sale({
        "P001": 3,
        "P002": 8
    })

    stamp_data(db_path)

    report = reports.monthly_report(2026, 12)

    assert len(report.top_products) == 2

    assert report.top_products[0].sku == "P002"
    assert report.top_products[0].units_sold == 8

    assert report.top_products[1].sku == "P001"


def test_historical_price(setup):
    products, sales, _, _, reports, db_path = setup

    sales.complete_sale({"P001": 2})

    products.update_details(
        "P001", "Coffee", 1500, 5
    )

    stamp_data(db_path)

    report = reports.monthly_report(2026, 12)

    assert report.store_revenue_agorot == 2000
    assert report.top_products[0].revenue_agorot == 2000


def test_purchase_cost(setup):
    _, _, _, purchases, reports, db_path = setup

    order_id = purchases.create_order(
        "S001",
        {"P001": (10, 600)}
    )

    purchases.receive_order(order_id)

    stamp_data(db_path)

    report = reports.monthly_report(2026, 12)

    assert report.purchase_cost_agorot == 6000
    assert report.total_revenue_agorot == 0


def test_pending_and_cancelled_orders(setup):
    _, _, _, purchases, reports, db_path = setup

    purchases.create_order(
        "S001",
        {"P001": (10, 600)}
    )

    cancelled = purchases.create_order(
        "S001",
        {"P002": (20, 300)}
    )

    purchases.cancel_order(cancelled)

    stamp_data(db_path)

    report = reports.monthly_report(2026, 12)

    assert report.purchase_cost_agorot == 0


def test_empty_month(setup):
    _, _, _, _, reports, _ = setup

    report = reports.monthly_report(2026, 12)

    assert report.total_revenue_agorot == 0
    assert report.fuel_liters == 0
    assert report.top_products == ()
    assert len(report.daily_reports) == 31


def test_invalid_date_range(setup):
    _, _, _, _, reports, _ = setup

    for start, end in (
        ("invalid", "2026-12-31"),
        ("2026-12-31", "2026-12-01"),
        ("2026-02-30", "2026-03-01"),
        ("2025-01-01", "2026-12-31")
    ):
        with pytest.raises(ValueError):
            reports.generate_report(start, end)


def test_invalid_month(setup):
    _, _, _, _, reports, _ = setup

    with pytest.raises(ValueError):
        reports.monthly_report(2026, 13)
