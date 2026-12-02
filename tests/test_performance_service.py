from contextlib import closing

import pytest

from database.db import connect, initialize_database
from models.product import Product
from repositories.product_repository import ProductRepository
from repositories.sale_repository import SaleRepository
from repositories.fuel_repository import FuelRepository
from repositories.performance_repository import PerformanceRepository
from services.sales_service import SalesService
from services.fuel_service import FuelService
from services.performance_service import PerformanceService


@pytest.fixture
def setup(tmp_path):
    db_path = tmp_path / "test.db"

    initialize_database(db_path)

    products = ProductRepository(db_path)

    products.add(
        Product("P001", "Coffee", 1000, 100, 5)
    )

    products.add(
        Product("P002", "Croissant", 800, 100, 5)
    )

    products.add(
        Product("P003", "Water", 600, 100, 5)
    )

    performance = PerformanceService(
        PerformanceRepository(db_path)
    )

    performance.set_category("P001", "Coffee")
    performance.set_category("P002", "Pastry")

    sales = SalesService(SaleRepository(db_path))

    fuel = FuelService(FuelRepository(db_path))

    fuel.add_fuel_type("95", "Gasoline 95", 720)

    fuel.add_tank(
        "T001", "95", 200000, 100000
    )

    return performance, sales, fuel, db_path


def stamp_sales(db_path):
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


def get_report(performance):
    return {
        item.metric: item
        for item in performance.monthly_report(2026, 12)
    }


def test_monthly_performance(setup):
    performance, sales, fuel, db_path = setup

    sales.complete_sale({
        "P001": 2,
        "P002": 1
    })

    sales.complete_sale({
        "P001": 1
    })

    fuel.sell_fuel("T001", 25000)

    stamp_sales(db_path)

    performance.set_target(
        2026, 12, "STORE_REVENUE", 7600
    )

    performance.set_target(
        2026, 12, "COFFEE_PASTRY_RATE", 4000
    )

    report = get_report(performance)

    assert report["STORE_REVENUE"].actual_value == 3800
    assert report["FUEL_VOLUME"].actual_value == 25000
    assert report["COFFEE_UNITS"].actual_value == 3
    assert report["PASTRY_UNITS"].actual_value == 1
    assert report["COFFEE_PASTRY_RATE"].actual_value == 5000

    assert report["STORE_REVENUE"].achievement_percentage == 50
    assert report["COFFEE_PASTRY_RATE"].achievement_percentage == 125
    assert report["COFFEE_PASTRY_RATE"].achieved is True


def test_update_target(setup):
    performance, _, _, _ = setup

    performance.set_target(
        2026, 12, "COFFEE_UNITS", 500
    )

    performance.set_target(
        2026, 12, "COFFEE_UNITS", 800
    )

    report = get_report(performance)

    assert report["COFFEE_UNITS"].target_value == 800


def test_invalid_target(setup):
    performance, _, _, _ = setup

    for value in (0, -5, 2.5, True):
        with pytest.raises(ValueError):
            performance.set_target(
                2026, 12, "COFFEE_UNITS", value
            )

    with pytest.raises(ValueError):
        performance.set_target(
            2026, 12, "COFFEE_PASTRY_RATE", 10001
        )

    with pytest.raises(ValueError):
        performance.set_target(
            2026, 12, "UNKNOWN", 100
        )


def test_category_validation(setup):
    performance, _, _, _ = setup

    with pytest.raises(ValueError):
        performance.set_category("P001", "Unknown")

    with pytest.raises(LookupError):
        performance.set_category("P999", "Coffee")

    assert performance.get_category("P001") == "Coffee"


def test_historical_category(setup):
    performance, sales, _, db_path = setup

    sales.complete_sale({"P001": 2})

    performance.set_category("P001", "Other")

    sales.complete_sale({"P001": 3})

    stamp_sales(db_path)

    report = get_report(performance)

    assert report["COFFEE_UNITS"].actual_value == 2


def test_month_boundary(setup):
    performance, sales, _, db_path = setup

    first = sales.complete_sale({"P001": 2})
    second = sales.complete_sale({"P001": 3})

    with closing(connect(db_path)) as conn:
        with conn:
            conn.execute("""
                UPDATE Sales SET sale_date = ?
                WHERE sale_id = ?
            """, (
                "2026-11-30 21:59:59",
                first.sale_id
            ))

            conn.execute("""
                UPDATE Sales SET sale_date = ?
                WHERE sale_id = ?
            """, (
                "2026-11-30 22:00:00",
                second.sale_id
            ))

    report = get_report(performance)

    assert report["COFFEE_UNITS"].actual_value == 3


def test_no_coffee_sales(setup):
    performance, sales, _, db_path = setup

    sales.complete_sale({"P003": 2})

    stamp_sales(db_path)

    report = get_report(performance)

    assert report["COFFEE_UNITS"].actual_value == 0
    assert report["COFFEE_PASTRY_RATE"].actual_value is None


def test_no_target(setup):
    performance, _, _, _ = setup

    report = get_report(performance)

    assert report["COFFEE_UNITS"].target_value is None
    assert report["COFFEE_UNITS"].achievement_percentage is None


def test_invalid_month(setup):
    performance, _, _, _ = setup

    with pytest.raises(ValueError):
        performance.monthly_report(2026, 13)


def test_uncategorized_product(setup):
    performance, sales, _, db_path = setup

    sales.complete_sale({"P003": 5})

    stamp_sales(db_path)

    report = get_report(performance)

    assert performance.get_category("P003") == "Other"
    assert report["COFFEE_UNITS"].actual_value == 0
    assert report["PASTRY_UNITS"].actual_value == 0
    assert report["STORE_REVENUE"].actual_value == 3000
