class ApplicationSession:

    def __init__(
            self, auth, token, inventory, reports,
            sales, fuel, employees, shifts, payroll,
            purchases, expiration, performance
    ):
        self.auth = auth
        self.token = token
        self.inventory = inventory
        self.reports = reports
        self.sales = sales
        self.fuel = fuel
        self.employees = employees
        self.shifts = shifts
        self.payroll = payroll
        self.purchases = purchases
        self.expiration = expiration
        self.performance = performance

    def current_user(self):
        return self.auth.current_user(self.token)

    def can(self, permission):
        return self.auth.has_permission(
            self.token, permission
        )

    def list_products(self):
        self.auth.require_permission(
            self.token, "inventory.read"
        )

        return self.inventory.list_products()

    def monthly_report(self, year, month):
        self.auth.require_permission(
            self.token, "reports.read"
        )

        return self.reports.monthly_report(year, month)
    def search_products(self, keyword):
        self.auth.require_permission(
            self.token, "inventory.read"
        )

        return self.inventory.search_products(keyword)

    def add_product(self, sku, name, price, quantity, min_stock):
        self.auth.require_permission(
            self.token, "inventory.manage"
        )

        return self.inventory.add_product(
            sku, name, price, quantity, min_stock
        )

    def update_product(self, sku, name, price, min_stock):
        self.auth.require_permission(
            self.token, "inventory.manage"
        )

        self.inventory.update_product(
            sku, name, price, min_stock
        )

    def adjust_stock(self, sku, amount):
        self.auth.require_permission(
            self.token, "inventory.manage"
        )

        self.inventory.adjust_stock(sku, amount)
    def complete_sale(self, cart):
        self.auth.require_permission(
            self.token, "sales.write"
        )

        return self.sales.complete_sale(cart)

    def get_sale(self, sale_id):
        self.auth.require_permission(
            self.token, "sales.write"
        )

        return self.sales.get_sale(sale_id)
    def list_fuel_types(self):
        self.auth.require_permission(
            self.token, "fuel.sell"
        )

        return self.fuel.list_fuel_types()

    def list_fuel_tanks(self):
        self.auth.require_permission(
            self.token, "fuel.sell"
        )

        return self.fuel.list_tanks()

    def add_fuel_type(self, code, name, price):
        self.auth.require_permission(
            self.token, "fuel.manage"
        )

        self.fuel.add_fuel_type(code, name, price)

    def update_fuel_price(self, code, price):
        self.auth.require_permission(
            self.token, "fuel.manage"
        )

        self.fuel.update_price(code, price)

    def add_fuel_tank(
        self, tank_code, fuel_code,
        capacity_ml, stock_ml=0
    ):
        self.auth.require_permission(
            self.token, "fuel.manage"
        )

        self.fuel.add_tank(
            tank_code, fuel_code,
            capacity_ml, stock_ml
        )

    def refill_fuel_tank(self, tank_code, volume_ml):
        self.auth.require_permission(
            self.token, "fuel.manage"
        )

        self.fuel.refill_tank(tank_code, volume_ml)

    def sell_fuel(self, tank_code, volume_ml):
        self.auth.require_permission(
            self.token, "fuel.sell"
        )

        return self.fuel.sell_fuel(
            tank_code, volume_ml
        )

    def list_fuel_sales(self):
        self.auth.require_permission(
            self.token, "fuel.manage"
        )

        return self.fuel.list_sales()
    def list_employees(self, include_inactive=True):
        self.auth.require_permission(
            self.token, "employees.manage"
        )

        return self.employees.list_employees(
            include_inactive
        )

    def add_employee(self, code, name, role, rate):
        self.auth.require_permission(
            self.token, "employees.manage"
        )

        return self.employees.add_employee(
            code, name, role, rate
        )

    def update_employee(self, code, name, role, rate):
        self.auth.require_permission(
            self.token, "employees.manage"
        )

        self.employees.update_employee(
            code, name, role, rate
        )

    def set_employee_active(self, code, active):
        self.auth.require_permission(
            self.token, "employees.manage"
        )

        if type(active) is not bool:
            raise ValueError("Invalid employee status")

        if active:
            self.employees.activate_employee(code)
        else:
            self.employees.deactivate_employee(code)

    def list_shifts(self, employee_code=None):
        self.auth.require_permission(
            self.token, "shifts.manage"
        )

        return self.shifts.list_shifts(employee_code)

    def schedule_shift(self, employee_code, start, end):
        self.auth.require_permission(
            self.token, "shifts.manage"
        )

        return self.shifts.schedule_shift(
            employee_code, start, end
        )

    def cancel_shift(self, shift_id):
        self.auth.require_permission(
            self.token, "shifts.manage"
        )

        self.shifts.cancel_shift(shift_id)
    def monthly_payroll(self, year, month):
        self.auth.require_permission(
            self.token, "payroll.read"
        )

        return self.payroll.monthly_summary(
            year, month
        )
    def add_supplier(self, code, name, phone="", email=""):
        self.auth.require_permission(
            self.token, "purchases.manage"
        )

        return self.purchases.add_supplier(
            code, name, phone, email
        )

    def list_suppliers(self):
        self.auth.require_permission(
            self.token, "purchases.manage"
        )

        return self.purchases.list_suppliers()

    def create_purchase_order(self, supplier_code, items):
        self.auth.require_permission(
            self.token, "purchases.manage"
        )

        return self.purchases.create_order(
            supplier_code, items
        )

    def get_purchase_order(self, order_id):
        self.auth.require_permission(
            self.token, "purchases.manage"
        )

        return self.purchases.get_order(order_id)

    def list_purchase_orders(self):
        self.auth.require_permission(
            self.token, "purchases.manage"
        )

        return self.purchases.list_orders()

    def receive_purchase_order(self, order_id):
        self.auth.require_permission(
            self.token, "purchases.manage"
        )

        self.purchases.receive_order(order_id)

    def cancel_purchase_order(self, order_id):
        self.auth.require_permission(
            self.token, "purchases.manage"
        )

        self.purchases.cancel_order(order_id)

    def add_expiration_batch(self, sku, batch_code, expiry_date):
        self.auth.require_permission(
            self.token, "expiration.manage"
        )

        return self.expiration.add_batch(
            sku, batch_code, expiry_date
        )

    def list_expiration_batches(self, include_resolved=False):
        self.auth.require_permission(
            self.token, "expiration.manage"
        )

        return self.expiration.list_batches(
            include_resolved
        )

    def resolve_expiration_batch(self, batch_id):
        self.auth.require_permission(
            self.token, "expiration.manage"
        )

        self.expiration.resolve_batch(batch_id)

    def set_product_category(self, sku, category):
        self.auth.require_permission(
            self.token, "performance.manage"
        )

        self.performance.set_category(sku, category)

    def get_product_category(self, sku):
        self.auth.require_permission(
            self.token, "performance.manage"
        )

        return self.performance.get_category(sku)

    def set_sales_target(self, year, month, metric, value):
        self.auth.require_permission(
            self.token, "performance.manage"
        )

        self.performance.set_target(
            year, month, metric, value
        )

    def monthly_performance(self, year, month):
        self.auth.require_permission(
            self.token, "performance.manage"
        )

        return self.performance.monthly_report(
            year, month
        )

    def generate_report(self, start_date, end_date):
        self.auth.require_permission(
            self.token, "reports.read"
        )

        return self.reports.generate_report(
            start_date, end_date
        )

    def list_users(self):
        return self.auth.list_users(self.token)

    def create_user(self, username, password, role):
        return self.auth.create_user(
            self.token,
            username,
            password,
            role
        )

    def set_user_active(self, user_id, active):
        self.auth.set_user_active(
            self.token,
            user_id,
            active
        )

    def logout(self):
        self.auth.logout(self.token)
