import sqlite3

from models.fuel import FuelType, FuelTank
from repositories.fuel_repository import FuelRepository


class FuelService:

    def __init__(self, repository: FuelRepository):
        self.repository = repository

    @staticmethod
    def _text(value):
        if not isinstance(value, str) or not value.strip():
            raise ValueError("Text field is required")

        return value.strip()

    @staticmethod
    def _integer(value, minimum, maximum):
        if type(value) is not int:
            raise ValueError("Expected an integer")

        if not minimum <= value <= maximum:
            raise ValueError("Value out of range")

    def add_fuel_type(self, fuel_code, name, price):
        fuel_code = self._text(fuel_code)
        name = self._text(name)

        self._integer(price, 0, 1000000)

        try:
            self.repository.add_fuel_type(
                FuelType(fuel_code, name, price)
            )
        except sqlite3.IntegrityError as error:
            if error.sqlite_errorcode in (
                sqlite3.SQLITE_CONSTRAINT_PRIMARYKEY,
                sqlite3.SQLITE_CONSTRAINT_UNIQUE
            ):
                raise ValueError("Fuel type already exists") from error

            raise

    def list_fuel_types(self):
        return self.repository.get_fuel_types()

    def update_price(self, fuel_code, price):
        fuel_code = self._text(fuel_code)

        self._integer(price, 0, 1000000)

        self.repository.update_price(fuel_code, price)

    def add_tank(
        self, tank_code, fuel_code,
        capacity_ml, stock_ml=0
    ):
        tank_code = self._text(tank_code)
        fuel_code = self._text(fuel_code)

        self._integer(capacity_ml, 1, 1000000000)
        self._integer(stock_ml, 0, capacity_ml)

        tank = FuelTank(
            tank_code,
            fuel_code,
            capacity_ml,
            stock_ml
        )

        try:
            self.repository.add_tank(tank)
        except sqlite3.IntegrityError as error:
            if error.sqlite_errorcode in (
                sqlite3.SQLITE_CONSTRAINT_PRIMARYKEY,
                sqlite3.SQLITE_CONSTRAINT_UNIQUE
            ):
                raise ValueError("Tank already exists") from error

            raise

    def get_tank(self, tank_code):
        return self.repository.get_tank(
            self._text(tank_code)
        )

    def list_tanks(self):
        return self.repository.get_all_tanks()

    def refill_tank(self, tank_code, volume_ml):
        tank_code = self._text(tank_code)

        self._integer(volume_ml, 1, 1000000000)

        self.repository.refill(tank_code, volume_ml)

    def sell_fuel(self, tank_code, volume_ml):
        tank_code = self._text(tank_code)

        self._integer(volume_ml, 1, 1000000000)

        return self.repository.sell(tank_code, volume_ml)

    def get_low_fuel_tanks(self):
        return [
            tank for tank in self.list_tanks()
            if tank.is_low_stock
        ]

    def list_sales(self):
        return self.repository.get_sales()
