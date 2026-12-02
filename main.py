import sys

from pathlib import Path
from repositories.performance_repository import PerformanceRepository
from services.performance_service import PerformanceService
from repositories.expiration_repository import ExpirationRepository
from services.expiration_service import ExpirationService
from repositories.purchase_repository import PurchaseRepository
from services.purchase_service import PurchaseService
from services.payroll_service import PayrollService
from repositories.employee_repository import EmployeeRepository
from repositories.shift_repository import ShiftRepository
from services.employee_service import EmployeeService
from services.shift_service import ShiftService
from repositories.fuel_repository import FuelRepository
from services.fuel_service import FuelService
from repositories.sale_repository import SaleRepository
from services.sales_service import SalesService
from PySide6.QtWidgets import QApplication, QDialog
from database.db import initialize_database
from repositories.user_repository import UserRepository
from repositories.product_repository import ProductRepository
from repositories.report_repository import ReportRepository
from services.auth_service import AuthService
from services.inventory_service import InventoryService
from services.report_service import ReportService
from services.application_session import ApplicationSession
from ui.login_dialog import LoginDialog
from ui.main_window import MainWindow


STYLE = """
QWidget {
    background-color: #0f172a;
    color: #e2e8f0;
    font-family: "Segoe UI";
    font-size: 13px;
}

QFrame#sidebar {
    background-color: #111c30;
    border-right: 1px solid #334155;
}

QLabel {
    background-color: transparent;
}

QLabel#logo {
    color: #60a5fa;
    font-size: 21px;
    font-weight: bold;
    padding-bottom: 15px;
}

QLabel#pageTitle {
    font-size: 28px;
    font-weight: bold;
    color: #f8fafc;
    padding-bottom: 5px;
}

QFrame#statCard {
    background-color: #1e293b;
    border: 1px solid #334155;
    border-radius: 12px;
}

QLabel#statCaption {
    color: #94a3b8;
    font-size: 13px;
}

QLabel#statValue {
    color: #f8fafc;
    font-size: 24px;
    font-weight: bold;
}

QPushButton {
    background-color: #2563eb;
    color: white;
    border: none;
    border-radius: 7px;
    padding: 10px 15px;
    font-weight: 600;
    min-height: 18px;
}

QPushButton:hover {
    background-color: #3b82f6;
}

QPushButton:pressed {
    background-color: #1d4ed8;
}

QPushButton:disabled {
    background-color: #334155;
    color: #64748b;
}

QFrame#sidebar QPushButton {
    background-color: transparent;
    color: #cbd5e1;
    text-align: left;
    padding: 11px 12px;
}

QFrame#sidebar QPushButton:hover {
    background-color: #26364f;
    color: white;
}

QFrame#sidebar QPushButton:pressed {
    background-color: #2563eb;
}

QLineEdit,
QComboBox,
QSpinBox,
QDoubleSpinBox,
QDateEdit,
QDateTimeEdit {
    background-color: #1e293b;
    color: #f8fafc;
    border: 1px solid #475569;
    border-radius: 6px;
    padding: 8px;
    min-height: 18px;
    selection-background-color: #2563eb;
}

QLineEdit:focus,
QComboBox:focus,
QSpinBox:focus,
QDoubleSpinBox:focus,
QDateEdit:focus {
    border: 1px solid #60a5fa;
}

QComboBox QAbstractItemView {
    background-color: #1e293b;
    color: #e2e8f0;
    selection-background-color: #2563eb;
}

QTableWidget {
    background-color: #1e293b;
    alternate-background-color: #172033;
    border: 1px solid #334155;
    border-radius: 8px;
    gridline-color: #334155;
    selection-background-color: #1d4ed8;
    selection-color: white;
}

QTableWidget::item {
    padding: 6px;
}

QHeaderView::section {
    background-color: #26364f;
    color: #cbd5e1;
    border: none;
    border-bottom: 1px solid #475569;
    padding: 10px;
    font-weight: bold;
}

QTabWidget::pane {
    border: 1px solid #334155;
    border-radius: 7px;
}

QTabBar::tab {
    background-color: #1e293b;
    color: #94a3b8;
    padding: 11px 18px;
    margin-right: 3px;
}

QTabBar::tab:selected {
    background-color: #2563eb;
    color: white;
}

QTabBar::tab:hover {
    color: white;
}

QGroupBox {
    border: 1px solid #334155;
    border-radius: 8px;
    margin-top: 14px;
    padding-top: 15px;
    font-weight: bold;
}

QGroupBox::title {
    subcontrol-origin: margin;
    left: 12px;
    color: #cbd5e1;
}

QProgressBar {
    background-color: #334155;
    border: none;
    border-radius: 6px;
    text-align: center;
    color: white;
    min-height: 22px;
}

QProgressBar::chunk {
    background-color: #2563eb;
    border-radius: 6px;
}

QScrollBar:vertical {
    background-color: #0f172a;
    width: 10px;
    margin: 0px;
}

QScrollBar::handle:vertical {
    background-color: #475569;
    border-radius: 5px;
    min-height: 25px;
}

QScrollBar:horizontal {
    background-color: #0f172a;
    height: 10px;
    margin: 0px;
}

QScrollBar::handle:horizontal {
    background-color: #475569;
    border-radius: 5px;
    min-width: 25px;
}

QScrollBar::add-line,
QScrollBar::sub-line {
    width: 0px;
    height: 0px;
}

QScrollArea {
    border: none;
}

QToolTip {
    background-color: #1e293b;
    color: #f8fafc;
    border: 1px solid #475569;
    padding: 6px;
}
"""



def main():
    demo_mode = "--demo" in sys.argv[1:]

    app = QApplication([
        arg for arg in sys.argv
        if arg != "--demo"
    ])

    app.setApplicationName(
        "Fuel Station Management System"
    )

    app.setStyleSheet(STYLE)
    app.setQuitOnLastWindowClosed(False)

    db_path = Path(__file__).resolve().parent / (
        "demo.db" if demo_mode else "station.db"
    )

    if demo_mode and not db_path.is_file():
        print("Run python seed_demo.py first.")
        return 1

    initialize_database(db_path)

    auth = AuthService(
        UserRepository(db_path)
    )

    inventory = InventoryService(
        ProductRepository(db_path)
    )

    reports = ReportService(
        ReportRepository(db_path)
    )

    sales = SalesService(
        SaleRepository(db_path)
    )

    fuel = FuelService(
        FuelRepository(db_path)
    )

    employees = EmployeeService(
        EmployeeRepository(db_path)
    )

    shifts = ShiftService(
        ShiftRepository(db_path)
    )

    payroll = PayrollService(
        ShiftRepository(db_path)
    )

    purchases = PurchaseService(
        PurchaseRepository(db_path)
    )

    expiration = ExpirationService(
        ExpirationRepository(db_path)
    )

    performance = PerformanceService(
        PerformanceRepository(db_path)
    )

    window = None

    def open_window():
        nonlocal window

        dialog = LoginDialog(auth)

        if dialog.exec() != QDialog.DialogCode.Accepted:
            return False

        session = ApplicationSession(
            auth,
            dialog.token,
            inventory,
            reports,
            sales,
            fuel,
            employees,
            shifts,
            payroll,
            purchases,
            expiration,
            performance
        )

        window = MainWindow(session)

        window.logout_requested.connect(
            switch_user
        )

        window.show()

        return True

    def switch_user():
        old_window = window

        old_window.hide()
        old_window.session.logout()
        old_window.deleteLater()

        if not open_window():
            app.quit()

    if not open_window():
        return 0

    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
