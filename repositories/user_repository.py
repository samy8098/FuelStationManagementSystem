from contextlib import closing

from database.db import connect, DEFAULT_DB
from models.user import User


class UserRepository:

    def __init__(self, db_path=DEFAULT_DB):
        self.db_path = db_path

    @staticmethod
    def _to_user(row):
        return User(
            user_id=row["user_id"],
            username=row["username"],
            role=row["role"],
            active=bool(row["active"])
        )

    def add(self, username, password_hash, role, first=False):
        with closing(connect(self.db_path)) as conn:
            with conn:
                conn.execute("BEGIN IMMEDIATE")

                if first:
                    count = conn.execute(
                        "SELECT COUNT(*) FROM Users"
                    ).fetchone()[0]

                    if count != 0:
                        raise ValueError(
                            "Initial setup already completed"
                        )

                    if role != "Admin":
                        raise ValueError(
                            "First user must be Admin"
                        )

                cursor = conn.execute("""
                    INSERT INTO Users
                    (username, password_hash, role)
                    VALUES (?, ?, ?)
                """, (
                    username,
                    password_hash,
                    role
                ))

                return cursor.lastrowid

    def get_credentials(self, username):
        with closing(connect(self.db_path)) as conn:
            row = conn.execute("""
                SELECT * FROM Users
                WHERE username = ?
            """, (username,)).fetchone()

            return dict(row) if row is not None else None

    def get_by_id(self, user_id):
        with closing(connect(self.db_path)) as conn:
            row = conn.execute("""
                SELECT * FROM Users
                WHERE user_id = ?
            """, (user_id,)).fetchone()

            if row is None:
                return None

            return self._to_user(row)

    def get_all(self):
        with closing(connect(self.db_path)) as conn:
            rows = conn.execute("""
                SELECT * FROM Users
                ORDER BY username
            """).fetchall()

            return [
                self._to_user(row)
                for row in rows
            ]

    def has_users(self):
        with closing(connect(self.db_path)) as conn:
            return conn.execute(
                "SELECT COUNT(*) FROM Users"
            ).fetchone()[0] > 0

    def set_active(self, user_id, active):
        with closing(connect(self.db_path)) as conn:
            with conn:
                conn.execute("BEGIN IMMEDIATE")

                row = conn.execute("""
                    SELECT role FROM Users
                    WHERE user_id = ?
                """, (user_id,)).fetchone()

                if row is None:
                    raise LookupError("User not found")

                if row["role"] == "Admin" and not active:
                    raise ValueError(
                        "Admin accounts cannot be disabled"
                    )

                conn.execute("""
                    UPDATE Users
                    SET active = ?
                    WHERE user_id = ?
                """, (int(active), user_id))
