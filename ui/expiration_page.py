import sqlite3

from datetime import datetime
from zoneinfo import ZoneInfo

from PySide6.QtCore import QDate
from PySide6.QtGui import QColor

from PySide6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QFormLayout,
    QLabel,
    QPushButton,
    QComboBox,
    QLineEdit,
    QDateEdit,
    QSpinBox,
    QCheckBox,
    QTableWidget,
    QTableWidgetItem,
    QHeaderView,
    QAbstractItemView,
    QDialog,
    QDialogButtonBox,
    QMessageBox
)


class BatchDialog(QDialog):

    def __init__(self, products, parent=None):
        super().__init__(parent)

        self.setWindowTitle("Register Product Batch")
        self.setMinimumWidth(420)

        layout = QFormLayout(self)

        self.product = QComboBox()

        for product in products:
            self.product.addItem(
                f"{product.sku} - {product.name}",
                product.sku
            )

        self.batch_code = QLineEdit()

        self.expiry_date = QDateEdit()
        self.expiry_date.setCalendarPopup(True)
        self.expiry_date.setDisplayFormat("yyyy-MM-dd")

        today = datetime.now(
            ZoneInfo("Asia/Jerusalem")
        ).date()

        self.expiry_date.setDate(
            QDate(
                today.year,
                today.month,
                today.day
            ).addDays(7)
        )

        layout.addRow("Product", self.product)
        layout.addRow("Batch Code", self.batch_code)
        layout.addRow("Expiration Date", self.expiry_date)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok
            | QDialogButtonBox.StandardButton.Cancel
        )

        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)

        layout.addRow(buttons)

    def get_data(self):
        return (
            self.product.currentData(),
            self.batch_code.text(),
            self.expiry_date.date().toString(
                "yyyy-MM-dd"
            )
        )


class ExpirationPage(QWidget):

    def __init__(self, session):
        super().__init__()

        self.session = session
        self.batches = {}

        layout = QVBoxLayout(self)
        layout.setSpacing(15)

        title = QLabel("Expiration Alerts")
        title.setObjectName("pageTitle")

        layout.addWidget(title)

        layout.addWidget(
            QLabel("Monitor product expiration dates")
        )

        self.summary = QLabel()
        layout.addWidget(self.summary)

        filters = QHBoxLayout()

        self.warning_days = QSpinBox()
        self.warning_days.setRange(0, 365)
        self.warning_days.setValue(7)
        self.warning_days.setSuffix(" days")

        self.alerts_only = QCheckBox(
            "Show Alerts Only"
        )

        self.show_resolved = QCheckBox(
            "Include Resolved"
        )

        filters.addWidget(QLabel("Warning period"))
        filters.addWidget(self.warning_days)
        filters.addWidget(self.alerts_only)
        filters.addWidget(self.show_resolved)

        layout.addLayout(filters)

        actions = QHBoxLayout()

        add_button = QPushButton("Add Batch")

        add_button.clicked.connect(
            lambda: self.execute(self.add_batch)
        )

        resolve_button = QPushButton("Resolve Batch")

        resolve_button.clicked.connect(
            lambda: self.execute(self.resolve_batch)
        )

        refresh_button = QPushButton("Refresh")

        refresh_button.clicked.connect(
            lambda: self.execute(self.refresh)
        )

        actions.addWidget(add_button)
        actions.addWidget(resolve_button)
        actions.addWidget(refresh_button)

        layout.addLayout(actions)

        self.table = QTableWidget()

        self.table.setColumnCount(7)

        self.table.setHorizontalHeaderLabels([
            "ID",
            "SKU",
            "Product",
            "Batch Code",
            "Expiry Date",
            "Days Left",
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

        notice = QLabel(
            "Resolving a batch closes its alert. "
            "Inventory quantities are not changed."
        )

        notice.setWordWrap(True)
        notice.setStyleSheet("color: #94a3b8;")

        layout.addWidget(notice)

        self.warning_days.valueChanged.connect(
            lambda value: self.execute(self.refresh)
        )

        self.alerts_only.toggled.connect(
            lambda checked: self.execute(self.refresh)
        )

        self.show_resolved.toggled.connect(
            lambda checked: self.execute(self.refresh)
        )

        self.refresh()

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
                self, "Operation Failed", message
            )

    def refresh(self):
        today = datetime.now(
            ZoneInfo("Asia/Jerusalem")
        ).date()

        warning = self.warning_days.value()

        batches = self.session.list_expiration_batches(
            self.show_resolved.isChecked()
        )

        expired = 0
        expiring = 0
        valid = 0

        for batch in batches:
            status = batch.status(today, warning)

            if status == "Expired":
                expired += 1

            elif status in (
                "Expires Today",
                "Expiring Soon"
            ):
                expiring += 1

            elif status == "Valid":
                valid += 1

        self.summary.setText(
            f"Expired: {expired}  |  "
            f"Expiring Soon: {expiring}  |  "
            f"Valid: {valid}"
        )

        if self.alerts_only.isChecked():
            batches = [
                batch for batch in batches
                if not batch.resolved
                and batch.days_remaining(today) <= warning
            ]

        self.batches = {
            batch.batch_id: batch
            for batch in batches
        }

        self.table.clearSelection()
        self.table.setRowCount(len(batches))

        colors = {
            "Expired": "#f87171",
            "Expires Today": "#fbbf24",
            "Expiring Soon": "#fbbf24",
            "Valid": "#86efac",
            "Resolved": "#94a3b8"
        }

        for row, batch in enumerate(batches):

            status = batch.status(
                today, warning
            )

            values = [
                batch.batch_id,
                batch.sku,
                batch.product_name,
                batch.batch_code,
                batch.expiry_date,
                batch.days_remaining(today),
                status
            ]

            for column, value in enumerate(values):

                item = QTableWidgetItem(str(value))

                if column == 6:
                    item.setForeground(
                        QColor(colors[status])
                    )

                self.table.setItem(
                    row, column, item
                )

    def add_batch(self):
        products = self.session.list_products()

        if not products:
            raise ValueError("Add products first")

        dialog = BatchDialog(
            products, self
        )

        if dialog.exec() == QDialog.DialogCode.Accepted:
            self.session.add_expiration_batch(
                *dialog.get_data()
            )

            self.refresh()

    def resolve_batch(self):
        rows = self.table.selectionModel().selectedRows()

        if not rows:
            QMessageBox.warning(
                self,
                "Selection Required",
                "Please select a batch first."
            )
            return

        batch_id = int(
            self.table.item(
                rows[0].row(), 0
            ).text()
        )

        batch = self.batches[batch_id]

        if batch.resolved:
            raise ValueError("Batch already resolved")

        answer = QMessageBox.question(
            self,
            "Resolve Batch",
            f"Resolve batch {batch.batch_code}?\n\n"
            "This closes the expiration alert only. "
            "Inventory will not be changed."
        )

        if answer != QMessageBox.StandardButton.Yes:
            return

        self.session.resolve_expiration_batch(
            batch_id
        )

        self.refresh()
