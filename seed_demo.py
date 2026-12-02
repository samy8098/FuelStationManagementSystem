from pathlib import Path
from datetime import datetime, timedelta, time
from zoneinfo import ZoneInfo
from getpass import getpass
from secrets import token_urlsafe

from database.db import initialize_database

from repositories.product_repository import ProductRepository
from repositories.sale_repository import SaleRepository
from repositories.employee_repository import EmployeeRepository
from repositories.shift_repository import ShiftRepository
from repositories.fuel_repository import FuelRepository
from repositories.purchase_repository import PurchaseRepository
from repositories.expiration_repository import ExpirationRepository
from repositories.performance_repository import PerformanceRepository
from repositories.user_repository import UserRepository

from services.inventory_service import InventoryService
from services.sales_service import SalesService
from services.employee_service import EmployeeService
from services.shift_service import ShiftService
from services.fuel_service import FuelService
from services.purchase_service import PurchaseService
from services.expiration_service import ExpirationService
from services.performance_service import PerformanceService
from services.auth_service import AuthService


DEMO_DB = Path(__file__).resolve().parent / "demo.db"


def seed_demo(db_path, password):

    db_path = Path(db_path)

    if db_path.name != "demo.db":
        raise ValueError("Only demo.db can be seeded")

    if not 15 <= len(password) <= 128:
        raise ValueError(
            "Password must contain 15-128 characters"
        )

    # Never overwrite an existing database.
    with db_path.open("xb"):
        pass

    try:
        initialize_database(db_path)

        inventory = InventoryService(
            ProductRepository(db_path)
        )

        sales = SalesService(
            SaleRepository(db_path)
        )

        employees = EmployeeService(
            EmployeeRepository(db_path)
        )

        shifts = ShiftService(
            ShiftRepository(db_path)
        )

        fuel = FuelService(
            FuelRepository(db_path)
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

        auth = AuthService(
            UserRepository(db_path)
        )

        timezone = ZoneInfo("Asia/Jerusalem")
        today = datetime.now(timezone).date()

        # User accounts

        auth.bootstrap_admin(
            "demo_admin", password
        )

        token = auth.login(
            "demo_admin", password
        )

        manager_password = token_urlsafe(20)
        cashier_password = token_urlsafe(20)

        auth.create_user(
            token,
            "demo_manager",
            manager_password,
            "Manager"
        )

        auth.create_user(
            token,
            "demo_cashier",
            cashier_password,
            "Cashier"
        )

        # Inventory

        products = [
            ("P001", "Cappuccino", 1200, 250, 30),
            ("P002", "Espresso", 800, 180, 20),
            ("P003", "Croissant", 1000, 100, 15),
            ("P004", "Chocolate Pastry", 1200, 80, 15),
            ("P005", "Mineral Water", 600, 200, 25),
            ("P006", "Cola", 900, 150, 20),
            ("P007", "Energy Drink", 1100, 80, 15),
            ("P008", "Chocolate Bar", 700, 100, 10),
            ("P009", "Potato Chips", 800, 90, 10),
            ("P010", "Milk", 750, 8, 10),
            ("P011", "Sandwich", 1800, 45, 10),
            ("P012", "Orange Juice", 1000, 5, 10)
        ]

        for product in products:
            inventory.add_product(*product)

        for sku in ("P001", "P002"):
            performance.set_category(
                sku, "Coffee"
            )

        for sku in ("P003", "P004"):
            performance.set_category(
                sku, "Pastry"
            )

        # Employees

        staff = [
            ("E001", "Adam Miller", "Manager", 5500),
            ("E002", "Daniel Smith", "Cashier", 4200),
            ("E003", "Sara Wilson", "Cashier", 4200),
            ("E004", "Omar Brown", "Fuel Attendant", 4000),
            ("E005", "Lina Davis", "Shift Leader", 4800)
        ]

        for employee in staff:
            employees.add_employee(*employee)

        # Scheduled shifts

        for offset in range(3):

            day = today + timedelta(days=offset)

            schedule = [
                ("E002", 6),
                ("E003", 14),
                ("E004", 22)
            ]

            for employee_code, hour in schedule:

                start = datetime.combine(
                    day,
                    time(hour),
                    tzinfo=timezone
                )

                end = start + timedelta(hours=8)

                shifts.schedule_shift(
                    employee_code,
                    start.isoformat(timespec="minutes"),
                    end.isoformat(timespec="minutes")
                )

        # Fuel types and tanks

        fuel.add_fuel_type(
            "F95", "Gasoline 95", 720
        )

        fuel.add_fuel_type(
            "DSL", "Diesel", 680
        )

        fuel.add_tank(
            "T001", "F95",
            40000000, 28000000
        )

        fuel.add_tank(
            "T002", "DSL",
            30000000, 5000000
        )

        fuel_transactions = [
            ("T001", 42000),
            ("T001", 35000),
            ("T002", 65000),
            ("T001", 28000),
            ("T002", 50000),
            ("T001", 45000),
            ("T001", 38000),
            ("T002", 70000)
        ]

        for tank, volume in fuel_transactions:
            fuel.sell_fuel(tank, volume)

        # Suppliers and purchase orders

        purchases.add_supplier(
            "S001", "Demo Food Distribution"
        )

        purchases.add_supplier(
            "S002", "Demo Beverage Supply"
        )

        purchases.add_supplier(
            "S003", "Demo Bakery"
        )

        order_id = purchases.create_order(
            "S001",
            {
                "P008": (50, 350),
                "P009": (40, 400)
            }
        )

        purchases.receive_order(order_id)

        purchases.create_order(
            "S002",
            {
                "P005": (100, 250),
                "P006": (60, 450)
            }
        )

        cancelled_id = purchases.create_order(
            "S003",
            {
                "P003": (30, 500)
            }
        )

        purchases.cancel_order(cancelled_id)

        # Store sales

        carts = [
            {"P001": 2, "P003": 2},
            {"P002": 1, "P004": 1},
            {"P001": 3, "P005": 2},
            {"P005": 5, "P009": 2},
            {"P006": 3, "P008": 2},
            {"P001": 2, "P003": 1},
            {"P002": 2, "P011": 1},
            {"P001": 4, "P004": 2},
            {"P005": 3, "P007": 2},
            {"P003": 3, "P006": 2},
            {"P001": 1, "P003": 1},
            {"P008": 4, "P009": 3}
        ]

        for cart in carts:
            sales.complete_sale(cart)

        # Expiration batches

        batches = [
            ("P010", "B001", -2),
            ("P011", "B002", 0),
            ("P003", "B003", 3),
            ("P004", "B004", 5),
            ("P008", "B005", 60),
            ("P012", "B006", 30)
        ]

        for sku, batch_code, days in batches:

            expiry = today + timedelta(days=days)

            expiration.add_batch(
                sku,
                batch_code,
                expiry.isoformat()
            )

        # Monthly performance targets

        targets = [
            ("STORE_REVENUE", 22000000),
            ("FUEL_VOLUME", 400000000),
            ("COFFEE_UNITS", 5000),
            ("PASTRY_UNITS", 4000),
            ("COFFEE_PASTRY_RATE", 4000)
        ]

        for metric, value in targets:

            performance.set_target(
                today.year,
                today.month,
                metric,
                value
            )

        auth.logout(token)

        return {
            "demo_manager": manager_password,
            "demo_cashier": cashier_password
        }

    except BaseException:
        db_path.unlink(missing_ok=True)
        raise


def main():

    if DEMO_DB.exists():
        print("demo.db already exists.")
        print("Existing data was not changed.")
        return

    password = getpass(
        "Choose demo admin password (15+ characters): "
    )

    confirm = getpass(
        "Confirm password: "
    )

    if password != confirm:
        print("Passwords do not match.")
        return

    credentials = seed_demo(
        DEMO_DB, password
    )

    print("\nDemo database created successfully.")

    print("\nAdmin username: demo_admin")

    print("\nGenerated demo account credentials:")

    for username, generated_password in credentials.items():
        print(f"{username}: {generated_password}")

    print("\nKeep these passwords private.")
    print("Start the application with: python main.py --demo")


if __name__ == "__main__":
    main()
