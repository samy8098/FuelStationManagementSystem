import pytest

from repositories.performance_repository import PerformanceRepository
from services.performance_service import PerformanceService
from datetime import date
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
from database.db import initialize_database
from repositories.user_repository import UserRepository
from repositories.product_repository import ProductRepository
from repositories.report_repository import ReportRepository
from services.auth_service import AuthService
from services.inventory_service import InventoryService
from services.report_service import ReportService
from services.application_session import ApplicationSession


PASSWORD = "Test-Only-Password-2026"


@pytest.fixture
def setup(tmp_path):
    db_path = tmp_path / "test.db"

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

    auth.bootstrap_admin("admin", PASSWORD)

    admin_token = auth.login("admin", PASSWORD)

    auth.create_user(
        admin_token,
        "cashier",
        PASSWORD,
        "Cashier"
    )

    cashier_token = auth.login(
        "cashier", PASSWORD
    )

    sales = SalesService(SaleRepository(db_path))
    fuel = FuelService(FuelRepository(db_path))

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

    admin = ApplicationSession(
        auth, admin_token, inventory, reports,
        sales, fuel, employees, shifts, payroll,
        purchases, expiration, performance
    )

    cashier = ApplicationSession(
        auth, cashier_token, inventory, reports,
        sales, fuel, employees, shifts, payroll,
        purchases, expiration, performance
    )

    return admin, cashier


def test_admin_report_access(setup):
    admin, _ = setup

    report = admin.monthly_report(2026, 12)

    assert report.total_revenue_agorot == 0


def test_cashier_inventory_access(setup):
    _, cashier = setup

    assert cashier.list_products() == []


def test_cashier_report_denied(setup):
    _, cashier = setup

    with pytest.raises(PermissionError):
        cashier.monthly_report(2026, 12)


def test_logged_out_session(setup):
    admin, _ = setup

    admin.logout()

    with pytest.raises(PermissionError):
        admin.list_products()
def test_admin_inventory_management(setup):
    admin, _ = setup

    admin.add_product(
        "P001", "Coffee", 1000, 20, 5
    )

    admin.update_product(
        "P001", "Large Coffee", 1200, 10
    )

    admin.adjust_stock("P001", 5)

    product = admin.list_products()[0]

    assert product.name == "Large Coffee"
    assert product.price_agorot == 1200
    assert product.quantity == 25
    assert product.min_stock == 10


def test_cashier_search_products(setup):
    admin, cashier = setup

    admin.add_product(
        "P001", "Coffee", 1000, 20, 5
    )

    results = cashier.search_products("Coffee")

    assert len(results) == 1
    assert results[0].sku == "P001"


@pytest.mark.parametrize("method,args", [
    (
        "add_product",
        ("P002", "Water", 600, 50, 10)
    ),
    (
        "update_product",
        ("P001", "Large Coffee", 1200, 10)
    ),
    (
        "adjust_stock",
        ("P001", 10)
    )
])
def test_cashier_inventory_write_denied(
    setup, method, args
):
    admin, cashier = setup

    admin.add_product(
        "P001", "Coffee", 1000, 20, 5
    )

    with pytest.raises(PermissionError):
        getattr(cashier, method)(*args)

    products = admin.list_products()

    assert len(products) == 1
    assert products[0].name == "Coffee"
    assert products[0].price_agorot == 1000
    assert products[0].quantity == 20


def test_logged_out_search_denied(setup):
    admin, _ = setup

    admin.logout()

    with pytest.raises(PermissionError):
        admin.search_products("Coffee")
def test_cashier_complete_sale(setup):
    admin, cashier = setup

    admin.add_product(
        "P001", "Coffee", 1000, 20, 5
    )

    sale = cashier.complete_sale({
        "P001": 3
    })

    assert sale.total_agorot == 3000

    product = admin.list_products()[0]

    assert product.quantity == 17


