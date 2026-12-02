from dataclasses import dataclass


@dataclass(frozen=True)
class SaleItem:
    product_id: int
    sku: str
    quantity: int
    unit_price_agorot: int

    @property
    def total_agorot(self) -> int:
        return self.quantity * self.unit_price_agorot


@dataclass(frozen=True)
class Sale:
    sale_id: int
    sale_date: str
    items: tuple[SaleItem, ...]

    @property
    def total_agorot(self) -> int:
        return sum(item.total_agorot for item in self.items)
