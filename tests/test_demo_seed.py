import pytest

from contextlib import closing

from database.db import connect
from seed_demo import seed_demo

from repositories.user_repository import UserRepository
from services.auth_service import AuthService


PASSWORD = "Test-Only-Password-2026"


def test_demo_database_creation(tmp_path):

    db_path = tmp_path / "demo.db"

    seed_demo(db_path, PASSWORD)

    assert db_path.exists()

    with closing(connect(db_path)) as conn:

        counts = {
            "Products": 12,
            "Employees": 5,
            "Shifts": 9,
            "FuelTanks": 2,
            "Suppliers": 3,
            "PurchaseOrders": 3,
            "Sales": 12,
            "FuelSales": 8,
            "ProductBatches": 6,
            "MonthlyTargets": 5,
            "Users": 3
        }

        for table, expected in counts.items():

            result = conn.execute(
                f"SELECT COUNT(*) FROM {table}"
            ).fetchone()[0]

            assert result == expected

    auth = AuthService(
        UserRepository(db_path)
    )

    token = auth.login(
        "demo_admin", PASSWORD
    )

    assert auth.current_user(token).role == "Admin"


def test_demo_does_not_overwrite_database(tmp_path):

    db_path = tmp_path / "demo.db"

    db_path.write_bytes(b"existing data")

    with pytest.raises(FileExistsError):
        seed_demo(db_path, PASSWORD)

    assert db_path.read_bytes() == b"existing data"