def test_retrieve_receipt(setup):
    admin, cashier = setup

    admin.add_product(
        "P001", "Coffee", 1000, 20, 5
    )

    sale = cashier.complete_sale({
        "P001": 2
    })

    receipt = admin.get_sale(sale.sale_id)

    assert receipt.sale_id == sale.sale_id
    assert receipt.total_agorot == 2000


def test_insufficient_stock_at_checkout(setup):
    admin, cashier = setup

    admin.add_product(
        "P001", "Coffee", 1000, 5, 2
    )

    with pytest.raises(ValueError):
        cashier.complete_sale({
            "P001": 10
        })

    assert admin.list_products()[0].quantity == 5


def test_logged_out_sale_denied(setup):
    admin, cashier = setup

    admin.add_product(
        "P001", "Coffee", 1000, 20, 5
    )

    cashier.logout()

    with pytest.raises(PermissionError):
        cashier.complete_sale({
            "P001": 2
        })

    assert admin.list_products()[0].quantity == 20


def test_logged_out_receipt_denied(setup):
    _, cashier = setup

    cashier.logout()

    with pytest.raises(PermissionError):
        cashier.get_sale(1)

def test_admin_fuel_management(setup):
    admin, _ = setup

    admin.add_fuel_type(
        "95", "Gasoline 95", 720
    )

    admin.add_fuel_tank(
        "T001", "95", 30000000, 15000000
    )

    admin.refill_fuel_tank(
        "T001", 5000000
    )

    admin.update_fuel_price("95", 750)

    tank = admin.list_fuel_tanks()[0]
    fuel = admin.list_fuel_types()[0]

    assert tank.stock_liters == 20000
    assert tank.capacity_liters == 30000
    assert fuel.price_agorot_per_liter == 750


def test_cashier_fuel_sale(setup):
    admin, cashier = setup

    admin.add_fuel_type(
        "95", "Gasoline 95", 720
    )

    admin.add_fuel_tank(
        "T001", "95", 30000000, 15000000
    )

    sale = cashier.sell_fuel(
        "T001", 40000
    )

    assert sale.liters == 40
    assert sale.total_agorot == 28800

    tank = cashier.list_fuel_tanks()[0]

    assert tank.stock_liters == 14960
    assert len(admin.list_fuel_sales()) == 1


@pytest.mark.parametrize("method,args", [
    (
        "add_fuel_type",
        ("98", "Gasoline 98", 850)
    ),
    (
        "update_fuel_price",
        ("95", 800)
    ),
    (
        "add_fuel_tank",
        ("T002", "95", 30000000, 0)
    ),
    (
        "refill_fuel_tank",
        ("T001", 1000000)
    ),
    (
        "list_fuel_sales",
        ()
    )
])
def test_cashier_fuel_management_denied(
    setup, method, args
):
    admin, cashier = setup

    admin.add_fuel_type(
        "95", "Gasoline 95", 720
    )

    admin.add_fuel_tank(
        "T001", "95", 30000000, 15000000
    )

    with pytest.raises(PermissionError):
        getattr(cashier, method)(*args)

    assert len(admin.list_fuel_types()) == 1
    assert len(admin.list_fuel_tanks()) == 1

    assert (
        admin.list_fuel_types()[0]
        .price_agorot_per_liter == 720
    )

    assert (
        admin.list_fuel_tanks()[0]
        .stock_liters == 15000
    )


def test_logged_out_fuel_sale_denied(setup):
    admin, cashier = setup

    admin.add_fuel_type(
        "95", "Gasoline 95", 720
    )

    admin.add_fuel_tank(
        "T001", "95", 30000000, 15000000
    )

    cashier.logout()

    with pytest.raises(PermissionError):
        cashier.sell_fuel(
            "T001", 40000
        )

    assert admin.list_fuel_sales() == []
