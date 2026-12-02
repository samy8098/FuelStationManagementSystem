import sqlite3

from PySide6.QtGui import QColor

from PySide6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QFormLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QHeaderView,
    QAbstractItemView,
    QDialog,
    QDialogButtonBox,
    QSpinBox,
    QDoubleSpinBox,
    QCheckBox,
    QInputDialog,
    QMessageBox
)


class ProductDialog(QDialog):

    def __init__(self, product=None, parent=None):
        super().__init__(parent)

        self.setWindowTitle(
            "Edit Product" if product else "Add Product"
        )

        self.setMinimumWidth(400)

        layout = QFormLayout(self)

        self.sku = QLineEdit()
        self.name = QLineEdit()

        self.price = QDoubleSpinBox()
        self.price.setDecimals(2)
        self.price.setRange(0, 10_000_000)
        self.price.setPrefix("₪ ")

        self.quantity = QSpinBox()
        self.quantity.setRange(0, 1_000_000_000)

        self.min_stock = QSpinBox()
        self.min_stock.setRange(0, 1_000_000_000)

        layout.addRow("SKU", self.sku)
        layout.addRow("Product name", self.name)
        layout.addRow("Price", self.price)

        if product is None:
            layout.addRow("Initial quantity", self.quantity)

        layout.addRow("Minimum stock", self.min_stock)

        if product is not None:
            self.sku.setText(product.sku)
            self.sku.setReadOnly(True)

            self.name.setText(product.name)

            self.price.setValue(
                product.price_agorot / 100
            )

            self.min_stock.setValue(product.min_stock)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok
            | QDialogButtonBox.StandardButton.Cancel
        )

        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)

        layout.addRow(buttons)

    def get_data(self):
        return (
            self.sku.text(),
            self.name.text(),
            round(self.price.value() * 100),
            self.quantity.value(),
            self.min_stock.value()
        )


class InventoryPage(QWidget):

    def __init__(self, session):
        super().__init__()

        self.session = session
        self.products = {}

        layout = QVBoxLayout(self)
        layout.setSpacing(15)

        title = QLabel("Inventory Management")
        title.setObjectName("pageTitle")
        layout.addWidget(title)

        layout.addWidget(
            QLabel("Manage products and stock levels")
        )

        search_layout = QHBoxLayout()

        self.search = QLineEdit()
        self.search.setPlaceholderText(
            "Search by product name or SKU"
        )

        self.search.returnPressed.connect(self.refresh)

        search_button = QPushButton("Search")
        search_button.clicked.connect(self.refresh)

        search_layout.addWidget(self.search)
        search_layout.addWidget(search_button)

        layout.addLayout(search_layout)

        self.low_stock_only = QCheckBox(
            "Show low-stock products only"
        )

        self.low_stock_only.toggled.connect(self.refresh)

        layout.addWidget(self.low_stock_only)

        actions = QHBoxLayout()

        if self.session.can("inventory.manage"):

            add_button = QPushButton("Add Product")
            add_button.clicked.connect(self.add_product)

            edit_button = QPushButton("Edit Product")
            edit_button.clicked.connect(self.edit_product)

            stock_button = QPushButton("Adjust Stock")
            stock_button.clicked.connect(self.adjust_stock)

            actions.addWidget(add_button)
            actions.addWidget(edit_button)
            actions.addWidget(stock_button)

        refresh_button = QPushButton("Refresh")
        refresh_button.clicked.connect(self.refresh)

        actions.addWidget(refresh_button)

        layout.addLayout(actions)

        self.table = QTableWidget()

        self.table.setColumnCount(6)

        self.table.setHorizontalHeaderLabels([
            "SKU",
            "Product",
            "Price",
            "Quantity",
            "Min Stock",
            "Status"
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

        self.summary = QLabel()
        layout.addWidget(self.summary)

        self.refresh()

    def refresh(self):
        try:
            keyword = self.search.text().strip()

            if keyword:
                products = self.session.search_products(
                    keyword
                )
            else:
                products = self.session.list_products()

            if self.low_stock_only.isChecked():
                products = [
                    product for product in products
                    if product.is_low_stock()
                ]

        except (
            ValueError,
            PermissionError,
            sqlite3.Error
        ) as error:
            self.show_error(error)
            return

        self.products = {
            product.sku: product
            for product in products
        }

        self.table.clearSelection()
        self.table.setRowCount(len(products))

        for row, product in enumerate(products):

            status = (
                "Out of Stock"
                if product.quantity == 0
                else "Low Stock"
                if product.is_low_stock()
                else "In Stock"
            )

            values = [
                product.sku,
                product.name,
                f"₪{product.price_agorot / 100:.2f}",
                str(product.quantity),
                str(product.min_stock),
                status
            ]

            for column, value in enumerate(values):

                item = QTableWidgetItem(value)

                if column == 5:
                    color = (
                        "#f87171"
                        if product.quantity == 0
                        else "#fbbf24"
                        if product.is_low_stock()
                        else "#86efac"
                    )

                    item.setForeground(QColor(color))

                self.table.setItem(row, column, item)

        self.summary.setText(
            f"Showing {len(products)} products"
        )

    def selected_product(self):
        rows = self.table.selectionModel().selectedRows()

        if not rows:
            QMessageBox.warning(
                self,
                "Select Product",
                "Please select a product first."
            )

            return None

        sku = self.table.item(
            rows[0].row(), 0
        ).text()

        return self.products[sku]

    def show_error(self, error):
        message = (
            "Unable to complete database operation."
            if isinstance(error, sqlite3.Error)
            else str(error)
        )

        QMessageBox.warning(
            self, "Operation Failed", message
        )

    def execute_action(self, action):
        try:
            action()

        except (
            ValueError,
            LookupError,
            PermissionError,
            OverflowError,
            sqlite3.Error
        ) as error:
            self.show_error(error)
            return

        self.refresh()

    def add_product(self):
        dialog = ProductDialog(parent=self)

        if dialog.exec() == QDialog.DialogCode.Accepted:
            data = dialog.get_data()

            self.execute_action(
                lambda: self.session.add_product(*data)
            )

    def edit_product(self):
        product = self.selected_product()

        if product is None:
            return

        dialog = ProductDialog(product, self)

        if dialog.exec() == QDialog.DialogCode.Accepted:

            sku, name, price, _, min_stock = (
                dialog.get_data()
            )

            self.execute_action(
                lambda: self.session.update_product(
                    sku, name, price, min_stock
                )
            )

    def adjust_stock(self):
        product = self.selected_product()

        if product is None:
            return

        amount, accepted = QInputDialog.getInt(
            self,
            "Adjust Stock",
            "Enter positive amount to add,\n"
            "or negative amount to remove:",
            1,
            -1_000_000_000,
            1_000_000_000,
            1
        )

        if accepted:
            self.execute_action(
                lambda: self.session.adjust_stock(
                    product.sku, amount
                )
            )
