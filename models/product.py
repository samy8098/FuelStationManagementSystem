class Product:
    def __init__(
        self,
        sku: str,
        name: str,
        price_agorot: int,
        quantity: int,
        min_stock: int
    ):
        if not sku.strip() or not name.strip():
            raise ValueError("SKU and name are required")

        if price_agorot < 0:
            raise ValueError("Price cannot be negative")

        if quantity < 0 or min_stock < 0:
            raise ValueError("Stock cannot be negative")

        self.sku = sku.strip()
        self.name = name.strip()
        self.price_agorot = price_agorot
        self.quantity = quantity
        self.min_stock = min_stock

    def add_stock(self, amount: int):
        if amount <= 0:
            raise ValueError("Amount must be positive")

        self.quantity += amount

    def remove_stock(self, amount: int):
        if amount <= 0:
            raise ValueError("Amount must be positive")

        if amount > self.quantity:
            raise ValueError("Insufficient stock")

        self.quantity -= amount

    def is_low_stock(self) -> bool:
        return self.quantity <= self.min_stock