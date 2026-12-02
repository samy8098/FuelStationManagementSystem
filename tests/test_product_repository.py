import sqlite3

import pytest

from database.db import initialize_database
from models.product import Product
from repositories.product_repository import ProductRepository


@pytest.fixture
def repository(tmp_path):
    db_path = tmp_path / "test.db"

    initialize_database(db_path)

    return ProductRepository(db_path)


def test_add_and_get_product(repository):
    product = Product("P001", "Coffee", 1000, 20, 5)

    repository.add(product)

    saved = repository.get_by_sku("P001")

    assert saved.name == "Coffee"
    assert saved.quantity == 20
    assert saved.price_agorot == 1000


def test_duplicate_product(repository):
    product = Product("P001", "Coffee", 1000, 20, 5)

    repository.add(product)

    with pytest.raises(sqlite3.IntegrityError):
        repository.add(product)


def test_product_not_found(repository):
    assert repository.get_by_sku("P999") is None


def test_get_all_products(repository):
    repository.add(
        Product("P001", "Coffee", 1000, 20, 5)
    )

    repository.add(
        Product("P002", "Water", 600, 50, 10)
    )

    assert len(repository.get_all()) == 2


def test_search_products(repository):
    repository.add(
        Product("P001", "Coffee", 1000, 20, 5)
    )

    repository.add(
        Product("P002", "Water", 600, 50, 10)
    )

    results = repository.search("coffee")

    assert len(results) == 1
    assert results[0].sku == "P001"


def test_update_product(repository):
    repository.add(
        Product("P001", "Coffee", 1000, 20, 5)
    )

    repository.update_details(
        "P001", "Large Coffee", 1200, 10
    )

    product = repository.get_by_sku("P001")

    assert product.name == "Large Coffee"
    assert product.price_agorot == 1200
    assert product.min_stock == 10
    assert product.quantity == 20


def test_adjust_stock(repository):
    repository.add(
        Product("P001", "Coffee", 1000, 20, 5)
    )

    repository.adjust_stock("P001", 10)
    repository.adjust_stock("P001", -5)

    product = repository.get_by_sku("P001")

    assert product.quantity == 25


def test_insufficient_stock(repository):
    repository.add(
        Product("P001", "Coffee", 1000, 20, 5)
    )

    with pytest.raises(ValueError):
        repository.adjust_stock("P001", -30)

    assert repository.get_by_sku("P001").quantity == 20


def test_invalid_stock_adjustment(repository):
    with pytest.raises(ValueError):
        repository.adjust_stock("P001", 0)


def test_get_low_stock(repository):
    repository.add(
        Product("P001", "Coffee", 1000, 20, 5)
    )

    repository.add(
        Product("P002", "Water", 600, 4, 5)
    )

    results = repository.get_low_stock()

    assert len(results) == 1
    assert results[0].name == "Water"