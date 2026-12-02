import sqlite3
from contextlib import closing

import pytest

from database.db import connect, initialize_database
from models.product import Product
from repositories.product_repository import ProductRepository
from repositories.purchase_repository import PurchaseRepository
from services.purchase_service import PurchaseService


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

    purchases = PurchaseService(
        PurchaseRepository(db_path)
    )

    purchases.add_supplier(
        "S001", "Test Supplier"
    )

    return products, purchases, db_path


def test_create_order(setup):
    products, purchases, _ = setup

    order_id = purchases.create_order(
        "S001", {
            "P001": (2, 600),
            "P002": (3, 300)
        }
    )

    order = purchases.get_order(order_id)

    assert order.status == "Pending"
    assert order.total_agorot == 2100
    assert len(order.items) == 2

    assert products.get_by_sku("P001").quantity == 20


def test_receive_order(setup):
    products, purchases, _ = setup

    order_id = purchases.create_order(
        "S001", {
            "P001": (100, 600),
            "P002": (50, 300)
        }
    )

    purchases.receive_order(order_id)

    assert products.get_by_sku("P001").quantity == 120
    assert products.get_by_sku("P002").quantity == 100

    order = purchases.get_order(order_id)

    assert order.status == "Received"
    assert order.received_at is not None


def test_receive_order_twice(setup):
    products, purchases, _ = setup

    order_id = purchases.create_order(
        "S001", {"P001": (10, 600)}
    )

    purchases.receive_order(order_id)

    with pytest.raises(ValueError):
        purchases.receive_order(order_id)

    assert products.get_by_sku("P001").quantity == 30


def test_cancel_order(setup):
    products, purchases, _ = setup

    order_id = purchases.create_order(
        "S001", {"P001": (100, 600)}
    )

    purchases.cancel_order(order_id)

    assert purchases.get_order(order_id).status == "Cancelled"
    assert products.get_by_sku("P001").quantity == 20


def test_receive_cancelled_order(setup):
    products, purchases, _ = setup

    order_id = purchases.create_order(
        "S001", {"P001": (10, 600)}
    )

    purchases.cancel_order(order_id)

    with pytest.raises(ValueError):
        purchases.receive_order(order_id)

    assert products.get_by_sku("P001").quantity == 20


def test_unknown_product(setup):
    _, purchases, _ = setup

    with pytest.raises(LookupError):
        purchases.create_order(
            "S001", {"P999": (10, 600)}
        )

    assert purchases.list_orders() == []


def test_unknown_supplier(setup):
    _, purchases, _ = setup

    with pytest.raises(LookupError):
        purchases.create_order(
            "S999", {"P001": (10, 600)}
        )


def test_invalid_order(setup):
    _, purchases, _ = setup

    for items in (
        {},
        {"P001": (0, 600)},
        {"P001": (-5, 600)},
        {"P001": (10, -600)},
        {"P001": (1.5, 600)},
        {"P001": (True, 600)}
    ):
        with pytest.raises(ValueError):
            purchases.create_order("S001", items)

    assert purchases.list_orders() == []


def test_duplicate_supplier(setup):
    _, purchases, _ = setup

    with pytest.raises(ValueError):
        purchases.add_supplier(
            "S001", "Another Supplier"
        )

    assert len(purchases.list_suppliers()) == 1


def test_transaction_rollback(setup):
    products, purchases, db_path = setup

    order_id = purchases.create_order(
        "S001", {
            "P001": (10, 600),
            "P002": (20, 300)
        }
    )

    with closing(connect(db_path)) as conn:
        with conn:
            conn.execute("""
                CREATE TRIGGER fail_purchase
                BEFORE UPDATE ON Products
                WHEN OLD.sku = 'P002'
                BEGIN
                    SELECT RAISE(
                        ABORT, 'Simulated failure'
                    );
                END;
            """)

    with pytest.raises(sqlite3.IntegrityError):
        purchases.receive_order(order_id)

    assert products.get_by_sku("P001").quantity == 20
    assert products.get_by_sku("P002").quantity == 50
    assert purchases.get_order(order_id).status == "Pending"


def test_list_orders(setup):
    _, purchases, _ = setup

    first = purchases.create_order(
        "S001", {"P001": (10, 600)}
    )

    second = purchases.create_order(
        "S001", {"P002": (20, 300)}
    )

    orders = purchases.list_orders()

    assert len(orders) == 2
    assert orders[0].order_id == second
    assert orders[1].order_id == first


def test_cancel_received_order(setup):
    products, purchases, _ = setup

    order_id = purchases.create_order(
        "S001", {"P001": (10, 600)}
    )

    purchases.receive_order(order_id)

    with pytest.raises(ValueError):
        purchases.cancel_order(order_id)

    assert purchases.get_order(order_id).status == "Received"
    assert products.get_by_sku("P001").quantity == 30
