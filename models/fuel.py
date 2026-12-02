from dataclasses import dataclass


@dataclass(frozen=True)
class FuelType:
    fuel_code: str
    name: str
    price_agorot_per_liter: int


@dataclass(frozen=True)
class FuelTank:
    tank_code: str
    fuel_code: str
    capacity_ml: int
    stock_ml: int

    @property
    def capacity_liters(self) -> float:
        return self.capacity_ml / 1000

    @property
    def stock_liters(self) -> float:
        return self.stock_ml / 1000

    @property
    def fill_percentage(self) -> float:
        return self.stock_ml / self.capacity_ml * 100

    @property
    def is_low_stock(self) -> bool:
        return self.stock_ml * 5 <= self.capacity_ml


@dataclass(frozen=True)
class FuelSale:
    sale_id: int
    tank_code: str
    volume_ml: int
    price_agorot_per_liter: int
    total_agorot: int
    sale_date: str

    @property
    def liters(self) -> float:
        return self.volume_ml / 1000
