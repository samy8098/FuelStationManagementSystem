import pytest

from models.product import Product


def test_create_product():
    product = Product("P001", "Coffee", 1000, 20, 5)

    assert product.name == "Coffee"
    assert product.quantity == 20
    assert product.price_agorot == 1000


def test_add_stock():
    product = Product("P001", "Coffee", 1000, 20, 5)

    product.add_stock(10)

    assert product.quantity == 30


def test_remove_stock():
    product = Product("P001", "Coffee", 1000, 20, 5)

    product.remove_stock(5)

    assert product.quantity == 15


def test_insufficient_stock():
    product = Product("P001", "Coffee", 1000, 20, 5)

    with pytest.raises(ValueError):
        product.remove_stock(25)

    assert product.quantity == 20


def test_low_stock():
    product = Product("P001", "Coffee", 1000, 5, 5)

    assert product.is_low_stock() is True


def test_normal_stock():
    product = Product("P001", "Coffee", 1000, 20, 5)

    assert product.is_low_stock() is False


def test_negative_price():
    with pytest.raises(ValueError):
        Product("P001", "Coffee", -100, 20, 5)


def test_invalid_quantity():
    product = Product("P001", "Coffee", 1000, 20, 5)

    with pytest.raises(ValueError):
        product.remove_stock(-5)

    assert product.quantity == 20