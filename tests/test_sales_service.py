import sqlite3
from contextlib import closing

import pytest

from database.db import connect, initialize_database
from models.product import Product
from repositories.product_repository import ProductRepository
from repositories.sale_repository import SaleRepository
from services.sales_service import SalesService


@pytest.fixture
def setup(tmp_path):
    db_path = tmp_path / "test.db"
    initialize_database(db_path)

    products = ProductRepository(db_path)

    products.add(
        Product("P001", "Coffee", 1000, 20, 5)
    )

    products.add(
        Product("P002", "Water", 600, 50, 10)
    )

    sales = SalesService(SaleRepository(db_path))

    return products, sales, db_path


def test_complete_sale(setup):
    products, sales, db_path = setup

    sale = sales.complete_sale({
        "P001": 2,
        "P002": 3
    })

    assert sale.total_agorot == 3800
    assert len(sale.items) == 2

    assert products.get_by_sku("P001").quantity == 18
    assert products.get_by_sku("P002").quantity == 47

    saved = SalesService(
        SaleRepository(db_path)
    ).get_sale(sale.sale_id)

    assert saved == sale


def test_insufficient_stock(setup):
    products, sales, _ = setup

    with pytest.raises(ValueError):
        sales.complete_sale({
            "P001": 2,
            "P002": 100
        })

    assert products.get_by_sku("P001").quantity == 20
    assert products.get_by_sku("P002").quantity == 50
    assert sales.get_sale(1) is None


def test_unknown_product(setup):
    products, sales, _ = setup

    with pytest.raises(LookupError):
        sales.complete_sale({
            "P001": 2,
            "P999": 1
        })

    assert products.get_by_sku("P001").quantity == 20
    assert sales.get_sale(1) is None


def test_empty_cart(setup):
    _, sales, _ = setup

    with pytest.raises(ValueError):
        sales.complete_sale({})


@pytest.mark.parametrize("quantity", [0, -1, 1.5, True])
def test_invalid_quantity(setup, quantity):
    products, sales, _ = setup

    with pytest.raises(ValueError):
        sales.complete_sale({"P001": quantity})

    assert products.get_by_sku("P001").quantity == 20


def test_historical_price(setup):
    products, sales, _ = setup

    sale = sales.complete_sale({"P001": 2})

    products.update_details(
        "P001", "Coffee", 1500, 5
    )

    saved = sales.get_sale(sale.sale_id)

    assert saved.items[0].unit_price_agorot == 1000
    assert saved.total_agorot == 2000


def test_transaction_rollback(setup):
    products, sales, db_path = setup

    with closing(connect(db_path)) as conn:
        with conn:
            conn.execute("""
                CREATE TRIGGER fail_sale
                BEFORE INSERT ON SaleItems
                WHEN NEW.product_id = (
                    SELECT product_id FROM Products
                    WHERE sku = 'P002'
                )
                BEGIN
                    SELECT RAISE(ABORT, 'Simulated failure');
                END;
            """)

    with pytest.raises(sqlite3.IntegrityError):
        sales.complete_sale({
            "P001": 2,
            "P002": 3
        })

    assert products.get_by_sku("P001").quantity == 20
    assert products.get_by_sku("P002").quantity == 50

    with closing(connect(db_path)) as conn:
        assert conn.execute(
            "SELECT COUNT(*) FROM Sales"
        ).fetchone()[0] == 0

        assert conn.execute(
            "SELECT COUNT(*) FROM SaleItems"
        ).fetchone()[0] == 0


def test_missing_sale(setup):
    _, sales, _ = setup

    assert sales.get_sale(999) is None
