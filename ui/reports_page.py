import sqlite3

from ui.report_chart import ProductSalesChart
from calendar import monthrange
from datetime import datetime
from zoneinfo import ZoneInfo
from PySide6.QtCore import QDate
from PySide6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QGridLayout,
    QLabel,
    QPushButton,
    QDateEdit,
    QFrame,
    QTabWidget,
    QTableWidget,
    QTableWidgetItem,
    QHeaderView,
    QAbstractItemView,
    QMessageBox
)


class ReportsPage(QWidget):

    def __init__(self, session):
        super().__init__()

        self.session = session

        layout = QVBoxLayout(self)
        layout.setSpacing(15)

        title = QLabel("Reports & Analytics")
        title.setObjectName("pageTitle")

        layout.addWidget(title)

        layout.addWidget(
            QLabel("Monitor station sales and performance")
        )

        now = datetime.now(
            ZoneInfo("Asia/Jerusalem")
        )

        filters = QHBoxLayout()

        self.start_date = QDateEdit()
        self.start_date.setCalendarPopup(True)
        self.start_date.setDisplayFormat("yyyy-MM-dd")

        self.start_date.setDate(
            QDate(now.year, now.month, 1)
        )

        self.end_date = QDateEdit()
        self.end_date.setCalendarPopup(True)
        self.end_date.setDisplayFormat("yyyy-MM-dd")

        self.end_date.setDate(
            QDate(
                now.year,
                now.month,
                monthrange(now.year, now.month)[1]
            )
        )

        generate = QPushButton("Generate Report")
        generate.clicked.connect(self.refresh)

        filters.addWidget(QLabel("From"))
        filters.addWidget(self.start_date)
        filters.addWidget(QLabel("To"))
        filters.addWidget(self.end_date)
        filters.addWidget(generate)

        layout.addLayout(filters)

        cards = QGridLayout()
        self.values = {}

        metrics = [
            ("store", "Store Revenue"),
            ("fuel", "Fuel Revenue"),
            ("total", "Total Revenue"),
            ("liters", "Fuel Sold"),
            ("transactions", "Total Transactions"),
            ("purchases", "Received Orders Cost")
        ]

        for index, (key, name) in enumerate(metrics):

            card, value = self.create_card(name)

            self.values[key] = value

            cards.addWidget(
                card,
                index // 3,
                index % 3
            )

        layout.addLayout(cards)

        tabs = QTabWidget()

        self.daily_table = self.create_table([
            "Date",
            "Store Revenue",
            "Fuel Revenue",
            "Total Revenue",
            "Fuel (L)",
            "Store Sales",
            "Fuel Sales",
            "Purchase Cost"
        ])

        self.products_table = self.create_table([
            "Rank",
            "SKU",
            "Product",
            "Units Sold",
            "Revenue"
        ])

        tabs.addTab(
            self.daily_table,
            "Daily Reports"
        )

        tabs.addTab(
            self.products_table,
            "Top Products"
        )

        self.top_chart = ProductSalesChart()

        tabs.addTab(
            self.top_chart,
            "Sales Chart"
        )

        layout.addWidget(tabs, 1)

        self.summary = QLabel()
        layout.addWidget(self.summary)

        notice = QLabel(
            "Revenue does not represent net profit. "
            "Purchase cost includes received orders only."
        )

        notice.setWordWrap(True)
        notice.setStyleSheet("color: #94a3b8;")

        layout.addWidget(notice)

        self.refresh()

    @staticmethod
    def money(value):
        return f"₪{value / 100:,.2f}"

    @staticmethod
    def create_card(title):
        card = QFrame()
        card.setObjectName("statCard")

        layout = QVBoxLayout(card)
        layout.setContentsMargins(15, 15, 15, 15)

        caption = QLabel(title)
        caption.setObjectName("statCaption")

        value = QLabel("0")
        value.setObjectName("statValue")

        layout.addWidget(caption)
        layout.addWidget(value)

        return card, value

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

        table.horizontalHeader().setSectionResizeMode(
            QHeaderView.ResizeMode.ResizeToContents
        )

        table.horizontalHeader().setStretchLastSection(True)

        table.verticalHeader().setVisible(False)

        return table

    @staticmethod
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

    def refresh(self):
        start = self.start_date.date().toString(
            "yyyy-MM-dd"
        )

        end = self.end_date.date().toString(
            "yyyy-MM-dd"
        )

        try:
            report = self.session.generate_report(
                start, end
            )

        except (
            ValueError,
            PermissionError,
            sqlite3.Error
        ) as error:

            QMessageBox.warning(
                self,
                "Report Error",
                str(error)
            )

            return

        self.values["store"].setText(
            self.money(report.store_revenue_agorot)
        )

        self.values["fuel"].setText(
            self.money(report.fuel_revenue_agorot)
        )

        self.values["total"].setText(
            self.money(report.total_revenue_agorot)
        )

        self.values["liters"].setText(
            f"{report.fuel_liters:,.3f} L"
        )

        self.values["transactions"].setText(
            f"{report.store_transactions + report.fuel_transactions:,}"
        )

        self.values["purchases"].setText(
            self.money(report.purchase_cost_agorot)
        )

        daily_rows = []

        for day in report.daily_reports:

            daily_rows.append((
                day.date,
                self.money(day.store_revenue_agorot),
                self.money(day.fuel_revenue_agorot),
                self.money(day.total_revenue_agorot),
                f"{day.fuel_volume_ml / 1000:,.3f}",
                day.store_transactions,
                day.fuel_transactions,
                self.money(day.purchase_cost_agorot)
            ))

        self.fill_table(
            self.daily_table,
            daily_rows
        )

        product_rows = []

        for rank, product in enumerate(
            report.top_products, start=1
        ):

            product_rows.append((
                rank,
                product.sku,
                product.name,
                product.units_sold,
                self.money(product.revenue_agorot)
            ))

        self.fill_table(
            self.products_table,
            product_rows
        )

        self.top_chart.set_products(
            report.top_products
        )

        self.summary.setText(
            f"Report period: {start} to {end}"
            f"  |  Days: {len(report.daily_reports)}"
        )