def test_admin_employee_management(setup):
    admin, _ = setup

    admin.add_employee(
        "E001", "Ahmad", "Cashier", 4000
    )

    admin.update_employee(
        "E001", "Ahmad", "Shift Manager", 4500
    )

    employee = admin.list_employees()[0]

    assert employee.role == "Shift Manager"
    assert employee.hourly_rate_agorot == 4500

    admin.set_employee_active("E001", False)

    assert admin.list_employees()[0].active is False
    assert admin.list_employees(False) == []

    admin.set_employee_active("E001", True)

    assert admin.list_employees()[0].active is True


def test_admin_shift_management(setup):
    admin, _ = setup

    admin.add_employee(
        "E001", "Ahmad", "Cashier", 4000
    )

    shift_id = admin.schedule_shift(
        "E001",
        "2026-12-01T22:00+02:00",
        "2026-12-02T06:00+02:00"
    )

    shift = admin.list_shifts()[0]

    assert shift.shift_id == shift_id
    assert shift.duration_hours == 8
    assert shift.estimated_pay_agorot == 32000

    admin.cancel_shift(shift_id)

    assert admin.list_shifts()[0].status == "Cancelled"


@pytest.mark.parametrize("method,args", [
    ("list_employees", ()),
    (
        "add_employee",
        ("E002", "Omar", "Cashier", 3800)
    ),
    (
        "update_employee",
        ("E001", "Ahmad", "Manager", 5000)
    ),
    (
        "set_employee_active",
        ("E001", False)
    ),
    ("list_shifts", ()),
    (
        "schedule_shift",
        (
            "E001",
            "2026-12-01T06:00+02:00",
            "2026-12-01T14:00+02:00"
        )
    ),
    ("cancel_shift", (1,))
])
def test_cashier_employee_access_denied(
    setup, method, args
):
    admin, cashier = setup

    admin.add_employee(
        "E001", "Ahmad", "Cashier", 4000
    )

    with pytest.raises(PermissionError):
        getattr(cashier, method)(*args)

    assert len(admin.list_employees()) == 1

    employee = admin.list_employees()[0]

    assert employee.active is True
    assert employee.hourly_rate_agorot == 4000

    assert admin.list_shifts() == []


def test_logged_out_employee_access_denied(setup):
    admin, _ = setup

    admin.logout()

    with pytest.raises(PermissionError):
        admin.list_employees()


def test_main_window_navigation_methods():
    from ui.main_window import MainWindow

    for method in (
        "show_dashboard",
        "show_inventory",
        "show_sales",
        "show_fuel",
        "show_employees"
    ):
        assert callable(getattr(MainWindow, method, None))
def test_admin_monthly_payroll(setup):
    admin, _ = setup

    admin.add_employee(
        "E001", "Ahmad", "Cashier", 4000
    )

    admin.schedule_shift(
        "E001",
        "2026-12-01T06:00+02:00",
        "2026-12-01T14:00+02:00"
    )

    admin.schedule_shift(
        "E001",
        "2026-12-31T22:00+02:00",
        "2027-01-01T06:00+02:00"
    )

    december = admin.monthly_payroll(2026, 12)
    january = admin.monthly_payroll(2027, 1)

    assert len(december) == 1
    assert december[0].total_hours == 10
    assert december[0].total_pay_agorot == 40000
    assert december[0].shift_count == 2

    assert january[0].total_hours == 6
    assert january[0].total_pay_agorot == 24000


def test_cashier_payroll_denied(setup):
    _, cashier = setup

    with pytest.raises(PermissionError):
        cashier.monthly_payroll(2026, 12)


def test_empty_payroll_report(setup):
    admin, _ = setup

    assert admin.monthly_payroll(2026, 12) == []


def test_logged_out_payroll_denied(setup):
    admin, _ = setup

    admin.logout()

    with pytest.raises(PermissionError):
        admin.monthly_payroll(2026, 12)


def test_payroll_navigation_method():
    from ui.main_window import MainWindow

    assert callable(
        getattr(MainWindow, "show_payroll", None)
    )
