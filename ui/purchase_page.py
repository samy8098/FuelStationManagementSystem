import sqlite3

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor

from PySide6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QFormLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QComboBox,
    QSpinBox,
    QDoubleSpinBox,
    QTableWidget,
    QTableWidgetItem,
    QHeaderView,
    QAbstractItemView,
    QDialog,
    QDialogButtonBox,
    QMessageBox
)


def create_table(headers):
    table = QTableWidget()

    table.setColumnCount(len(headers))
    table.setHorizontalHeaderLabels(headers)

    table.setEditTriggers(
        QAbstractItemView.EditTrigger.NoEditTriggers
    )

    table.setSelectionBehavior(
        QAbstractItemView.SelectionBehavior.SelectRows
    )

    table.setSelectionMode(
        QAbstractItemView.SelectionMode.SingleSelection
    )

    table.horizontalHeader().setSectionResizeMode(
        QHeaderView.ResizeMode.Stretch
    )

    table.verticalHeader().setVisible(False)

    return table


def fill_table(table, rows):
    table.clearSelection()
    table.setRowCount(len(rows))

    for row, values in enumerate(rows):
        for column, value in enumerate(values):
            table.setItem(
                row,
                column,
                QTableWidgetItem(str(value))
            )


class SupplierDialog(QDialog):

    def __init__(self, parent=None):
        super().__init__(parent)

        self.setWindowTitle("Add Supplier")
        self.setMinimumWidth(420)

        layout = QFormLayout(self)

        self.code = QLineEdit()
        self.name = QLineEdit()
        self.phone = QLineEdit()
        self.email = QLineEdit()

        layout.addRow("Supplier Code", self.code)
        layout.addRow("Supplier Name", self.name)
        layout.addRow("Phone", self.phone)
        layout.addRow("Email", self.email)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok
            | QDialogButtonBox.StandardButton.Cancel
        )

        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)

        layout.addRow(buttons)

    def get_data(self):
        return (
            self.code.text(),
            self.name.text(),
            self.phone.text(),
            self.email.text()
        )


class PurchaseOrderDialog(QDialog):

    def __init__(self, suppliers, products, parent=None):
        super().__init__(parent)

        self.setWindowTitle("Create Purchase Order")
        self.resize(750, 500)

        self.items = {}

        self.products = {
            product.sku: product
            for product in products
        }

        layout = QVBoxLayout(self)

        form = QFormLayout()

        self.supplier = QComboBox()

        for supplier in suppliers:
            self.supplier.addItem(
                f"{supplier.supplier_code} - {supplier.name}",
                supplier.supplier_code
            )

        self.product = QComboBox()

        for product in products:
            self.product.addItem(
                f"{product.sku} - {product.name}",
                product.sku
            )

        self.quantity = QSpinBox()
        self.quantity.setRange(1, 1_000_000_000)

        self.cost = QDoubleSpinBox()
        self.cost.setDecimals(2)
        self.cost.setRange(0, 10000)
        self.cost.setPrefix("₪ ")

        form.addRow("Supplier", self.supplier)
        form.addRow("Product", self.product)
        form.addRow("Quantity", self.quantity)
        form.addRow("Purchase Cost per Unit", self.cost)

        layout.addLayout(form)

        actions = QHBoxLayout()

        add_button = QPushButton("Add / Update Item")
        add_button.clicked.connect(self.add_item)

        remove_button = QPushButton("Remove Item")
        remove_button.clicked.connect(self.remove_item)

        actions.addWidget(add_button)
        actions.addWidget(remove_button)

        layout.addLayout(actions)

        self.table = create_table([
            "SKU",
            "Product",
            "Quantity",
            "Unit Cost",
            "Subtotal"
        ])

        layout.addWidget(self.table, 1)

        self.total = QLabel("Total Cost: ₪0.00")
        self.total.setObjectName("statValue")

        layout.addWidget(self.total)

        self.buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok
            | QDialogButtonBox.StandardButton.Cancel
        )

        self.buttons.accepted.connect(self.accept)
        self.buttons.rejected.connect(self.reject)

        layout.addWidget(self.buttons)

        self.refresh()

    def add_item(self):
        sku = self.product.currentData()

        if sku is None:
            return

        self.items[sku] = (
            self.quantity.value(),
            round(self.cost.value() * 100)
        )

        self.refresh()

    def remove_item(self):
        rows = self.table.selectionModel().selectedRows()

        if not rows:
            QMessageBox.warning(
                self,
                "Selection Required",
                "Please select an item first."
            )
            return

        sku = self.table.item(
            rows[0].row(), 0
        ).text()

        self.items.pop(sku, None)

        self.refresh()

    def refresh(self):
        rows = []
        total = 0

        for sku, (quantity, cost) in self.items.items():
            subtotal = quantity * cost
            total += subtotal

            rows.append((
                sku,
                self.products[sku].name,
                quantity,
                f"₪{cost / 100:.2f}",
                f"₪{subtotal / 100:,.2f}"
            ))

        fill_table(self.table, rows)

        self.total.setText(
            f"Total Cost: ₪{total / 100:,.2f}"
        )

        self.buttons.button(
            QDialogButtonBox.StandardButton.Ok
        ).setEnabled(
            bool(self.items)
            and self.supplier.currentData() is not None
        )

    def get_data(self):
        return (
            self.supplier.currentData(),
            dict(self.items)
        )


