from models.sale import Sale
from repositories.sale_repository import SaleRepository


class SalesService:

    def __init__(self, repository: SaleRepository):
        self.repository = repository

    def complete_sale(self, cart: dict[str, int]) -> Sale:
        if not isinstance(cart, dict) or not cart:
            raise ValueError("Shopping cart is empty or invalid")

        validated_cart = {}

        for sku, quantity in cart.items():
            if not isinstance(sku, str) or not sku.strip():
                raise ValueError("Invalid product SKU")

            if type(quantity) is not int or quantity <= 0:
                raise ValueError("Invalid sale quantity")

            sku = sku.strip()

            validated_cart[sku] = (
                validated_cart.get(sku, 0) + quantity
            )

        return self.repository.complete_sale(validated_cart)

    def get_sale(self, sale_id: int):
        if type(sale_id) is not int or sale_id <= 0:
            raise ValueError("Invalid sale ID")

        return self.repository.get_sale(sale_id)