def test_admin_receive_purchase_order(setup):
    admin, _ = setup

    admin.add_product(
        "P001", "Coffee", 1000, 20, 5
    )

    admin.add_product(
        "P002", "Water", 600, 50, 10
    )

    admin.add_supplier(
        "S001", "Test Supplier"
    )

    order_id = admin.create_purchase_order(
        "S001",
        {
            "P001": (100, 600),
            "P002": (50, 300)
        }
    )

    order = admin.get_purchase_order(order_id)

    assert order.status == "Pending"
    assert order.total_agorot == 75000

    admin.receive_purchase_order(order_id)

    products = {
        product.sku: product
        for product in admin.list_products()
    }

    assert products["P001"].quantity == 120
    assert products["P002"].quantity == 100

    assert (
        admin.get_purchase_order(order_id).status
        == "Received"
    )

    with pytest.raises(ValueError):
        admin.receive_purchase_order(order_id)

    assert {
        product.sku: product.quantity
        for product in admin.list_products()
    } == {
        "P001": 120,
        "P002": 100
    }


def test_admin_cancel_purchase_order(setup):
    admin, _ = setup

    admin.add_product(
        "P001", "Coffee", 1000, 20, 5
    )

    admin.add_supplier(
        "S001", "Test Supplier"
    )

    order_id = admin.create_purchase_order(
        "S001", {"P001": (100, 600)}
    )

    admin.cancel_purchase_order(order_id)

    assert (
        admin.get_purchase_order(order_id).status
        == "Cancelled"
    )

    assert admin.list_products()[0].quantity == 20


@pytest.mark.parametrize("method,args", [
    ("add_supplier", ("S002", "Other Supplier")),
    ("list_suppliers", ()),
    (
        "create_purchase_order",
        ("S001", {"P001": (10, 600)})
    ),
    ("get_purchase_order", (1,)),
    ("list_purchase_orders", ()),
    ("receive_purchase_order", (1,)),
    ("cancel_purchase_order", (1,))
])
def test_cashier_purchase_access_denied(
    setup, method, args
):
    admin, cashier = setup

    admin.add_product(
        "P001", "Coffee", 1000, 20, 5
    )

    admin.add_supplier(
        "S001", "Test Supplier"
    )

    order_id = admin.create_purchase_order(
        "S001", {"P001": (10, 600)}
    )

    with pytest.raises(PermissionError):
        getattr(cashier, method)(*args)

    assert len(admin.list_suppliers()) == 1
    assert len(admin.list_purchase_orders()) == 1

    assert admin.list_products()[0].quantity == 20

    assert (
        admin.get_purchase_order(order_id).status
        == "Pending"
    )


def test_logged_out_purchase_access_denied(setup):
    admin, _ = setup

    admin.logout()

    with pytest.raises(PermissionError):
        admin.list_purchase_orders()


def test_purchase_navigation_method():
    from ui.main_window import MainWindow

    assert callable(
        getattr(MainWindow, "show_purchases", None)
    )
def test_admin_expiration_management(setup):
    admin, _ = setup

    admin.add_product(
        "P001", "Milk", 700, 20, 5
    )

    admin.add_expiration_batch(
        "P001", "B001", "2026-11-30"
    )

    admin.add_expiration_batch(
        "P001", "B002", "2026-12-05"
    )

    admin.add_expiration_batch(
        "P001", "B003", "2026-12-30"
    )

    batches = admin.list_expiration_batches()

    today = date(2026, 12, 2)

    assert len(batches) == 3

    assert batches[0].status(today) == "Expired"

    assert batches[1].status(today) == "Expiring Soon"

    assert batches[2].status(today) == "Valid"


def test_admin_resolve_expiration_batch(setup):
    admin, _ = setup

    admin.add_product(
        "P001", "Milk", 700, 20, 5
    )

    batch_id = admin.add_expiration_batch(
        "P001", "B001", "2026-11-30"
    )

    admin.resolve_expiration_batch(batch_id)

    assert admin.list_expiration_batches() == []

    batches = admin.list_expiration_batches(True)

    assert len(batches) == 1
    assert batches[0].resolved is True

    assert admin.list_products()[0].quantity == 20

    with pytest.raises(ValueError):
        admin.resolve_expiration_batch(batch_id)


