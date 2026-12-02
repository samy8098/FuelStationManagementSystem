from dataclasses import dataclass


@dataclass(frozen=True)
class Supplier:
    supplier_code: str
    name: str
    phone: str = ""
    email: str = ""


@dataclass(frozen=True)
class PurchaseOrderItem:
    product_id: int
    sku: str
    quantity: int
    unit_cost_agorot: int

    @property
    def total_agorot(self) -> int:
        return self.quantity * self.unit_cost_agorot


@dataclass(frozen=True)
class PurchaseOrder:
    order_id: int
    supplier_code: str
    order_date: str
    received_at: str | None
    status: str
    total_agorot: int
    items: tuple[PurchaseOrderItem, ...]
