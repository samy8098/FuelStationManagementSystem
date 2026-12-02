import sqlite3
from contextlib import closing

import pytest

from database.db import connect, initialize_database


def test_create_database(tmp_path):
    db_path = tmp_path / "test.db"

    initialize_database(db_path)

    assert db_path.exists()


def test_create_tables(tmp_path):
    db_path = tmp_path / "test.db"
    initialize_database(db_path)

    with closing(connect(db_path)) as connection:
        rows = connection.execute(
            "SELECT name FROM sqlite_master "
            "WHERE type = 'table'"
        ).fetchall()

        tables = {row["name"] for row in rows}

        assert "Products" in tables
        assert "Sales" in tables
        assert "SaleItems" in tables


def test_data_persistence(tmp_path):
    db_path = tmp_path / "test.db"
    initialize_database(db_path)

    with closing(connect(db_path)) as connection:
        with connection:
            connection.execute("""
                INSERT INTO Products
                (sku, name, price_agorot, quantity, min_stock)
                VALUES (?, ?, ?, ?, ?)
            """, ("P001", "Coffee", 1000, 20, 5))

    with closing(connect(db_path)) as connection:
        product = connection.execute(
            "SELECT * FROM Products WHERE sku = ?",
            ("P001",)
        ).fetchone()

        assert product["name"] == "Coffee"
        assert product["quantity"] == 20


def test_negative_stock_constraint(tmp_path):
    db_path = tmp_path / "test.db"
    initialize_database(db_path)

    with closing(connect(db_path)) as connection:
        with pytest.raises(sqlite3.IntegrityError):
            with connection:
                connection.execute("""
                    INSERT INTO Products
                    (sku, name, price_agorot, quantity, min_stock)
                    VALUES (?, ?, ?, ?, ?)
                """, ("P001", "Coffee", 1000, -5, 5))


def test_foreign_key_constraint(tmp_path):
    db_path = tmp_path / "test.db"
    initialize_database(db_path)

    with closing(connect(db_path)) as connection:
        with pytest.raises(sqlite3.IntegrityError):
            with connection:
                connection.execute("""
                    INSERT INTO SaleItems
                    (sale_id, product_id, quantity, unit_price_agorot)
                    VALUES (?, ?, ?, ?)
                """, (999, 999, 1, 1000))