@pytest.mark.parametrize("method,args", [
    (
        "add_expiration_batch",
        ("P001", "B002", "2026-12-05")
    ),
    ("list_expiration_batches", ()),
    ("resolve_expiration_batch", (1,))
])
def test_cashier_expiration_access_denied(
    setup, method, args
):
    admin, cashier = setup

    admin.add_product(
        "P001", "Milk", 700, 20, 5
    )

    admin.add_expiration_batch(
        "P001", "B001", "2026-11-30"
    )

    with pytest.raises(PermissionError):
        getattr(cashier, method)(*args)

    batches = admin.list_expiration_batches()

    assert len(batches) == 1
    assert batches[0].resolved is False

    assert admin.list_products()[0].quantity == 20


def test_logged_out_expiration_denied(setup):
    admin, _ = setup

    admin.logout()

    with pytest.raises(PermissionError):
        admin.list_expiration_batches()


def test_expiration_navigation_method():
    from ui.main_window import MainWindow

    assert callable(
        getattr(MainWindow, "show_expiration", None)
    )
def test_admin_performance_management(setup):
    admin, _ = setup

    admin.add_product(
        "P001", "Coffee", 1000, 20, 5
    )

    admin.set_product_category(
        "P001", "Coffee"
    )

    assert (
        admin.get_product_category("P001")
        == "Coffee"
    )

    admin.set_sales_target(
        2026, 12, "COFFEE_UNITS", 5000
    )

    report = {
        record.metric: record
        for record in admin.monthly_performance(
            2026, 12
        )
    }

    assert report["COFFEE_UNITS"].target_value == 5000
    assert report["COFFEE_UNITS"].actual_value == 0
    assert report["COFFEE_UNITS"].achievement_percentage == 0


def test_performance_actual_sales(setup):
    from contextlib import closing
    from database.db import connect

    admin, cashier = setup

    admin.add_product(
        "P001", "Coffee", 1000, 20, 5
    )

    admin.add_product(
        "P002", "Croissant", 800, 20, 5
    )

    admin.set_product_category(
        "P001", "Coffee"
    )

    admin.set_product_category(
        "P002", "Pastry"
    )

    cashier.complete_sale({
        "P001": 2,
        "P002": 1
    })

    cashier.complete_sale({
        "P001": 1
    })

    db_path = admin.sales.repository.db_path

    with closing(connect(db_path)) as conn:
        with conn:
            conn.execute("""
                UPDATE Sales
                SET sale_date = '2026-12-10 10:00:00'
            """)

    admin.set_sales_target(
        2026, 12, "COFFEE_PASTRY_RATE", 4000
    )

    report = {
        record.metric: record
        for record in admin.monthly_performance(
            2026, 12
        )
    }

    assert report["STORE_REVENUE"].actual_value == 3800
    assert report["COFFEE_UNITS"].actual_value == 3
    assert report["PASTRY_UNITS"].actual_value == 1

    rate = report["COFFEE_PASTRY_RATE"]

    assert rate.actual_value == 5000
    assert rate.achievement_percentage == 125
    assert rate.achieved is True


@pytest.mark.parametrize("method,args", [
    (
        "set_product_category",
        ("P001", "Coffee")
    ),
    (
        "get_product_category",
        ("P001",)
    ),
    (
        "set_sales_target",
        (2026, 12, "COFFEE_UNITS", 5000)
    ),
    (
        "monthly_performance",
        (2026, 12)
    )
])
def test_cashier_performance_access_denied(
    setup, method, args
):
    admin, cashier = setup

    admin.add_product(
        "P001", "Coffee", 1000, 20, 5
    )

    with pytest.raises(PermissionError):
        getattr(cashier, method)(*args)

    assert (
        admin.get_product_category("P001")
        == "Other"
    )

    report = admin.monthly_performance(
        2026, 12
    )

    assert all(
        record.target_value is None
        for record in report
    )


