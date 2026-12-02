# Fuel Station Management System

A desktop management application designed to simplify
daily fuel station operations, inventory management,
sales tracking, employee scheduling, and business reporting.

Built with Python, PySide6, and SQLite using a layered
architecture with automated testing and role-based access control.

![Python](https://img.shields.io/badge/Python-3.13-blue)
![PySide6](https://img.shields.io/badge/GUI-PySide6-green)
![SQLite](https://img.shields.io/badge/Database-SQLite-blue)
![Tests](https://img.shields.io/badge/Tests-231%20Passed-brightgreen)

## Overview

This project was inspired by real-world experience in fuel
station operations. Its purpose is to combine common station
management tasks into a single desktop application.

The system separates presentation, business logic,
data access, and database storage to improve maintainability,
testability, and reliability.

## Dashboard

![Dashboard](docs/screenshots/dashboard.png)

## Features

| Module | Description |
|---|---|
| Dashboard | Monthly revenue and station overview |
| Inventory | Product management, stock adjustments, and low-stock alerts |
| Store Sales | Shopping cart, sales transactions, and receipts |
| Fuel Management | Fuel types, tanks, prices, refills, and fuel sales |
| Employees | Employee records and shift scheduling |
| Payroll | Monthly estimated working hours and base pay |
| Suppliers | Supplier management and purchase orders |
| Expiration Alerts | Product batches and expiration reminders |
| Sales Targets | Monthly targets and performance tracking |
| Reports | Daily reports, revenue summaries, and sales charts |
| User Management | User accounts and role-based permissions |

## Screenshots

### Inventory Management

![Inventory](docs/screenshots/inventory.png)

### Store Sales

![Store Sales](docs/screenshots/sales.png)

### Fuel Management

![Fuel Management](docs/screenshots/fuel.png)

### Employees and Shifts

![Employees](docs/screenshots/employees.png)

### Estimated Payroll

![Payroll](docs/screenshots/payroll.png)

### Suppliers and Purchase Orders

![Suppliers](docs/screenshots/suppliers.png)

### Expiration Alerts

![Expiration Alerts](docs/screenshots/expiration.png)

### Sales Targets and Performance

![Performance](docs/screenshots/performance.png)

### Reports and Analytics

![Reports](docs/screenshots/reports.png)

### User Management

![User Management](docs/screenshots/users.png)

## Technology Stack

- Python 3.13
- PySide6 (Qt for Python)
- SQLite
- pytest
- Git and GitHub

## Architecture

```text
Presentation Layer (PySide6)
            |
Application Session
            |
Business Logic (Services)
            |
Data Access (Repositories)
            |
SQLite Database
```

The application follows a layered architecture:

- UI: desktop screens and user interaction.
- Application Session: permission-aware service access.
- Services: business rules and input validation.
- Repositories: database operations.
- Models: structured application data.
- Database: schema initialization and persistent storage.

## Project Structure

```text
FuelStationManagementSystem/
|-- database/
|-- models/
|-- repositories/
|-- services/
|-- ui/
|-- tests/
|-- docs/
|   `-- screenshots/
|-- main.py
|-- seed_demo.py
|-- requirements.txt
|-- .gitignore
`-- README.md
```

## Installation

Python 3.13 is recommended.

The application was developed and tested on Windows.

### 1. Clone the repository

```bash
git clone https://github.com/samy8098/FuelStationManagementSystem.git
cd FuelStationManagementSystem
```

### 2. Create a virtual environment

```powershell
python -m venv .venv
```

### 3. Activate the virtual environment

```powershell
.\.venv\Scripts\Activate.ps1
```

### 4. Install dependencies

```powershell
python -m pip install -r requirements.txt
```

### 5. Run the application

```powershell
python main.py
```

On the first launch, the application initializes its local
SQLite database and prompts the user to create an administrator
account.

## Demo Mode

The project includes a demo data generator that creates
a separate database containing fictional station data.

```powershell
python seed_demo.py
```

Choose a demo administrator password when prompted.

Start the application in demo mode:

```powershell
python main.py --demo
```

Administrator username:

```text
demo_admin
```

Use the password selected during demo database creation.

Manager and cashier credentials are generated automatically
and displayed locally during setup.

The demo includes:

- 12 products
- 5 employees
- 9 scheduled shifts
- 2 fuel tanks
- 3 suppliers
- 3 purchase orders
- 12 store sales
- 8 fuel sales
- 6 expiration batches
- 5 monthly performance targets
- 3 user accounts

The demo database is separate from the normal application
database. Existing demo databases are not overwritten.

## User Roles

| Permission | Admin | Manager | Cashier |
|---|---|---|---|
| View inventory | Yes | Yes | Yes |
| Process store sales | Yes | Yes | Yes |
| Process fuel sales | Yes | Yes | Yes |
| Manage inventory | Yes | Yes | No |
| Manage fuel tanks | Yes | Yes | No |
| Manage employees and shifts | Yes | Yes | No |
| View estimated payroll | Yes | Yes | No |
| Manage suppliers | Yes | Yes | No |
| Manage expiration alerts | Yes | Yes | No |
| Manage sales targets | Yes | Yes | No |
| View financial reports | Yes | Yes | No |
| Manage user accounts | Yes | No | No |

## Security and Data Integrity

- Password hashing using PBKDF2-HMAC-SHA256
- Random password salts
- Role-based access control
- In-memory authentication sessions
- Session revocation when accounts are disabled
- Parameterized SQL queries for user-supplied values
- SQLite foreign key constraints
- Transactional sales and inventory updates
- Duplicate purchase receipt prevention
- Input validation
- Integer-based storage for monetary values and fuel volumes

Local database files and virtual environments are excluded
from version control.

## Automated Testing

The project contains 231 passing automated tests covering:

- Database initialization
- Product and inventory operations
- Sales transactions
- Employee management
- Shift scheduling and estimated payroll
- Fuel operations
- Purchase orders
- Expiration tracking
- Performance targets
- Financial reports
- Authentication and authorization
- GUI navigation
- Cross-module integration
- Demo database creation

Run all tests:

```powershell
python -m pytest -v
```

Latest reported test result:

```text
231 passed
```

Tests use temporary databases to avoid modifying local
application data.

## Project Limitations

This project is intended for educational and portfolio purposes.

- Payroll calculations are estimates based on scheduled shifts.
- Sales receipts are not certified tax invoices.
- Expiration alerts do not automatically remove inventory.
- Revenue reports do not calculate net profit.
- Fuel transactions are simulated through software without
  physical pump integration.
- Authentication is designed for local desktop use and has
  not undergone a comprehensive security audit.

## Future Improvements

- CSV and PDF report exports
- Password reset and account recovery
- Advanced analytics and forecasting
- Multi-station management
- Cloud synchronization
- Web-based administration
- Desktop application installer

## Author

Sami Mansour

Computer Science Student | Software Development

GitHub: https://github.com/samy8098
