import pytest

from database.db import initialize_database
from repositories.product_repository import ProductRepository
from services.inventory_service import InventoryService


@pytest.fixture
def service(tmp_path):
    db_path = tmp_path / "test.db"

    initialize_database(db_path)

    repository = ProductRepository(db_path)

    return InventoryService(repository)


def test_add_product(service):
    service.add_product(
        "P001", "Coffee", 1000, 20, 5
    )

    product = service.find_product("P001")

    assert product.name == "Coffee"
    assert product.quantity == 20


def test_duplicate_product(service):
    service.add_product(
        "P001", "Coffee", 1000, 20, 5
    )

    with pytest.raises(ValueError, match="already exists"):
        service.add_product(
            "P001", "Coffee", 1000, 20, 5
        )


def test_invalid_product_data(service):
    with pytest.raises(ValueError):
        service.add_product(
            "", "Coffee", 1000, 20, 5
        )

    with pytest.raises(ValueError):
        service.add_product(
            "P001", "Coffee", -100, 20, 5
        )

    with pytest.raises(ValueError):
        service.add_product(
            "P001", "Coffee", 1000, 2.5, 5
        )

    assert service.list_products() == []


def test_list_and_search_products(service):
    service.add_product(
        "P001", "Coffee", 1000, 20, 5
    )

    service.add_product(
        "P002", "Water", 600, 50, 10
    )

    assert len(service.list_products()) == 2

    results = service.search_products("coffee")

    assert len(results) == 1
    assert results[0].sku == "P001"


def test_update_product(service):
    service.add_product(
        "P001", "Coffee", 1000, 20, 5
    )

    service.update_product(
        "P001", "Large Coffee", 1200, 10
    )

    product = service.find_product("P001")

    assert product.name == "Large Coffee"
    assert product.price_agorot == 1200
    assert product.min_stock == 10
    assert product.quantity == 20


def test_adjust_stock(service):
    service.add_product(
        "P001", "Coffee", 1000, 20, 5
    )

    service.adjust_stock("P001", 10)
    service.adjust_stock("P001", -5)

    assert service.find_product("P001").quantity == 25

    with pytest.raises(ValueError):
        service.adjust_stock("P001", -30)

    assert service.find_product("P001").quantity == 25


def test_low_stock(service):
    service.add_product(
        "P001", "Coffee", 1000, 20, 5
    )

    service.add_product(
        "P002", "Water", 600, 4, 5
    )

    results = service.get_low_stock()

    assert len(results) == 1
    assert results[0].sku == "P002"


def test_missing_product(service):
    assert service.find_product("P999") is None

    with pytest.raises(LookupError):
        service.adjust_stock("P999", 5)