def test_logged_out_performance_denied(setup):
    admin, _ = setup

    admin.logout()

    with pytest.raises(PermissionError):
        admin.monthly_performance(2026, 12)


def test_performance_navigation_method():
    from ui.main_window import MainWindow

    assert callable(
        getattr(MainWindow, "show_performance", None)
    )
def test_admin_generate_report(setup):
    from contextlib import closing
    from database.db import connect

    admin, cashier = setup

    admin.add_product(
        "P001", "Coffee", 1000, 20, 5
    )

    cashier.complete_sale({
        "P001": 3
    })

    db_path = admin.sales.repository.db_path

    with closing(connect(db_path)) as conn:
        with conn:
            conn.execute("""
                UPDATE Sales
                SET sale_date = '2026-12-10 10:00:00'
            """)

    report = admin.generate_report(
        "2026-12-01",
        "2026-12-31"
    )

    assert report.store_revenue_agorot == 3000
    assert report.total_revenue_agorot == 3000
    assert report.store_transactions == 1
    assert len(report.daily_reports) == 31
    assert report.top_products[0].sku == "P001"
    assert report.top_products[0].units_sold == 3


def test_cashier_generate_report_denied(setup):
    _, cashier = setup

    with pytest.raises(PermissionError):
        cashier.generate_report(
            "2026-12-01",
            "2026-12-31"
        )


def test_logged_out_report_denied(setup):
    admin, _ = setup

    admin.logout()

    with pytest.raises(PermissionError):
        admin.generate_report(
            "2026-12-01",
            "2026-12-31"
        )


def test_invalid_report_range(setup):
    admin, _ = setup

    with pytest.raises(ValueError):
        admin.generate_report(
            "2026-12-31",
            "2026-12-01"
        )


def test_reports_navigation_method():
    from ui.main_window import MainWindow

    assert callable(
        getattr(MainWindow, "show_reports", None)
    )
def test_admin_create_and_list_users(setup):
    admin, _ = setup

    user_id = admin.create_user(
        "manager01",
        PASSWORD,
        "Manager"
    )

    users = {
        user.username: user
        for user in admin.list_users()
    }

    assert len(users) == 3

    assert users["manager01"].user_id == user_id
    assert users["manager01"].role == "Manager"
    assert users["manager01"].active is True

    assert not hasattr(
        users["manager01"], "password_hash"
    )


def test_admin_disable_and_activate_user(setup):
    admin, cashier = setup

    user_id = cashier.current_user().user_id

    admin.set_user_active(user_id, False)

    with pytest.raises(PermissionError):
        cashier.current_user()

    with pytest.raises(PermissionError):
        admin.auth.login("cashier", PASSWORD)

    admin.set_user_active(user_id, True)

    token = admin.auth.login(
        "cashier", PASSWORD
    )

    assert admin.auth.current_user(token).active is True


def test_admin_account_protection(setup):
    admin, _ = setup

    user_id = admin.current_user().user_id

    with pytest.raises(ValueError):
        admin.set_user_active(
            user_id, False
        )

    assert admin.current_user().active is True


@pytest.mark.parametrize("method,args", [
    ("list_users", ()),
    (
        "create_user",
        ("otheruser", PASSWORD, "Admin")
    ),
    (
        "set_user_active",
        (1, False)
    )
])
def test_cashier_user_management_denied(
    setup, method, args
):
    admin, cashier = setup

    with pytest.raises(PermissionError):
        getattr(cashier, method)(*args)

    assert len(admin.list_users()) == 2

    assert all(
        user.active
        for user in admin.list_users()
    )


def test_manager_user_management_denied(setup):
    admin, _ = setup

    admin.create_user(
        "manager01",
        PASSWORD,
        "Manager"
    )

    token = admin.auth.login(
        "manager01", PASSWORD
    )

    manager = ApplicationSession(
        admin.auth,
        token,
        admin.inventory,
        admin.reports,
        admin.sales,
        admin.fuel,
        admin.employees,
        admin.shifts,
        admin.payroll,
        admin.purchases,
        admin.expiration,
        admin.performance
    )

    assert manager.can("reports.read")
    assert not manager.can("users.manage")

    with pytest.raises(PermissionError):
        manager.list_users()

    with pytest.raises(PermissionError):
        manager.create_user(
            "anotheruser",
            PASSWORD,
            "Admin"
        )

    with pytest.raises(PermissionError):
        manager.set_user_active(1, False)


