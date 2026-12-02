import sqlite3

from PySide6.QtCore import Qt

from PySide6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QComboBox,
    QSpinBox,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QHeaderView,
    QAbstractItemView,
    QInputDialog,
    QMessageBox
)


class SalesPage(QWidget):

    def __init__(self, session):
        super().__init__()

        self.session = session
        self.products = {}
        self.cart = {}

        layout = QVBoxLayout(self)
        layout.setSpacing(15)

        title = QLabel("Point of Sale")
        title.setObjectName("pageTitle")
        layout.addWidget(title)

        layout.addWidget(
            QLabel("Select products and complete sales")
        )

        controls = QHBoxLayout()

        self.product_selector = QComboBox()

        self.quantity = QSpinBox()
        self.quantity.setRange(1, 1_000_000)

        add_button = QPushButton("Add to Cart")
        add_button.clicked.connect(self.add_to_cart)

        controls.addWidget(self.product_selector, 1)
        controls.addWidget(QLabel("Quantity"))
        controls.addWidget(self.quantity)
        controls.addWidget(add_button)

        layout.addLayout(controls)

        self.table = QTableWidget()
        self.table.setColumnCount(5)

        self.table.setHorizontalHeaderLabels([
            "SKU",
            "Product",
            "Quantity",
            "Unit Price",
            "Subtotal"
        ])

        self.table.setEditTriggers(
            QAbstractItemView.EditTrigger.NoEditTriggers
        )

        self.table.setSelectionBehavior(
            QAbstractItemView.SelectionBehavior.SelectRows
        )

        self.table.setSelectionMode(
            QAbstractItemView.SelectionMode.SingleSelection
        )

        self.table.horizontalHeader().setSectionResizeMode(
            QHeaderView.ResizeMode.Stretch
        )

        self.table.verticalHeader().setVisible(False)

        layout.addWidget(self.table, 1)

        actions = QHBoxLayout()

        remove_button = QPushButton("Remove Item")
        remove_button.clicked.connect(self.remove_item)

        clear_button = QPushButton("Clear Cart")
        clear_button.clicked.connect(self.clear_cart)

        refresh_button = QPushButton("Refresh Products")
        refresh_button.clicked.connect(
            self.refresh_products
        )

        receipt_button = QPushButton("Find Receipt")
        receipt_button.clicked.connect(self.find_receipt)

        actions.addWidget(remove_button)
        actions.addWidget(clear_button)
        actions.addWidget(refresh_button)
        actions.addWidget(receipt_button)

        layout.addLayout(actions)

        self.total_label = QLabel("Estimated Total: ₪0.00")
        self.total_label.setObjectName("statValue")

        layout.addWidget(self.total_label)

        self.complete_button = QPushButton("Complete Sale")

        self.complete_button.clicked.connect(
            self.complete_sale
        )

        layout.addWidget(self.complete_button)

        self.refresh_products()
        self.refresh_cart()

    def show_error(self, error):
        message = (
            "Unable to complete database operation."
            if isinstance(error, sqlite3.Error)
            else str(error)
        )

        QMessageBox.warning(
            self, "Operation Failed", message
        )

    def refresh_products(self):
        try:
            products = self.session.list_products()

        except (
            ValueError,
            PermissionError,
            sqlite3.Error
        ) as error:
            self.show_error(error)
            return False

        self.products = {
            product.sku: product
            for product in products
        }

        self.product_selector.clear()

        for product in products:

            if product.quantity > 0:

                self.product_selector.addItem(
                    f"{product.sku} - "
                    f"{product.name} - "
                    f"₪{product.price_agorot / 100:.2f} "
                    f"(Stock: {product.quantity})",
                    product.sku
                )

        self.refresh_cart()

        return True

    def add_to_cart(self):
        sku = self.product_selector.currentData()

        if sku is None:
            QMessageBox.warning(
                self,
                "No Product",
                "No available product selected."
            )
            return

        product = self.products[sku]

        quantity = self.quantity.value()

        new_quantity = (
            self.cart.get(sku, 0) + quantity
        )

        if new_quantity > product.quantity:
            QMessageBox.warning(
                self,
                "Insufficient Stock",
                "Requested quantity exceeds available stock."
            )
            return

        self.cart[sku] = new_quantity

        self.refresh_cart()

    def refresh_cart(self):
        self.table.clearSelection()
        self.table.setRowCount(len(self.cart))

        total = 0
        valid = True

        for row, (sku, quantity) in enumerate(
            self.cart.items()
        ):
            product = self.products.get(sku)

            if product is None:
                valid = False

                values = [
                    sku,
                    "Unavailable",
                    str(quantity),
                    "-",
                    "-"
                ]

            else:
                subtotal = (
                    product.price_agorot * quantity
                )

                total += subtotal

                if quantity > product.quantity:
                    valid = False

                values = [
                    sku,
                    product.name,
                    str(quantity),
                    f"₪{product.price_agorot / 100:.2f}",
                    f"₪{subtotal / 100:.2f}"
                ]

            for column, value in enumerate(values):
                self.table.setItem(
                    row,
                    column,
                    QTableWidgetItem(value)
                )

        self.total_label.setText(
            f"Estimated Total: ₪{total / 100:,.2f}"
        )

        self.complete_button.setEnabled(
            bool(self.cart) and valid
        )

    def remove_item(self):
        rows = self.table.selectionModel().selectedRows()

        if not rows:
            QMessageBox.warning(
                self,
                "Select Item",
                "Please select an item first."
            )
            return

        sku = self.table.item(
            rows[0].row(), 0
        ).text()

        self.cart.pop(sku, None)

        self.refresh_cart()

    def clear_cart(self):
        self.cart.clear()
        self.refresh_cart()

    def complete_sale(self):
        if not self.cart:
            return

        if not self.refresh_products():
            return

        if not self.complete_button.isEnabled():
            QMessageBox.warning(
                self,
                "Stock Changed",
                "Please review the cart."
            )
            return

        answer = QMessageBox.question(
            self,
            "Confirm Sale",
            f"{self.total_label.text()}\n\n"
            "Complete this sale?"
        )

        if answer != QMessageBox.StandardButton.Yes:
            return

        try:
            sale = self.session.complete_sale(
                dict(self.cart)
            )

        except (
            ValueError,
            LookupError,
            PermissionError,
            OverflowError,
            sqlite3.Error
        ) as error:
            self.show_error(error)
            self.refresh_products()
            return

        self.clear_cart()

        self.refresh_products()

        self.show_receipt(sale)

    def show_receipt(self, sale):
        lines = [
            "FUEL STATION",
            "Sales Receipt",
            "",
            f"Receipt ID: {sale.sale_id}",
            f"Date (UTC): {sale.sale_date}",
            "",
            "-" * 30
        ]

        for item in sale.items:
            lines.append(
                f"{item.sku} | "
                f"{item.quantity} x "
                f"₪{item.unit_price_agorot / 100:.2f}"
            )

            lines.append(
                f"Subtotal: "
                f"₪{item.total_agorot / 100:.2f}"
            )

            lines.append("")

        lines.extend([
            "-" * 30,
            f"TOTAL: ₪{sale.total_agorot / 100:,.2f}",
            "",
            "Thank you for your purchase."
        ])

        receipt = QMessageBox(self)
        receipt.setWindowTitle("Sales Receipt")

        receipt.setTextFormat(
            Qt.TextFormat.PlainText
        )

        receipt.setText("\n".join(lines))
        receipt.exec()

    def find_receipt(self):
        sale_id, accepted = QInputDialog.getInt(
            self,
            "Find Receipt",
            "Enter receipt ID:",
            1,
            1,
            2_147_483_647
        )

        if not accepted:
            return

        try:
            sale = self.session.get_sale(sale_id)

        except (
            ValueError,
            PermissionError,
            sqlite3.Error
        ) as error:
            self.show_error(error)
            return

        if sale is None:
            QMessageBox.warning(
                self,
                "Receipt Not Found",
                "No receipt exists with this ID."
            )
            return

        self.show_receipt(sale)