class PurchasePage(QWidget):

    def __init__(self, session):
        super().__init__()

        self.session = session

        layout = QVBoxLayout(self)
        layout.setSpacing(12)

        title = QLabel("Suppliers & Purchase Orders")
        title.setObjectName("pageTitle")

        layout.addWidget(title)

        self.summary = QLabel()
        layout.addWidget(self.summary)

        layout.addWidget(QLabel("Suppliers"))

        self.suppliers_table = create_table([
            "Code",
            "Supplier Name",
            "Phone",
            "Email"
        ])

        layout.addWidget(self.suppliers_table, 1)

        supplier_actions = QHBoxLayout()

        self.add_button(
            supplier_actions,
            "Add Supplier",
            self.add_supplier
        )

        self.add_button(
            supplier_actions,
            "Refresh",
            self.refresh
        )

        layout.addLayout(supplier_actions)

        layout.addWidget(QLabel("Purchase Orders"))

        self.orders_table = create_table([
            "Order ID",
            "Supplier",
            "Order Date (UTC)",
            "Total Cost",
            "Status"
        ])

        layout.addWidget(self.orders_table, 2)

        actions = QHBoxLayout()

        self.add_button(
            actions,
            "Create Order",
            self.create_order
        )

        self.add_button(
            actions,
            "View Details",
            self.view_details
        )

        self.add_button(
            actions,
            "Receive Order",
            self.receive_order
        )

        self.add_button(
            actions,
            "Cancel Order",
            self.cancel_order
        )

        layout.addLayout(actions)

        self.refresh()

    def add_button(self, layout, text, action):
        button = QPushButton(text)

        button.clicked.connect(
            lambda checked=False: self.execute(action)
        )

        layout.addWidget(button)

    def execute(self, action):
        try:
            action()

        except (
            ValueError,
            LookupError,
            PermissionError,
            OverflowError,
            sqlite3.Error
        ) as error:

            message = (
                "Unable to complete database operation."
                if isinstance(error, sqlite3.Error)
                else str(error)
            )

            QMessageBox.warning(
                self,
                "Operation Failed",
                message
            )

    def refresh(self):
        suppliers = self.session.list_suppliers()
        orders = self.session.list_purchase_orders()

        pending = sum(
            order.status == "Pending"
            for order in orders
        )

        received = sum(
            order.status == "Received"
            for order in orders
        )

        self.summary.setText(
            f"Suppliers: {len(suppliers)}  |  "
            f"Pending: {pending}  |  "
            f"Received: {received}"
        )

        fill_table(
            self.suppliers_table,
            [
                (
                    supplier.supplier_code,
                    supplier.name,
                    supplier.phone,
                    supplier.email
                )
                for supplier in suppliers
            ]
        )

        fill_table(
            self.orders_table,
            [
                (
                    order.order_id,
                    order.supplier_code,
                    order.order_date,
                    f"₪{order.total_agorot / 100:,.2f}",
                    order.status
                )
                for order in orders
            ]
        )

        colors = {
            "Pending": "#fbbf24",
            "Received": "#86efac",
            "Cancelled": "#f87171"
        }

        for row, order in enumerate(orders):
            self.orders_table.item(
                row, 4
            ).setForeground(
                QColor(colors[order.status])
            )

    def selected_order(self):
        rows = (
            self.orders_table.selectionModel()
            .selectedRows()
        )

        if not rows:
            QMessageBox.warning(
                self,
                "Selection Required",
                "Please select a purchase order first."
            )
            return None

        order_id = int(
            self.orders_table.item(
                rows[0].row(), 0
            ).text()
        )

        order = self.session.get_purchase_order(
            order_id
        )

        if order is None:
            raise LookupError("Order not found")

        return order

    def add_supplier(self):
        dialog = SupplierDialog(self)

        if dialog.exec() == QDialog.DialogCode.Accepted:
            self.session.add_supplier(
                *dialog.get_data()
            )

            self.refresh()

    def create_order(self):
        suppliers = self.session.list_suppliers()
        products = self.session.list_products()

        if not suppliers:
            raise ValueError("Add a supplier first")

        if not products:
            raise ValueError("Add products first")

        dialog = PurchaseOrderDialog(
            suppliers, products, self
        )

        if dialog.exec() == QDialog.DialogCode.Accepted:
            order_id = self.session.create_purchase_order(
                *dialog.get_data()
            )

            self.refresh()

            QMessageBox.information(
                self,
                "Order Created",
                f"Purchase order #{order_id} created."
            )

    def view_details(self):
        order = self.selected_order()

        if order is None:
            return

        lines = [
            f"Order ID: {order.order_id}",
            f"Supplier: {order.supplier_code}",
            f"Status: {order.status}",
            f"Order Date (UTC): {order.order_date}",
            f"Received At (UTC): {order.received_at or '-'}",
            "",
            "-" * 35
        ]

        for item in order.items:
            lines.append(
                f"{item.sku} | "
                f"{item.quantity} x "
                f"₪{item.unit_cost_agorot / 100:.2f}"
            )

            lines.append(
                f"Subtotal: ₪{item.total_agorot / 100:.2f}"
            )

        lines.extend([
            "",
            "-" * 35,
            f"Total Cost: ₪{order.total_agorot / 100:,.2f}"
        ])

        message = QMessageBox(self)
        message.setWindowTitle("Purchase Order Details")
        message.setTextFormat(Qt.TextFormat.PlainText)
        message.setText("\n".join(lines))
        message.exec()

    def receive_order(self):
        order = self.selected_order()

        if order is None:
            return

        if order.status != "Pending":
            raise ValueError("Order is not pending")

        answer = QMessageBox.question(
            self,
            "Receive Order",
            f"Receive order #{order.order_id}?\n\n"
            "This will increase product stock."
        )

        if answer != QMessageBox.StandardButton.Yes:
            return

        self.session.receive_purchase_order(
            order.order_id
        )

        self.refresh()

        QMessageBox.information(
            self,
            "Order Received",
            "Order received. Inventory updated."
        )

    def cancel_order(self):
        order = self.selected_order()

        if order is None:
            return

        if order.status != "Pending":
            raise ValueError("Order is not pending")

        answer = QMessageBox.question(
            self,
            "Cancel Order",
            f"Cancel order #{order.order_id}?"
        )

        if answer != QMessageBox.StandardButton.Yes:
            return

        self.session.cancel_purchase_order(
            order.order_id
        )

        self.refresh()