def test_logged_out_user_management_denied(setup):
    admin, _ = setup

    admin.logout()

    with pytest.raises(PermissionError):
        admin.list_users()


def test_users_navigation_method():
    from ui.main_window import MainWindow

    assert callable(
        getattr(MainWindow, "show_users", None)
    )
@pytest.fixture(scope="module")
def qt_app():
    import os

    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

    from PySide6.QtWidgets import QApplication

    app = QApplication.instance()

    if app is None:
        app = QApplication([])

    app.setQuitOnLastWindowClosed(False)

    yield app


def get_sidebar_buttons(window):
    from PySide6.QtWidgets import QFrame, QPushButton

    sidebar = window.findChild(QFrame, "sidebar")

    return {
        button.text()
        for button in sidebar.findChildren(QPushButton)
    }


def fail_gui_warning(*args, **kwargs):
    pytest.fail(f"Unexpected GUI warning: {args[1:]}")

def test_gui_admin_all_pages(
        setup, qt_app, monkeypatch
):
    from ui.main_window import MainWindow
    from PySide6.QtWidgets import QMessageBox

    monkeypatch.setattr(
        QMessageBox, "warning", fail_gui_warning
    )

    admin, _ = setup

    window = MainWindow(admin)

    try:
        window.show()
        qt_app.processEvents()

        assert len(get_sidebar_buttons(window)) == 12

        pages = [
            ("show_inventory", "InventoryPage"),
            ("show_sales", "SalesPage"),
            ("show_fuel", "FuelPage"),
            ("show_employees", "EmployeesPage"),
            ("show_payroll", "PayrollPage"),
            ("show_purchases", "PurchasePage"),
            ("show_expiration", "ExpirationPage"),
            ("show_performance", "PerformancePage"),
            ("show_reports", "ReportsPage"),
            ("show_users", "UsersPage")
        ]

        for method, expected_class in pages:
            getattr(window, method)()

            qt_app.processEvents()

            page = window.content_layout.itemAt(0).widget()

            assert type(page).__name__ == expected_class

        window.show_dashboard()

        title = window.content_layout.itemAt(0).widget()

        assert title.text() == "Dashboard"

    finally:
        window.hide()
        window.deleteLater()

def test_gui_cashier_permissions(
        setup, qt_app, monkeypatch
):
    from ui.main_window import MainWindow
    from PySide6.QtWidgets import QMessageBox

    warnings = []

    monkeypatch.setattr(
        QMessageBox,
        "warning",
        lambda *args: warnings.append(args[2])
    )

    _, cashier = setup

    window = MainWindow(cashier)

    try:
        assert get_sidebar_buttons(window) == {
            "Dashboard",
            "Inventory",
            "Store Sales",
            "Fuel Management",
            "Sign Out"
        }

        window.show_inventory()

        page = window.content_layout.itemAt(0).widget()

        assert type(page).__name__ == "InventoryPage"

        window.show_reports()

        assert len(warnings) == 1

        assert "Access denied" in warnings[0]

        assert (
                window.content_layout.itemAt(0).widget()
                is page
        )

    finally:
        window.hide()
        window.deleteLater()

