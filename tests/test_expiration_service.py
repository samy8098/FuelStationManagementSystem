from datetime import date

import pytest

from database.db import initialize_database
from models.product import Product

from repositories.product_repository import (
    ProductRepository
)

from repositories.expiration_repository import (
    ExpirationRepository
)

from services.expiration_service import (
    ExpirationService
)


TODAY = date(2026, 12, 1)


@pytest.fixture
def setup(tmp_path):
    db_path = tmp_path / "test.db"

    initialize_database(db_path)

    products = ProductRepository(db_path)

    products.add(
        Product("P001", "Milk", 600, 20, 5)
    )

    products.add(
        Product("P002", "Sandwich", 1500, 30, 5)
    )

    service = ExpirationService(
        ExpirationRepository(db_path)
    )

    return products, service


def test_register_batch(setup):
    _, service = setup

    batch_id = service.add_batch(
        "P001", "B001", "2026-12-05"
    )

    batch = service.get_batch(batch_id)

    assert batch.product_name == "Milk"
    assert batch.batch_code == "B001"
    assert batch.expiry_date == "2026-12-05"
    assert batch.resolved is False


def test_multiple_batches(setup):
    _, service = setup

    service.add_batch(
        "P001", "B001", "2026-12-05"
    )

    service.add_batch(
        "P001", "B002", "2026-12-20"
    )

    assert len(service.list_batches()) == 2


def test_expired_product(setup):
    _, service = setup

    batch_id = service.add_batch(
        "P001", "B001", "2026-11-29"
    )

    batch = service.get_batch(batch_id)

    assert batch.days_remaining(TODAY) == -2
    assert batch.status(TODAY) == "Expired"

    assert len(service.get_alerts(today=TODAY)) == 1


def test_expires_today(setup):
    _, service = setup

    batch_id = service.add_batch(
        "P001", "B001", "2026-12-01"
    )

    batch = service.get_batch(batch_id)

    assert batch.days_remaining(TODAY) == 0
    assert batch.status(TODAY) == "Expires Today"

    assert len(service.get_alerts(today=TODAY)) == 1


def test_expiring_soon(setup):
    _, service = setup

    batch_id = service.add_batch(
        "P001", "B001", "2026-12-08"
    )

    batch = service.get_batch(batch_id)

    assert batch.days_remaining(TODAY) == 7
    assert batch.status(TODAY) == "Expiring Soon"

    assert len(service.get_alerts(7, TODAY)) == 1
    assert service.get_alerts(6, TODAY) == []


def test_valid_product(setup):
    _, service = setup

    batch_id = service.add_batch(
        "P001", "B001", "2026-12-09"
    )

    batch = service.get_batch(batch_id)

    assert batch.status(TODAY) == "Valid"
    assert service.get_alerts(7, TODAY) == []


def test_resolve_batch(setup):
    products, service = setup

    batch_id = service.add_batch(
        "P001", "B001", "2026-11-29"
    )

    service.resolve_batch(batch_id)

    batch = service.get_batch(batch_id)

    assert batch.resolved is True
    assert batch.resolved_at is not None
    assert batch.status(TODAY) == "Resolved"

    assert service.get_alerts(7, TODAY) == []
    assert len(service.list_batches(True)) == 1

    assert products.get_by_sku("P001").quantity == 20

    with pytest.raises(ValueError):
        service.resolve_batch(batch_id)


def test_duplicate_batch(setup):
    _, service = setup

    service.add_batch(
        "P001", "B001", "2026-12-05"
    )

    with pytest.raises(ValueError):
        service.add_batch(
            "P001", "B001", "2026-12-05"
        )

    assert len(service.list_batches()) == 1


def test_missing_product(setup):
    _, service = setup

    with pytest.raises(LookupError):
        service.add_batch(
            "P999", "B001", "2026-12-05"
        )


def test_invalid_date(setup):
    _, service = setup

    for invalid in (
        "invalid",
        "2026-02-30",
        "2026-13-01",
        "20261205",
        ""
    ):
        with pytest.raises(ValueError):
            service.add_batch(
                "P001", "B001", invalid
            )

    assert service.list_batches() == []


def test_invalid_warning_period(setup):
    _, service = setup

    with pytest.raises(ValueError):
        service.get_alerts(-1, TODAY)


def test_missing_batch(setup):
    _, service = setup

    assert service.get_batch(999) is None

    with pytest.raises(LookupError):
        service.resolve_batch(999)


def test_batch_persistence(setup):
    _, service = setup

    batch_id = service.add_batch(
        "P001", "B001", "2026-12-05"
    )

    new_service = ExpirationService(
        ExpirationRepository(
            service.repository.db_path
        )
    )

    batch = new_service.get_batch(batch_id)

    assert batch.batch_code == "B001"
    assert batch.expiry_date == "2026-12-05"
