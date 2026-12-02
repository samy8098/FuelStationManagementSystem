import sqlite3

from datetime import datetime
from zoneinfo import ZoneInfo

from PySide6.QtCore import Qt, Signal

from PySide6.QtWidgets import (
    QApplication,
    QMainWindow,
    QWidget,
    QHBoxLayout,
    QVBoxLayout,
    QGridLayout,
    QLabel,
    QPushButton,
    QFrame,
    QScrollArea,
    QMessageBox
)

from ui.inventory_page import InventoryPage
from ui.sales_page import SalesPage
from ui.fuel_page import FuelPage
from ui.employees_page import EmployeesPage
from ui.payroll_page import PayrollPage
from ui.purchase_page import PurchasePage
from ui.expiration_page import ExpirationPage
from ui.performance_page import PerformancePage
from ui.reports_page import ReportsPage
from ui.users_page import UsersPage


class MainWindow(QMainWindow):

    logout_requested = Signal()

    def __init__(self, session):
        super().__init__()

        self.session = session
        self.user = session.current_user()

        self.setWindowTitle(
            "Fuel Station Management System"
        )

        self.resize(1200, 750)
        self.setMinimumSize(850, 600)

        central = QWidget()
        self.setCentralWidget(central)

        layout = QHBoxLayout(central)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        sidebar = self.create_sidebar()

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setWidget(sidebar)
        scroll.setFixedWidth(240)
        scroll.setFrameShape(QFrame.Shape.NoFrame)

        scroll.setHorizontalScrollBarPolicy(
            Qt.ScrollBarPolicy.ScrollBarAlwaysOff
        )

        layout.addWidget(scroll)

        content = QWidget()

        self.content_layout = QVBoxLayout(content)

        self.content_layout.setContentsMargins(
            30, 30, 30, 30
        )

        self.content_layout.setSpacing(20)

        layout.addWidget(content, 1)

        self.show_dashboard()

    def create_sidebar(self):
        sidebar = QFrame()
        sidebar.setObjectName("sidebar")

        layout = QVBoxLayout(sidebar)

        layout.setContentsMargins(
            15, 25, 15, 25
        )

        layout.setSpacing(10)

        logo = QLabel("FUEL STATION")
        logo.setObjectName("logo")
        layout.addWidget(logo)

        user_label = QLabel(
            f"{self.user.username}\n"
            f"{self.user.role}"
        )

        user_label.setTextFormat(
            Qt.TextFormat.PlainText
        )

        layout.addWidget(user_label)

        pages = [
            (
                "Dashboard",
                "inventory.read",
                self.show_dashboard
            ),
            (
                "Inventory",
                "inventory.read",
                self.show_inventory
            ),
            (
                "Store Sales",
                "sales.write",
                self.show_sales
            ),
            (
                "Fuel Management",
                "fuel.sell",
                self.show_fuel
            ),
            (
                "Employees & Shifts",
                "employees.manage",
                self.show_employees
            ),
            (
                "Payroll",
                "payroll.read",
                self.show_payroll
            ),
            (
                "Suppliers & Orders",
                "purchases.manage",
                self.show_purchases
            ),
            (
                "Expiration Alerts",
                "expiration.manage",
                self.show_expiration
            ),
            (
                "Sales Targets",
                "performance.manage",
                self.show_performance
            ),
            (
                "Reports",
                "reports.read",
                self.show_reports
            ),
            (
                "User Management",
                "users.manage",
                self.show_users
            )
        ]

        for name, permission, action in pages:

            if self.session.can(permission):

                button = QPushButton(name)

                button.clicked.connect(
                    lambda checked=False, handler=action:
                    handler()
                )

                layout.addWidget(button)

        layout.addStretch()

        logout = QPushButton("Sign Out")

        logout.clicked.connect(
            self.logout_requested.emit
        )

        layout.addWidget(logout)

        return sidebar

    def clear_content(self):
        while self.content_layout.count():

            item = self.content_layout.takeAt(0)

            if item.widget():
                item.widget().deleteLater()

    def create_card(self, title, value):
        card = QFrame()
        card.setObjectName("statCard")

        layout = QVBoxLayout(card)

        layout.setContentsMargins(
            20, 20, 20, 20
        )

        caption = QLabel(title)
        caption.setObjectName("statCaption")

        number = QLabel(str(value))
        number.setObjectName("statValue")

        layout.addWidget(caption)
        layout.addWidget(number)

        return card

    def show_dashboard(self):
        try:
            products = self.session.list_products()

            low_stock = sum(
                1 for product in products
                if product.is_low_stock()
            )

            metrics = [
                ("Total Products", len(products)),
                ("Low Stock Products", low_stock)
            ]

            if self.session.can("reports.read"):

                now = datetime.now(
                    ZoneInfo("Asia/Jerusalem")
                )

                report = self.session.monthly_report(
                    now.year, now.month
                )

                metrics.extend([
                    (
                        "Monthly Store Revenue",
                        f"₪{report.store_revenue_agorot / 100:,.2f}"
                    ),
                    (
                        "Monthly Fuel Revenue",
                        f"₪{report.fuel_revenue_agorot / 100:,.2f}"
                    ),
                    (
                        "Total Monthly Revenue",
                        f"₪{report.total_revenue_agorot / 100:,.2f}"
                    ),
                    (
                        "Monthly Fuel Sold",
                        f"{report.fuel_liters:,.2f} L"
                    )
                ])

        except (
            ValueError,
            PermissionError,
            sqlite3.Error
        ) as error:

            QMessageBox.warning(
                self,
                "Dashboard Error",
                str(error)
            )

            return

        self.clear_content()

        title = QLabel("Dashboard")
        title.setObjectName("pageTitle")

        self.content_layout.addWidget(title)

        self.content_layout.addWidget(
            QLabel("Station overview")
        )

        refresh = QPushButton("Refresh Data")

        refresh.clicked.connect(
            self.show_dashboard
        )

        self.content_layout.addWidget(refresh)

        container = QWidget()
        grid = QGridLayout(container)

        grid.setSpacing(16)

        for index, (name, value) in enumerate(metrics):

            card = self.create_card(name, value)

            grid.addWidget(
                card,
                index // 2,
                index % 2
            )

        self.content_layout.addWidget(container)
        self.content_layout.addStretch()

    def show_page(self, page_class, permission):
        try:
            if not self.session.can(permission):
                raise PermissionError("Access denied")

            page = page_class(self.session)

        except (
            ValueError,
            LookupError,
            PermissionError,
            sqlite3.Error
        ) as error:

            QMessageBox.warning(
                self,
                "Operation Failed",
                str(error)
            )

            return

        self.clear_content()
        self.content_layout.addWidget(page, 1)

    def show_inventory(self):
        self.show_page(
            InventoryPage,
            "inventory.read"
        )

    def show_sales(self):
        self.show_page(
            SalesPage,
            "sales.write"
        )

    def show_fuel(self):
        self.show_page(
            FuelPage,
            "fuel.sell"
        )

    def show_employees(self):
        self.show_page(
            EmployeesPage,
            "employees.manage"
        )

    def show_payroll(self):
        self.show_page(
            PayrollPage,
            "payroll.read"
        )

    def show_purchases(self):
        self.show_page(
            PurchasePage,
            "purchases.manage"
        )

    def show_expiration(self):
        self.show_page(
            ExpirationPage,
            "expiration.manage"
        )

    def show_performance(self):
        self.show_page(
            PerformancePage,
            "performance.manage"
        )

    def show_reports(self):
        self.show_page(
            ReportsPage,
            "reports.read"
        )

    def show_users(self):
        self.show_page(
            UsersPage,
            "users.manage"
        )

    def closeEvent(self, event):
        self.session.logout()
        super().closeEvent(event)

        QApplication.instance().quit()