def test_gui_manager_permissions(
        setup, qt_app, monkeypatch
):
    from ui.main_window import MainWindow
    from PySide6.QtWidgets import QMessageBox

    monkeypatch.setattr(
        QMessageBox, "warning", fail_gui_warning
    )

    admin, _ = setup

    admin.create_user(
        "manager01",
        PASSWORD,
        "Manager"
    )

    token = admin.auth.login(
        "manager01", PASSWORD
    )

    manager = ApplicationSession(
        admin.auth,
        token,
        admin.inventory,
        admin.reports,
        admin.sales,
        admin.fuel,
        admin.employees,
        admin.shifts,
        admin.payroll,
        admin.purchases,
        admin.expiration,
        admin.performance
    )

    window = MainWindow(manager)

    try:
        buttons = get_sidebar_buttons(window)

        assert len(buttons) == 11

        assert "Reports" in buttons

        assert "Payroll" in buttons

        assert "User Management" not in buttons

        window.show_reports()

        page = window.content_layout.itemAt(0).widget()

        assert type(page).__name__ == "ReportsPage"

    finally:
        window.hide()
        window.deleteLater()


def test_full_sales_integration(
    setup, qt_app, monkeypatch
):
    from contextlib import closing
    from database.db import connect
    from PySide6.QtCore import QDate

    from PySide6.QtWidgets import (
        QProgressBar,
        QMessageBox
    )

    from ui.reports_page import ReportsPage

    monkeypatch.setattr(
        QMessageBox, "warning", fail_gui_warning
    )

    admin, cashier = setup

    admin.add_product(
        "P001", "Coffee", 1000, 100, 10
    )

    admin.set_product_category(
        "P001", "Coffee"
    )

    sale = cashier.complete_sale({
        "P001": 5
    })

    assert sale.total_agorot == 5000

    assert admin.list_products()[0].quantity == 95

    db_path = admin.sales.repository.db_path

    with closing(connect(db_path)) as conn:
        with conn:
            conn.execute("""
                UPDATE Sales
                SET sale_date = '2026-12-10 10:00:00'
            """)

    report = admin.generate_report(
        "2026-12-01",
        "2026-12-31"
    )

    assert report.store_revenue_agorot == 5000
    assert report.store_transactions == 1

    assert report.top_products[0].units_sold == 5

    performance = {
        item.metric: item
        for item in admin.monthly_performance(
            2026, 12
        )
    }

    assert performance["COFFEE_UNITS"].actual_value == 5

    page = ReportsPage(admin)

    try:
        page.start_date.setDate(
            QDate(2026, 12, 1)
        )

        page.end_date.setDate(
            QDate(2026, 12, 31)
        )

        page.refresh()

        chart_layout = page.top_chart.chart_layout

        bars = []

        for index in range(chart_layout.count()):

            widget = chart_layout.itemAt(index).widget()

            if isinstance(widget, QProgressBar):
                bars.append(widget)

        assert len(bars) == 1

        assert bars[0].format() == "5 units"

        assert bars[0].value() == 1000

    finally:
        page.deleteLater()


def test_purchase_to_sale_integration(setup):
    admin, cashier = setup

    admin.add_product(
        "P001", "Water", 500, 10, 2
    )

    admin.add_supplier(
        "S001",
        "Test Supplier"
    )

    order_id = admin.create_purchase_order(
        "S001",
        {
            "P001": (50, 200)
        }
    )

    assert admin.list_products()[0].quantity == 10

    admin.receive_purchase_order(order_id)

    assert admin.list_products()[0].quantity == 60

    with pytest.raises(ValueError):
        admin.receive_purchase_order(order_id)

    assert admin.list_products()[0].quantity == 60

    sale = cashier.complete_sale({
        "P001": 5
    })

    assert sale.total_agorot == 2500

    assert admin.list_products()[0].quantity == 55


def test_disabled_user_cannot_perform_operations(setup):
    admin, cashier = setup

    admin.add_product(
        "P001", "Coffee", 1000, 20, 5
    )

    user = cashier.current_user()

    admin.set_user_active(
        user.user_id, False
    )

    with pytest.raises(PermissionError):
        cashier.complete_sale({
            "P001": 5
        })

    with pytest.raises(PermissionError):
        cashier.list_products()

    with pytest.raises(PermissionError):
        admin.auth.login(
            user.username, PASSWORD
        )

    assert admin.list_products()[0].quantity == 20
