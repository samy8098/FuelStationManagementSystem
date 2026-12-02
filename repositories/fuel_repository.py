from contextlib import closing

from database.db import connect, DEFAULT_DB
from models.fuel import FuelType, FuelTank, FuelSale


class FuelRepository:

    def __init__(self, db_path=DEFAULT_DB):
        self.db_path = db_path

    def add_fuel_type(self, fuel: FuelType):
        with closing(connect(self.db_path)) as conn:
            with conn:
                conn.execute("""
                    INSERT INTO FuelTypes
                    (fuel_code, name, price_agorot_per_liter)
                    VALUES (?, ?, ?)
                """, (
                    fuel.fuel_code,
                    fuel.name,
                    fuel.price_agorot_per_liter
                ))

    def get_fuel_types(self):
        with closing(connect(self.db_path)) as conn:
            rows = conn.execute("""
                SELECT * FROM FuelTypes
                ORDER BY fuel_code
            """).fetchall()

            return [FuelType(**dict(row)) for row in rows]

    def update_price(self, fuel_code, price):
        with closing(connect(self.db_path)) as conn:
            with conn:
                cursor = conn.execute("""
                    UPDATE FuelTypes
                    SET price_agorot_per_liter = ?
                    WHERE fuel_code = ?
                """, (price, fuel_code))

                if cursor.rowcount == 0:
                    raise LookupError("Fuel type not found")

    def add_tank(self, tank: FuelTank):
        with closing(connect(self.db_path)) as conn:
            with conn:
                cursor = conn.execute("""
                    INSERT INTO FuelTanks
                    (tank_code, fuel_code, capacity_ml, stock_ml)
                    SELECT ?, fuel_code, ?, ?
                    FROM FuelTypes
                    WHERE fuel_code = ?
                """, (
                    tank.tank_code,
                    tank.capacity_ml,
                    tank.stock_ml,
                    tank.fuel_code
                ))

                if cursor.rowcount == 0:
                    raise LookupError("Fuel type not found")

    def get_tank(self, tank_code):
        with closing(connect(self.db_path)) as conn:
            row = conn.execute("""
                SELECT * FROM FuelTanks
                WHERE tank_code = ?
            """, (tank_code,)).fetchone()

            if row is None:
                return None

            return FuelTank(**dict(row))

    def get_all_tanks(self):
        with closing(connect(self.db_path)) as conn:
            rows = conn.execute("""
                SELECT * FROM FuelTanks
                ORDER BY tank_code
            """).fetchall()

            return [FuelTank(**dict(row)) for row in rows]

    def refill(self, tank_code, volume_ml):
        with closing(connect(self.db_path)) as conn:
            with conn:
                conn.execute("BEGIN IMMEDIATE")

                tank = conn.execute("""
                    SELECT * FROM FuelTanks
                    WHERE tank_code = ?
                """, (tank_code,)).fetchone()

                if tank is None:
                    raise LookupError("Tank not found")

                if tank["stock_ml"] + volume_ml > tank["capacity_ml"]:
                    raise ValueError("Tank capacity exceeded")

                conn.execute("""
                    UPDATE FuelTanks
                    SET stock_ml = stock_ml + ?
                    WHERE tank_code = ?
                """, (volume_ml, tank_code))

    def sell(self, tank_code, volume_ml):
        with closing(connect(self.db_path)) as conn:
            with conn:
                conn.execute("BEGIN IMMEDIATE")

                tank = conn.execute("""
                    SELECT FuelTanks.*,
                           FuelTypes.price_agorot_per_liter
                    FROM FuelTanks
                    INNER JOIN FuelTypes
                    ON FuelTanks.fuel_code = FuelTypes.fuel_code
                    WHERE tank_code = ?
                """, (tank_code,)).fetchone()

                if tank is None:
                    raise LookupError("Tank not found")

                if volume_ml > tank["stock_ml"]:
                    raise ValueError("Insufficient fuel")

                price = tank["price_agorot_per_liter"]

                total = (volume_ml * price + 500) // 1000

                conn.execute("""
                    UPDATE FuelTanks
                    SET stock_ml = stock_ml - ?
                    WHERE tank_code = ?
                """, (volume_ml, tank_code))

                cursor = conn.execute("""
                    INSERT INTO FuelSales
                    (tank_code, volume_ml,
                     price_agorot_per_liter, total_agorot)
                    VALUES (?, ?, ?, ?)
                """, (
                    tank_code,
                    volume_ml,
                    price,
                    total
                ))

                row = conn.execute("""
                    SELECT * FROM FuelSales
                    WHERE sale_id = ?
                """, (cursor.lastrowid,)).fetchone()

                return FuelSale(**dict(row))

    def get_sales(self):
        with closing(connect(self.db_path)) as conn:
            rows = conn.execute("""
                SELECT * FROM FuelSales
                ORDER BY sale_id DESC
            """).fetchall()

            return [FuelSale(**dict(row)) for row in rows]
