import sqlite3
from contextlib import closing

from pathlib import Path


DEFAULT_DB = Path(__file__).resolve().parent.parent / "station.db"


def connect(db_path=DEFAULT_DB):
    connection = sqlite3.connect(db_path)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")

    return connection


def initialize_database(db_path=DEFAULT_DB):
    with closing(connect(db_path)) as connection:
        connection.executescript("""
            BEGIN TRANSACTION;

            CREATE TABLE IF NOT EXISTS Products (
                product_id INTEGER PRIMARY KEY,
                sku TEXT NOT NULL UNIQUE,
                name TEXT NOT NULL,
                price_agorot INTEGER NOT NULL
                    CHECK (price_agorot >= 0),
                quantity INTEGER NOT NULL
                    CHECK (quantity >= 0),
                min_stock INTEGER NOT NULL
                    CHECK (min_stock >= 0)
            ) STRICT;

            CREATE TABLE IF NOT EXISTS Sales (
                sale_id INTEGER PRIMARY KEY,
                sale_date TEXT NOT NULL
                    DEFAULT CURRENT_TIMESTAMP,
                total_agorot INTEGER NOT NULL
                    CHECK (total_agorot >= 0)
            ) STRICT;

            CREATE TABLE IF NOT EXISTS SaleItems (
                item_id INTEGER PRIMARY KEY,
                sale_id INTEGER NOT NULL,
                product_id INTEGER NOT NULL,
                quantity INTEGER NOT NULL
                    CHECK (quantity > 0),
                unit_price_agorot INTEGER NOT NULL
                    CHECK (unit_price_agorot >= 0),

                FOREIGN KEY (sale_id)
                    REFERENCES Sales(sale_id),

                FOREIGN KEY (product_id)
                    REFERENCES Products(product_id),

                UNIQUE (sale_id, product_id)
            ) STRICT;
CREATE TABLE IF NOT EXISTS Employees (
    employee_id INTEGER PRIMARY KEY,
    employee_code TEXT NOT NULL UNIQUE,
    name TEXT NOT NULL,
    role TEXT NOT NULL,
    hourly_rate_agorot INTEGER NOT NULL
        CHECK (hourly_rate_agorot >= 0),
    active INTEGER NOT NULL DEFAULT 1
        CHECK (active IN (0, 1))
) STRICT;

CREATE TABLE IF NOT EXISTS Shifts (
    shift_id INTEGER PRIMARY KEY,
    employee_id INTEGER NOT NULL,
    start_utc TEXT NOT NULL,
    end_utc TEXT NOT NULL,
    hourly_rate_agorot INTEGER NOT NULL
        CHECK (hourly_rate_agorot >= 0),
    status TEXT NOT NULL DEFAULT 'Scheduled'
        CHECK (status IN ('Scheduled', 'Cancelled')),

    CHECK (end_utc > start_utc),

    FOREIGN KEY (employee_id)
        REFERENCES Employees(employee_id)
) STRICT;

CREATE INDEX IF NOT EXISTS idx_shifts_employee
ON Shifts(employee_id, start_utc, end_utc);

CREATE TABLE IF NOT EXISTS FuelTypes (
    fuel_code TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    price_agorot_per_liter INTEGER NOT NULL
        CHECK (price_agorot_per_liter BETWEEN 0 AND 1000000)
) STRICT;

CREATE TABLE IF NOT EXISTS FuelTanks (
    tank_code TEXT PRIMARY KEY,
    fuel_code TEXT NOT NULL,
    capacity_ml INTEGER NOT NULL
        CHECK (capacity_ml BETWEEN 1 AND 1000000000),
    stock_ml INTEGER NOT NULL
        CHECK (stock_ml >= 0 AND stock_ml <= capacity_ml),

    FOREIGN KEY (fuel_code)
        REFERENCES FuelTypes(fuel_code)
) STRICT;

CREATE TABLE IF NOT EXISTS FuelSales (
    sale_id INTEGER PRIMARY KEY,
    tank_code TEXT NOT NULL,
    volume_ml INTEGER NOT NULL
        CHECK (volume_ml BETWEEN 1 AND 1000000000),
    price_agorot_per_liter INTEGER NOT NULL
        CHECK (price_agorot_per_liter BETWEEN 0 AND 1000000),
    total_agorot INTEGER NOT NULL
        CHECK (total_agorot >= 0),
    sale_date TEXT NOT NULL
        DEFAULT CURRENT_TIMESTAMP,

    FOREIGN KEY (tank_code)
        REFERENCES FuelTanks(tank_code)
) STRICT;

CREATE TABLE IF NOT EXISTS Suppliers (
    supplier_id INTEGER PRIMARY KEY,
    supplier_code TEXT NOT NULL UNIQUE,
    name TEXT NOT NULL,
    phone TEXT NOT NULL DEFAULT '',
    email TEXT NOT NULL DEFAULT ''
) STRICT;

CREATE TABLE IF NOT EXISTS PurchaseOrders (
    order_id INTEGER PRIMARY KEY,
    supplier_id INTEGER NOT NULL,
    order_date TEXT NOT NULL
        DEFAULT CURRENT_TIMESTAMP,
    received_at TEXT,
    total_agorot INTEGER NOT NULL
        CHECK (total_agorot >= 0),
    status TEXT NOT NULL DEFAULT 'Pending'
        CHECK (status IN (
            'Pending', 'Received', 'Cancelled'
        )),

    FOREIGN KEY (supplier_id)
        REFERENCES Suppliers(supplier_id)
) STRICT;

CREATE TABLE IF NOT EXISTS PurchaseOrderItems (
    item_id INTEGER PRIMARY KEY,
    order_id INTEGER NOT NULL,
    product_id INTEGER NOT NULL,
    quantity INTEGER NOT NULL
        CHECK (quantity BETWEEN 1 AND 1000000000),
    unit_cost_agorot INTEGER NOT NULL
        CHECK (unit_cost_agorot BETWEEN 0 AND 1000000),

    FOREIGN KEY (order_id)
        REFERENCES PurchaseOrders(order_id),

    FOREIGN KEY (product_id)
        REFERENCES Products(product_id),

    UNIQUE (order_id, product_id)
) STRICT;
CREATE TABLE IF NOT EXISTS ProductBatches (
    batch_id INTEGER PRIMARY KEY,
    product_id INTEGER NOT NULL,
    batch_code TEXT NOT NULL,
    expiry_date TEXT NOT NULL,
    resolved INTEGER NOT NULL DEFAULT 0
        CHECK (resolved IN (0, 1)),
    resolved_at TEXT,

    FOREIGN KEY (product_id)
        REFERENCES Products(product_id),

    UNIQUE (product_id, batch_code)
) STRICT;

CREATE INDEX IF NOT EXISTS idx_batches_expiry
ON ProductBatches(resolved, expiry_date);
CREATE TABLE IF NOT EXISTS ProductCategories (
    product_id INTEGER PRIMARY KEY,
    category TEXT NOT NULL
        CHECK (category IN ('Coffee', 'Pastry', 'Other')),

    FOREIGN KEY (product_id)
        REFERENCES Products(product_id)
) STRICT;

CREATE TABLE IF NOT EXISTS SaleItemCategories (
    item_id INTEGER PRIMARY KEY,
    category TEXT NOT NULL
        CHECK (category IN ('Coffee', 'Pastry', 'Other')),

    FOREIGN KEY (item_id)
        REFERENCES SaleItems(item_id)
) STRICT;

CREATE TABLE IF NOT EXISTS MonthlyTargets (
    month_key TEXT NOT NULL,
    metric TEXT NOT NULL
        CHECK (metric IN (
            'STORE_REVENUE',
            'FUEL_VOLUME',
            'COFFEE_UNITS',
            'PASTRY_UNITS',
            'COFFEE_PASTRY_RATE'
        )),
    target_value INTEGER NOT NULL
        CHECK (target_value > 0),

    PRIMARY KEY (month_key, metric)
) STRICT;

CREATE TRIGGER IF NOT EXISTS snapshot_sale_category
AFTER INSERT ON SaleItems
BEGIN
    INSERT INTO SaleItemCategories (item_id, category)
    VALUES (
        NEW.item_id,
        COALESCE(
            (
                SELECT category
                FROM ProductCategories
                WHERE product_id = NEW.product_id
            ),
            'Other'
        )
    );
END;
CREATE TABLE IF NOT EXISTS Users (
    user_id INTEGER PRIMARY KEY,
    username TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    role TEXT NOT NULL
        CHECK (role IN ('Admin', 'Manager', 'Cashier')),
    active INTEGER NOT NULL DEFAULT 1
        CHECK (active IN (0, 1)),
    created_at TEXT NOT NULL
        DEFAULT CURRENT_TIMESTAMP
) STRICT;

            COMMIT;
        """)