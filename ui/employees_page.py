import sqlite3

from datetime import datetime
from zoneinfo import ZoneInfo

from PySide6.QtGui import QColor

from PySide6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QFormLayout,
    QLabel,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QHeaderView,
    QAbstractItemView,
    QDialog,
    QDialogButtonBox,
    QLineEdit,
    QDoubleSpinBox,
    QInputDialog,
    QMessageBox
)


class EmployeeDialog(QDialog):

    def __init__(self, employee=None, parent=None):
        super().__init__(parent)

        self.setWindowTitle(
            "Edit Employee"
            if employee else "Add Employee"
        )

        self.setMinimumWidth(400)

        layout = QFormLayout(self)

        self.code = QLineEdit()
        self.name = QLineEdit()
        self.role = QLineEdit()

        self.rate = QDoubleSpinBox()
        self.rate.setDecimals(2)
        self.rate.setRange(0, 100000)
        self.rate.setPrefix("₪ ")

        layout.addRow("Employee code", self.code)
        layout.addRow("Full name", self.name)
        layout.addRow("Job role", self.role)
        layout.addRow("Hourly rate", self.rate)

        if employee is not None:
            self.code.setText(employee.employee_code)
            self.code.setReadOnly(True)

            self.name.setText(employee.name)
            self.role.setText(employee.role)

            self.rate.setValue(
                employee.hourly_rate_agorot / 100
            )

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok
            | QDialogButtonBox.StandardButton.Cancel
        )

        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)

        layout.addRow(buttons)

    def get_data(self):
        return (
            self.code.text(),
            self.name.text(),
            self.role.text(),
            round(self.rate.value() * 100)
        )


