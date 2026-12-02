import sqlite3

from calendar import month_name
from datetime import datetime
from decimal import Decimal, InvalidOperation
from zoneinfo import ZoneInfo

from PySide6.QtGui import QColor

from PySide6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QSpinBox,
    QComboBox,
    QTableWidget,
    QTableWidgetItem,
    QHeaderView,
    QAbstractItemView,
    QProgressBar,
    QInputDialog,
    QMessageBox
)


class PerformancePage(QWidget):

    METRICS = {
        "STORE_REVENUE": "Store Revenue",
        "FUEL_VOLUME": "Fuel Volume",
        "COFFEE_UNITS": "Coffee Units",
        "PASTRY_UNITS": "Pastry Units",
        "COFFEE_PASTRY_RATE": "Coffee & Pastry Rate"
    }

    SCALES = {
        "STORE_REVENUE": 100,
        "FUEL_VOLUME": 1000,
        "COFFEE_UNITS": 1,
        "PASTRY_UNITS": 1,
        "COFFEE_PASTRY_RATE": 100
    }

    UNITS = {
        "STORE_REVENUE": "NIS",
        "FUEL_VOLUME": "Liters",
        "COFFEE_UNITS": "Units",
        "PASTRY_UNITS": "Units",
        "COFFEE_PASTRY_RATE": "Percent"
    }

    def __init__(self, session):
        super().__init__()

        self.session = session
        self.metrics = []

        layout = QVBoxLayout(self)
        layout.setSpacing(15)

        title = QLabel("Sales Targets & Performance")
        title.setObjectName("pageTitle")

        layout.addWidget(title)

        layout.addWidget(
            QLabel("Monitor monthly station performance")
        )

        now = datetime.now(
            ZoneInfo("Asia/Jerusalem")
        )

        filters = QHBoxLayout()

        self.year = QSpinBox()
        self.year.setRange(1900, 9998)
        self.year.setValue(now.year)

        self.month = QComboBox()

        for number in range(1, 13):
            self.month.addItem(
                month_name[number],
                number
            )

        self.month.setCurrentIndex(now.month - 1)

        refresh_button = QPushButton("Refresh")

        refresh_button.clicked.connect(
            lambda: self.execute(self.refresh)
        )

        filters.addWidget(QLabel("Year"))
        filters.addWidget(self.year)
        filters.addWidget(QLabel("Month"))
        filters.addWidget(self.month)
        filters.addWidget(refresh_button)

        layout.addLayout(filters)

        self.summary = QLabel()
        layout.addWidget(self.summary)

        self.table = QTableWidget()

        self.table.setColumnCount(5)

        self.table.setHorizontalHeaderLabels([
            "Metric",
            "Actual",
            "Target",
            "Achievement",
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

        actions = QHBoxLayout()

        target_button = QPushButton("Set Target")

        target_button.clicked.connect(
            lambda: self.execute(self.set_target)
        )

        category_button = QPushButton("Product Categories")

        category_button.clicked.connect(
            lambda: self.execute(self.set_category)
        )

        actions.addWidget(target_button)
        actions.addWidget(category_button)

        layout.addLayout(actions)

        notice = QLabel(
            "Coffee & Pastry Rate measures the percentage "
            "of coffee receipts that also contain pastry. "
            "Product category changes affect future sales only."
        )

        notice.setWordWrap(True)
        notice.setStyleSheet("color: #94a3b8;")

        layout.addWidget(notice)

        self.year.valueChanged.connect(
            lambda value: self.execute(self.refresh)
        )

        self.month.currentIndexChanged.connect(
            lambda index: self.execute(self.refresh)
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
                self,
                "Operation Failed",
                message
            )

    def format_value(self, metric, value):
        if value is None:
            return "N/A"

        number = (
            Decimal(value) / self.SCALES[metric]
        )

        if metric == "STORE_REVENUE":
            return f"₪{number:,.2f}"

        if metric == "FUEL_VOLUME":
            return f"{number:,.3f} L"

        if metric == "COFFEE_PASTRY_RATE":
            return f"{number:.2f}%"

        return f"{value:,}"

    def refresh(self):
        year = self.year.value()
        month = self.month.currentData()

        self.metrics = self.session.monthly_performance(
            year, month
        )

        self.table.clearSelection()
        self.table.setRowCount(len(self.metrics))

        configured = 0
        achieved = 0

        for row, record in enumerate(self.metrics):

            metric = record.metric

            percentage = record.achievement_percentage

            if record.target_value is not None:
                configured += 1

            if record.achieved:
                achieved += 1

            if record.target_value is None:
                status = "No Target"
                color = "#94a3b8"

            elif percentage is None:
                status = "No Data"
                color = "#94a3b8"

            elif record.achieved:
                status = "Achieved"
                color = "#86efac"

            else:
                status = "In Progress"
                color = "#fbbf24"

            values = [
                self.METRICS[metric],

                self.format_value(
                    metric, record.actual_value
                ),

                self.format_value(
                    metric, record.target_value
                ),

                "",

                status
            ]

            for column, value in enumerate(values):
                item = QTableWidgetItem(value)

                if column == 4:
                    item.setForeground(QColor(color))

                self.table.setItem(
                    row, column, item
                )

            progress = QProgressBar()

            progress.setRange(0, 100)

            if percentage is None:
                progress.setValue(0)
                progress.setFormat("N/A")

            else:
                progress.setValue(
                    int(min(100, max(0, percentage)))
                )

                progress.setFormat(
                    f"{percentage:.1f}%"
                )

            progress.setStyleSheet("""
                QProgressBar {
                    background: #334155;
                    border: none;
                    border-radius: 5px;
                    text-align: center;
                }

                QProgressBar::chunk {
                    background: #2563eb;
                    border-radius: 5px;
                }
            """)

            self.table.setCellWidget(
                row, 3, progress
            )

            self.table.setRowHeight(row, 45)

        self.summary.setText(
            f"{month_name[month]} {year}  |  "
            f"Configured targets: {configured}/5  |  "
            f"Achieved: {achieved}/{configured}"
        )

    def set_target(self):
        rows = self.table.selectionModel().selectedRows()

        if not rows:
            QMessageBox.warning(
                self,
                "Selection Required",
                "Please select a metric first."
            )
            return

        record = self.metrics[rows[0].row()]
        metric = record.metric
        scale = self.SCALES[metric]

        default_value = ""

        if record.target_value is not None:
            default_value = format(
                Decimal(record.target_value) / scale,
                "f"
            )

        year = self.year.value()
        month = self.month.currentData()

        value, accepted = QInputDialog.getText(
            self,
            "Set Monthly Target",
            f"{self.METRICS[metric]}\n"
            f"Enter target ({self.UNITS[metric]}):",
            text=default_value
        )

        if not accepted:
            return

        value = value.strip()

        if not value or len(value) > 25:
            raise ValueError("Invalid target value")

        try:
            number = Decimal(value)

        except InvalidOperation as error:
            raise ValueError("Invalid target value") from error

        if not number.is_finite() or number <= 0:
            raise ValueError("Target must be positive")

        if number > 2**63 - 1:
            raise ValueError("Target is too large")

        scaled = number * scale

        if scaled != scaled.to_integral_value():
            raise ValueError(
                "Too many decimal places"
            )

        if scaled > 2**63 - 1:
            raise ValueError("Target is too large")

        self.session.set_sales_target(
            year, month, metric, int(scaled)
        )

        self.refresh()

    def set_category(self):
        products = self.session.list_products()

        if not products:
            raise ValueError("Add products first")

        options = {
            f"{product.sku} - {product.name}": product.sku
            for product in products
        }

        selected, accepted = QInputDialog.getItem(
            self,
            "Product Categories",
            "Select product:",
            list(options),
            0,
            False
        )

        if not accepted:
            return

        sku = options[selected]

        categories = [
            "Coffee",
            "Pastry",
            "Other"
        ]

        current = self.session.get_product_category(
            sku
        )

        category, accepted = QInputDialog.getItem(
            self,
            "Product Category",
            f"Select category for {sku}:",
            categories,
            categories.index(current),
            False
        )

        if not accepted:
            return

        self.session.set_product_category(
            sku, category
        )

        QMessageBox.information(
            self,
            "Category Updated",
            f"{sku} category: {category}\n\n"
            "This change affects future sales."
        )

        self.refresh()
