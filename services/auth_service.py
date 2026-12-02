import hashlib
import hmac
import secrets
import sqlite3

from repositories.user_repository import UserRepository


class AuthService:

    ITERATIONS = 600_000

    CASHIER_PERMISSIONS = frozenset({
        "inventory.read",
        "sales.write",
        "fuel.sell"
    })

    MANAGER_PERMISSIONS = CASHIER_PERMISSIONS | {
        "inventory.manage",
        "employees.manage",
        "shifts.manage",
        "payroll.read",
        "fuel.manage",
        "purchases.manage",
        "expiration.manage",
        "performance.manage",
        "reports.read"
    }

    PERMISSIONS = {
        "Cashier": CASHIER_PERMISSIONS,
        "Manager": MANAGER_PERMISSIONS,
        "Admin": MANAGER_PERMISSIONS | {
            "users.manage"
        }
    }

    def __init__(self, repository: UserRepository):
        self.repository = repository
        self._sessions = {}

    @staticmethod
    def _normalize_username(username):
        if not isinstance(username, str):
            raise ValueError("Invalid username")

        username = username.strip().casefold()

        if not 3 <= len(username) <= 50:
            raise ValueError(
                "Username must contain 3-50 characters"
            )

        return username

    @staticmethod
    def _validate_password(password):
        if (
            not isinstance(password, str)
            or not 15 <= len(password) <= 128
        ):
            raise ValueError(
                "Password must contain 15-128 characters"
            )

    @classmethod
    def _hash_password(cls, password):
        salt = secrets.token_bytes(16)

        derived = hashlib.pbkdf2_hmac(
            "sha256",
            password.encode("utf-8"),
            salt,
            cls.ITERATIONS
        )

        return (
            f"pbkdf2_sha256${cls.ITERATIONS}$"
            f"{salt.hex()}${derived.hex()}"
        )

    @staticmethod
    def _verify_password(password, stored_hash):
        algorithm, iterations, salt, expected = (
            stored_hash.split("$")
        )

        if algorithm != "pbkdf2_sha256":
            return False

        derived = hashlib.pbkdf2_hmac(
            "sha256",
            password.encode("utf-8"),
            bytes.fromhex(salt),
            int(iterations)
        )

        return hmac.compare_digest(
            derived,
            bytes.fromhex(expected)
        )

    def needs_setup(self):
        return not self.repository.has_users()

    def bootstrap_admin(self, username, password):
        username = self._normalize_username(username)
        self._validate_password(password)

        return self.repository.add(
            username,
            self._hash_password(password),
            "Admin",
            first=True
        )

    def login(self, username, password):
        if (
            not isinstance(password, str)
            or len(password) > 128
        ):
            raise PermissionError("Invalid credentials")

        try:
            username = self._normalize_username(username)

        except ValueError as error:
            raise PermissionError(
                "Invalid credentials"
            ) from error

        row = self.repository.get_credentials(username)

        if row is None:
            hashlib.pbkdf2_hmac(
                "sha256",
                password.encode("utf-8"),
                bytes(16),
                self.ITERATIONS
            )

            raise PermissionError("Invalid credentials")

        valid = self._verify_password(
            password,
            row["password_hash"]
        )

        if not valid or not row["active"]:
            raise PermissionError("Invalid credentials")

        token = secrets.token_urlsafe(32)

        self._sessions[token] = row["user_id"]

        return token

    def logout(self, token):
        self._sessions.pop(token, None)

    def current_user(self, token):
        user_id = self._sessions.get(token)

        if user_id is None:
            raise PermissionError("Login required")

        user = self.repository.get_by_id(user_id)

        if user is None or not user.active:
            self.logout(token)
            raise PermissionError("Account unavailable")

        return user

    def has_permission(self, token, permission):
        user = self.current_user(token)

        return permission in self.PERMISSIONS[user.role]

    def require_permission(self, token, permission):
        if not self.has_permission(token, permission):
            raise PermissionError("Access denied")

        return self.current_user(token)

    def create_user(self, token, username, password, role):
        self.require_permission(token, "users.manage")

        username = self._normalize_username(username)
        self._validate_password(password)

        if role not in self.PERMISSIONS:
            raise ValueError("Invalid role")

        try:
            return self.repository.add(
                username,
                self._hash_password(password),
                role
            )

        except sqlite3.IntegrityError as error:
            if error.sqlite_errorcode == (
                sqlite3.SQLITE_CONSTRAINT_UNIQUE
            ):
                raise ValueError(
                    "Username already exists"
                ) from error

            raise

    def list_users(self, token):
        self.require_permission(token, "users.manage")

        return self.repository.get_all()

    def set_user_active(self, token, user_id, active):
        self.require_permission(token, "users.manage")

        if type(user_id) is not int or user_id <= 0:
            raise ValueError("Invalid user ID")

        if type(active) is not bool:
            raise ValueError("Invalid account status")

        self.repository.set_active(user_id, active)

        if not active:
            for session, owner in list(self._sessions.items()):
                if owner == user_id:
                    self.logout(session)
