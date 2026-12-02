import pytest

from database.db import initialize_database
from repositories.user_repository import UserRepository
from services.auth_service import AuthService


PASSWORD = "Test-Only-Password-2026"


@pytest.fixture
def setup(tmp_path):
    db_path = tmp_path / "test.db"

    initialize_database(db_path)

    repository = UserRepository(db_path)
    auth = AuthService(repository)

    auth.bootstrap_admin("admin", PASSWORD)

    token = auth.login("admin", PASSWORD)

    return auth, token, repository


def test_initial_admin(setup):
    auth, token, _ = setup

    user = auth.current_user(token)

    assert user.username == "admin"
    assert user.role == "Admin"
    assert user.active is True
    assert auth.needs_setup() is False


def test_bootstrap_twice(setup):
    auth, _, _ = setup

    with pytest.raises(ValueError):
        auth.bootstrap_admin("admin2", PASSWORD)


def test_password_not_plaintext(setup):
    _, _, repository = setup

    row = repository.get_credentials("admin")

    assert row["password_hash"] != PASSWORD
    assert PASSWORD not in row["password_hash"]

    assert row["password_hash"].startswith(
        "pbkdf2_sha256$"
    )


def test_unique_salt(setup):
    auth, token, repository = setup

    auth.create_user(
        token, "cashier", PASSWORD, "Cashier"
    )

    first = repository.get_credentials("admin")
    second = repository.get_credentials("cashier")

    assert first["password_hash"] != second["password_hash"]


def test_invalid_credentials(setup):
    auth, _, _ = setup

    with pytest.raises(PermissionError):
        auth.login("admin", "WrongPassword")

    with pytest.raises(PermissionError):
        auth.login("unknown", PASSWORD)


def test_create_user(setup):
    auth, token, _ = setup

    auth.create_user(
        token, "cashier", PASSWORD, "Cashier"
    )

    cashier_token = auth.login("cashier", PASSWORD)

    user = auth.current_user(cashier_token)

    assert user.role == "Cashier"


def test_duplicate_username(setup):
    auth, token, _ = setup

    with pytest.raises(ValueError):
        auth.create_user(
            token, "ADMIN", PASSWORD, "Cashier"
        )


def test_invalid_password(setup):
    auth, token, _ = setup

    with pytest.raises(ValueError):
        auth.create_user(
            token, "cashier", "123", "Cashier"
        )


def test_cashier_permissions(setup):
    auth, token, _ = setup

    auth.create_user(
        token, "cashier", PASSWORD, "Cashier"
    )

    cashier = auth.login("cashier", PASSWORD)

    assert auth.has_permission(
        cashier, "sales.write"
    )

    assert auth.has_permission(
        cashier, "fuel.sell"
    )

    assert not auth.has_permission(
        cashier, "payroll.read"
    )

    with pytest.raises(PermissionError):
        auth.create_user(
            cashier, "another", PASSWORD, "Admin"
        )


def test_manager_permissions(setup):
    auth, token, _ = setup

    auth.create_user(
        token, "manager", PASSWORD, "Manager"
    )

    manager = auth.login("manager", PASSWORD)

    assert auth.has_permission(
        manager, "reports.read"
    )

    assert auth.has_permission(
        manager, "inventory.manage"
    )

    assert not auth.has_permission(
        manager, "users.manage"
    )

    with pytest.raises(PermissionError):
        auth.list_users(manager)


def test_logout(setup):
    auth, token, _ = setup

    auth.logout(token)

    with pytest.raises(PermissionError):
        auth.current_user(token)


def test_deactivate_user(setup):
    auth, token, _ = setup

    user_id = auth.create_user(
        token, "cashier", PASSWORD, "Cashier"
    )

    cashier = auth.login("cashier", PASSWORD)

    auth.set_user_active(token, user_id, False)

    with pytest.raises(PermissionError):
        auth.current_user(cashier)

    with pytest.raises(PermissionError):
        auth.login("cashier", PASSWORD)

    auth.set_user_active(token, user_id, True)

    new_token = auth.login("cashier", PASSWORD)

    assert auth.current_user(new_token).active is True


def test_protect_admin(setup):
    auth, token, _ = setup

    admin = auth.current_user(token)

    with pytest.raises(ValueError):
        auth.set_user_active(
            token, admin.user_id, False
        )


def test_user_persistence(setup):
    _, _, repository = setup

    new_auth = AuthService(
        UserRepository(repository.db_path)
    )

    token = new_auth.login("admin", PASSWORD)

    assert new_auth.current_user(token).role == "Admin"