class EmployeesPage(QWidget):

    def __init__(self, session):
        super().__init__()

        self.session = session
        self.employees = {}
        self.shifts = {}
        self.timezone = ZoneInfo("Asia/Jerusalem")

        layout = QVBoxLayout(self)
        layout.setSpacing(12)

        title = QLabel("Employees & Shifts")
        title.setObjectName("pageTitle")
        layout.addWidget(title)

        self.summary = QLabel()
        layout.addWidget(self.summary)

        layout.addWidget(QLabel("Employees"))

        self.employees_table = self.create_table([
            "Code",
            "Full Name",
            "Job Role",
            "Hourly Rate",
            "Status"
        ])

        layout.addWidget(self.employees_table, 1)

        employee_actions = QHBoxLayout()

        self.add_button(
            employee_actions,
            "Add Employee",
            self.add_employee
        )

        self.add_button(
            employee_actions,
            "Edit Employee",
            self.edit_employee
        )

        self.add_button(
            employee_actions,
            "Change Status",
            self.change_status
        )

        self.add_button(
            employee_actions,
            "Refresh",
            self.refresh
        )

        layout.addLayout(employee_actions)

        layout.addWidget(QLabel("Shift Schedule"))

        self.shifts_table = self.create_table([
            "Shift ID",
            "Employee",
            "Start Time",
            "End Time",
            "Hours",
            "Status"
        ])

        layout.addWidget(self.shifts_table, 2)

        shift_actions = QHBoxLayout()

        self.add_button(
            shift_actions,
            "Schedule Shift",
            self.schedule_shift
        )

        self.add_button(
            shift_actions,
            "Cancel Shift",
            self.cancel_shift
        )

        layout.addLayout(shift_actions)

        self.refresh()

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

        table.setSelectionMode(
            QAbstractItemView.SelectionMode.SingleSelection
        )

        table.horizontalHeader().setSectionResizeMode(
            QHeaderView.ResizeMode.Stretch
        )

        table.verticalHeader().setVisible(False)

        return table

    def add_button(self, layout, text, action):
        button = QPushButton(text)

        button.clicked.connect(
            lambda checked=False: self.execute(action)
        )

        layout.addWidget(button)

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

    def selected_key(self, table):
        rows = table.selectionModel().selectedRows()

        if not rows:
            QMessageBox.warning(
                self,
                "Selection Required",
                "Please select a row first."
            )

            return None

        return table.item(
            rows[0].row(), 0
        ).text()

    def local_time(self, value):
        timestamp = datetime.fromisoformat(value)

        return timestamp.astimezone(
            self.timezone
        ).strftime("%Y-%m-%d %H:%M")

    def refresh(self):
        employees = self.session.list_employees()
        shifts = self.session.list_shifts()

        self.employees = {
            employee.employee_code: employee
            for employee in employees
        }

        self.shifts = {
            shift.shift_id: shift
            for shift in shifts
        }

        active_count = sum(
            employee.active
            for employee in employees
        )

        scheduled_count = sum(
            shift.status == "Scheduled"
            for shift in shifts
        )

        self.summary.setText(
            f"Employees: {len(employees)}  |  "
            f"Active: {active_count}  |  "
            f"Scheduled shifts: {scheduled_count}"
        )

        self.fill_table(
            self.employees_table,
            [
                (
                    employee.employee_code,
                    employee.name,
                    employee.role,
                    f"₪{employee.hourly_rate_agorot / 100:.2f}",
                    "Active" if employee.active
                    else "Inactive"
                )
                for employee in employees
            ]
        )

        for row, employee in enumerate(employees):
            color = (
                "#86efac"
                if employee.active
                else "#f87171"
            )

            self.employees_table.item(
                row, 4
            ).setForeground(QColor(color))

        self.fill_table(
            self.shifts_table,
            [
                (
                    shift.shift_id,
                    shift.employee_code,
                    self.local_time(shift.start_utc),
                    self.local_time(shift.end_utc),
                    f"{shift.duration_hours:.2f}",
                    shift.status
                )
                for shift in shifts
            ]
        )

        for row, shift in enumerate(shifts):
            color = (
                "#86efac"
                if shift.status == "Scheduled"
                else "#f87171"
            )

            self.shifts_table.item(
                row, 5
            ).setForeground(QColor(color))

    def add_employee(self):
        dialog = EmployeeDialog(parent=self)

        if dialog.exec() == QDialog.DialogCode.Accepted:
            self.session.add_employee(
                *dialog.get_data()
            )

            self.refresh()

    def edit_employee(self):
        code = self.selected_key(
            self.employees_table
        )

        if code is None:
            return

        employee = self.employees[code]

        dialog = EmployeeDialog(employee, self)

        if dialog.exec() == QDialog.DialogCode.Accepted:
            self.session.update_employee(
                *dialog.get_data()
            )

            self.refresh()

    def change_status(self):
        code = self.selected_key(
            self.employees_table
        )

        if code is None:
            return

        employee = self.employees[code]

        new_status = not employee.active

        action = (
            "Activate" if new_status
            else "Deactivate"
        )

        answer = QMessageBox.question(
            self,
            "Change Employee Status",
            f"{action} employee {code}?"
        )

        if answer != QMessageBox.StandardButton.Yes:
            return

        self.session.set_employee_active(
            code, new_status
        )

        self.refresh()

    def schedule_shift(self):
        code = self.selected_key(
            self.employees_table
        )

        if code is None:
            return

        employee = self.employees[code]

        if not employee.active:
            raise ValueError("Employee is inactive")

        example = datetime.now(
            self.timezone
        ).replace(
            hour=6,
            minute=0,
            second=0,
            microsecond=0
        )

        start, accepted = QInputDialog.getText(
            self,
            "Schedule Shift",
            "Start time with timezone offset:",
            text=example.isoformat(timespec="minutes")
        )

        if not accepted:
            return

        end, accepted = QInputDialog.getText(
            self,
            "Schedule Shift",
            "End time with timezone offset:",
            text=example.replace(hour=14).isoformat(
                timespec="minutes"
            )
        )

        if not accepted:
            return

        self.session.schedule_shift(
            code, start, end
        )

        self.refresh()

    def cancel_shift(self):
        key = self.selected_key(
            self.shifts_table
        )

        if key is None:
            return

        shift_id = int(key)

        if self.shifts[shift_id].status == "Cancelled":
            raise ValueError("Shift already cancelled")

        answer = QMessageBox.question(
            self,
            "Cancel Shift",
            f"Cancel shift #{shift_id}?"
        )

        if answer != QMessageBox.StandardButton.Yes:
            return

        self.session.cancel_shift(shift_id)

        self.refresh()
