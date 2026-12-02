import sqlite3
from contextlib import closing

import pytest

from database.db import connect, initialize_database
from repositories.fuel_repository import FuelRepository
from services.fuel_service import FuelService


@pytest.fixture
def service(tmp_path):
    db_path = tmp_path / "test.db"
    initialize_database(db_path)

    service = FuelService(FuelRepository(db_path))

    service.add_fuel_type(
        "95", "Gasoline 95", 720
    )

    service.add_tank(
        "T001", "95", 200000, 100000
    )

    return service


def test_add_tank(service):
    tank = service.get_tank("T001")

    assert tank.capacity_liters == 200
    assert tank.stock_liters == 100
    assert tank.fill_percentage == 50


def test_refill_tank(service):
    service.refill_tank("T001", 50000)

    assert service.get_tank("T001").stock_ml == 150000


def test_overfill_tank(service):
    with pytest.raises(ValueError, match="capacity"):
        service.refill_tank("T001", 150000)

    assert service.get_tank("T001").stock_ml == 100000


def test_sell_fuel(service):
    sale = service.sell_fuel("T001", 25555)

    assert sale.total_agorot == 18400
    assert sale.liters == 25.555

    assert service.get_tank("T001").stock_ml == 74445
    assert len(service.list_sales()) == 1


def test_insufficient_fuel(service):
    with pytest.raises(ValueError, match="Insufficient"):
        service.sell_fuel("T001", 150000)

    assert service.get_tank("T001").stock_ml == 100000
    assert service.list_sales() == []


@pytest.mark.parametrize("volume", [0, -100, 2.5, True])
def test_invalid_volume(service, volume):
    with pytest.raises(ValueError):
        service.sell_fuel("T001", volume)

    assert service.get_tank("T001").stock_ml == 100000


def test_price_update(service):
    first = service.sell_fuel("T001", 10000)

    service.update_price("95", 800)

    second = service.sell_fuel("T001", 10000)

    assert first.total_agorot == 7200
    assert second.total_agorot == 8000

    saved = service.list_sales()

    assert saved[1].price_agorot_per_liter == 720
    assert saved[0].price_agorot_per_liter == 800


def test_missing_fuel_type(service):
    with pytest.raises(LookupError):
        service.add_tank(
            "T002", "999", 200000, 100000
        )


def test_duplicate_tank(service):
    with pytest.raises(ValueError, match="already exists"):
        service.add_tank(
            "T001", "95", 200000, 100000
        )


def test_multiple_tanks(service):
    service.add_tank(
        "T002", "95", 300000, 200000
    )

    service.update_price("95", 750)

    first = service.sell_fuel("T001", 10000)
    second = service.sell_fuel("T002", 10000)

    assert len(service.list_tanks()) == 2
    assert first.total_agorot == second.total_agorot
    assert first.total_agorot == 7500


def test_transaction_rollback(service):
    db_path = service.repository.db_path

    with closing(connect(db_path)) as conn:
        with conn:
            conn.execute("""
                CREATE TRIGGER fail_fuel_sale
                BEFORE INSERT ON FuelSales
                BEGIN
                    SELECT RAISE(ABORT, 'Simulated failure');
                END;
            """)

    with pytest.raises(sqlite3.IntegrityError):
        service.sell_fuel("T001", 10000)

    assert service.get_tank("T001").stock_ml == 100000
    assert service.list_sales() == []


def test_low_fuel(service):
    service.sell_fuel("T001", 60000)

    tanks = service.get_low_fuel_tanks()

    assert len(tanks) == 1
    assert tanks[0].fill_percentage == 20
