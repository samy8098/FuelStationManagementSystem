import sqlite3

from PySide6.QtGui import QColor

from PySide6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QHeaderView,
    QAbstractItemView,
    QInputDialog,
    QMessageBox
)


class FuelPage(QWidget):

    def __init__(self, session):
        super().__init__()

        self.session = session
        self.can_manage = session.can("fuel.manage")

        layout = QVBoxLayout(self)
        layout.setSpacing(12)

        title = QLabel("Fuel Management")
        title.setObjectName("pageTitle")

        layout.addWidget(title)

        layout.addWidget(
            QLabel("Fuel Types and Prices")
        )

        self.types_table = self.create_table([
            "Fuel Code",
            "Fuel Name",
            "Price per Liter"
        ])

        layout.addWidget(self.types_table, 1)

        layout.addWidget(
            QLabel("Fuel Tanks")
        )

        self.tanks_table = self.create_table([
            "Tank Code",
            "Fuel Type",
            "Capacity (L)",
            "Available (L)",
            "Fill Level",
            "Status"
        ])

        layout.addWidget(self.tanks_table, 2)

        actions = QHBoxLayout()

        if self.can_manage:
            self.add_button(
                actions,
                "Add Fuel Type",
                self.add_fuel_type
            )

            self.add_button(
                actions,
                "Update Price",
                self.update_price
            )

            self.add_button(
                actions,
                "Add Tank",
                self.add_tank
            )

            self.add_button(
                actions,
                "Refill Tank",
                self.refill_tank
            )

        self.add_button(
            actions,
            "Sell Fuel",
            self.sell_fuel
        )

        self.add_button(
            actions,
            "Refresh",
            self.refresh
        )

        layout.addLayout(actions)

        if self.can_manage:
            layout.addWidget(
                QLabel("Recent Fuel Sales")
            )

            self.sales_table = self.create_table([
                "Sale ID",
                "Tank",
                "Liters",
                "Price/L",
                "Total",
                "Date (UTC)"
            ])

            layout.addWidget(self.sales_table, 2)

        self.refresh()

    @staticmethod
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

    @staticmethod
    def fill_table(table, rows):
        table.clearSelection()
        table.setRowCount(len(rows))

        for row_index, values in enumerate(rows):
            for column, value in enumerate(values):
                table.setItem(
                    row_index,
                    column,
                    QTableWidgetItem(str(value))
                )

    def selected_code(self, table):
        rows = table.selectionModel().selectedRows()

        if not rows:
            QMessageBox.warning(
                self,
                "Selection Required",
                "Please select a row first."
            )

            return None

        return table.item(
            rows[0].row(), 0
        ).text()

    def refresh(self):
        fuel_types = self.session.list_fuel_types()
        tanks = self.session.list_fuel_tanks()

        sales = (
            self.session.list_fuel_sales()
            if self.can_manage
            else []
        )

        type_names = {
            fuel.fuel_code: fuel.name
            for fuel in fuel_types
        }

        self.fill_table(
            self.types_table,
            [
                (
                    fuel.fuel_code,
                    fuel.name,
                    f"₪{fuel.price_agorot_per_liter / 100:.2f}"
                )
                for fuel in fuel_types
            ]
        )

        self.fill_table(
            self.tanks_table,
            [
                (
                    tank.tank_code,
                    type_names.get(tank.fuel_code),
                    f"{tank.capacity_liters:,.3f}",
                    f"{tank.stock_liters:,.3f}",
                    f"{tank.fill_percentage:.1f}%",
                    "Low Fuel"
                    if tank.is_low_stock
                    else "Normal"
                )
                for tank in tanks
            ]
        )

        for row, tank in enumerate(tanks):
            color = (
                "#f87171"
                if tank.is_low_stock
                else "#86efac"
            )

            self.tanks_table.item(
                row, 5
            ).setForeground(QColor(color))

        if self.can_manage:
            self.fill_table(
                self.sales_table,
                [
                    (
                        sale.sale_id,
                        sale.tank_code,
                        f"{sale.liters:,.3f}",
                        f"₪{sale.price_agorot_per_liter / 100:.2f}",
                        f"₪{sale.total_agorot / 100:.2f}",
                        sale.sale_date
                    )
                    for sale in sales[:100]
                ]
            )

    def add_fuel_type(self):
        code, accepted = QInputDialog.getText(
            self,
            "Add Fuel Type",
            "Fuel code:"
        )

        if not accepted:
            return

        name, accepted = QInputDialog.getText(
            self,
            "Add Fuel Type",
            "Fuel name:"
        )

        if not accepted:
            return

        price, accepted = QInputDialog.getDouble(
            self,
            "Add Fuel Type",
            "Price per liter (NIS):",
            7.20,
            0,
            10000,
            2
        )

        if not accepted:
            return

        self.session.add_fuel_type(
            code,
            name,
            round(price * 100)
        )

        self.refresh()

    def update_price(self):
        code = self.selected_code(
            self.types_table
        )

        if code is None:
            return

        price, accepted = QInputDialog.getDouble(
            self,
            "Update Fuel Price",
            "New price per liter (NIS):",
            7.20,
            0,
            10000,
            2
        )

        if not accepted:
            return

        self.session.update_fuel_price(
            code,
            round(price * 100)
        )

        self.refresh()

    def add_tank(self):
        fuels = self.session.list_fuel_types()

        if not fuels:
            QMessageBox.warning(
                self,
                "No Fuel Types",
                "Create a fuel type first."
            )

            return

        tank_code, accepted = QInputDialog.getText(
            self,
            "Add Tank",
            "Tank code:"
        )

        if not accepted:
            return

        fuel_code, accepted = QInputDialog.getItem(
            self,
            "Add Tank",
            "Select fuel type:",
            [fuel.fuel_code for fuel in fuels],
            0,
            False
        )

        if not accepted:
            return

        capacity, accepted = QInputDialog.getDouble(
            self,
            "Tank Capacity",
            "Capacity in liters:",
            30000,
            0.001,
            1000000,
            3
        )

        if not accepted:
            return

        stock, accepted = QInputDialog.getDouble(
            self,
            "Initial Fuel Level",
            "Available liters:",
            0,
            0,
            capacity,
            3
        )

        if not accepted:
            return

        self.session.add_fuel_tank(
            tank_code,
            fuel_code,
            round(capacity * 1000),
            round(stock * 1000)
        )

        self.refresh()

    def refill_tank(self):
        code = self.selected_code(
            self.tanks_table
        )

        if code is None:
            return

        liters, accepted = QInputDialog.getDouble(
            self,
            "Refill Tank",
            "Liters to add:",
            1000,
            0.001,
            1000000,
            3
        )

        if not accepted:
            return

        self.session.refill_fuel_tank(
            code,
            round(liters * 1000)
        )

        self.refresh()

    def sell_fuel(self):
        code = self.selected_code(
            self.tanks_table
        )

        if code is None:
            return

        liters, accepted = QInputDialog.getDouble(
            self,
            "Sell Fuel",
            "Liters to sell:",
            40,
            0.001,
            1000000,
            3
        )

        if not accepted:
            return

        sale = self.session.sell_fuel(
            code,
            round(liters * 1000)
        )

        QMessageBox.information(
            self,
            "Fuel Sale Completed",
            f"Receipt ID: {sale.sale_id}\n"
            f"Volume: {sale.liters:.3f} L\n"
            f"Price/L: ₪{sale.price_agorot_per_liter / 100:.2f}\n"
            f"Total: ₪{sale.total_agorot / 100:.2f}"
        )

        self.refresh()
