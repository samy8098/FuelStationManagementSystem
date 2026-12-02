import sqlite3

from calendar import month_name
from datetime import datetime
from zoneinfo import ZoneInfo

from PySide6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QGridLayout,
    QLabel,
    QPushButton,
    QSpinBox,
    QComboBox,
    QTableWidget,
    QTableWidgetItem,
    QHeaderView,
    QAbstractItemView,
    QFrame,
    QMessageBox
)


class PayrollPage(QWidget):

    def __init__(self, session):
        super().__init__()

        self.session = session

        layout = QVBoxLayout(self)
        layout.setSpacing(18)

        title = QLabel("Monthly Payroll")
        title.setObjectName("pageTitle")

        layout.addWidget(title)

        layout.addWidget(
            QLabel("Scheduled hours and estimated base pay")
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

        generate = QPushButton("Generate Report")
        generate.clicked.connect(self.refresh)

        filters.addWidget(QLabel("Year"))
        filters.addWidget(self.year)
        filters.addWidget(QLabel("Month"))
        filters.addWidget(self.month)
        filters.addWidget(generate)

        layout.addLayout(filters)

        cards = QGridLayout()

        employee_card, self.employee_count = (
            self.create_card("Employees")
        )

        hours_card, self.total_hours = (
            self.create_card("Total Scheduled Hours")
        )

        pay_card, self.total_pay = (
            self.create_card("Estimated Payroll")
        )

        cards.addWidget(employee_card, 0, 0)
        cards.addWidget(hours_card, 0, 1)
        cards.addWidget(pay_card, 0, 2)

        layout.addLayout(cards)

        self.table = QTableWidget()

        self.table.setColumnCount(5)

        self.table.setHorizontalHeaderLabels([
            "Employee Code",
            "Employee Name",
            "Shifts",
            "Scheduled Hours",
            "Estimated Base Pay"
        ])

        self.table.setEditTriggers(
            QAbstractItemView.EditTrigger.NoEditTriggers
        )

        self.table.setSelectionBehavior(
            QAbstractItemView.SelectionBehavior.SelectRows
        )

        self.table.horizontalHeader().setSectionResizeMode(
            QHeaderView.ResizeMode.Stretch
        )

        self.table.verticalHeader().setVisible(False)

        layout.addWidget(self.table, 1)

        self.summary = QLabel()
        layout.addWidget(self.summary)

        notice = QLabel(
            "Estimated base pay only. "
            "Overtime, deductions, taxes and actual "
            "attendance are not included."
        )

        notice.setWordWrap(True)

        notice.setStyleSheet("color: #94a3b8;")

        layout.addWidget(notice)

        self.refresh()

    @staticmethod
    def create_card(title):
        card = QFrame()
        card.setObjectName("statCard")

        layout = QVBoxLayout(card)
        layout.setContentsMargins(
            20, 20, 20, 20
        )

        caption = QLabel(title)
        caption.setObjectName("statCaption")

        value = QLabel("0")
        value.setObjectName("statValue")

        layout.addWidget(caption)
        layout.addWidget(value)

        return card, value

    def refresh(self):
        year = self.year.value()
        month = self.month.currentData()

        try:
            payroll = self.session.monthly_payroll(
                year, month
            )

            employees = self.session.list_employees()

        except (
            ValueError,
            PermissionError,
            sqlite3.Error
        ) as error:
            QMessageBox.warning(
                self,
                "Payroll Error",
                str(error)
            )
            return

        employee_names = {
            employee.employee_code: employee.name
            for employee in employees
        }

        self.table.setRowCount(len(payroll))

        for row, record in enumerate(payroll):

            values = [
                record.employee_code,

                employee_names.get(
                    record.employee_code,
                    "Unknown"
                ),

                str(record.shift_count),

                f"{record.total_hours:,.2f}",

                f"₪{record.total_pay_agorot / 100:,.2f}"
            ]

            for column, value in enumerate(values):
                self.table.setItem(
                    row,
                    column,
                    QTableWidgetItem(value)
                )

        total_minutes = sum(
            record.total_minutes
            for record in payroll
        )

        total_pay = sum(
            record.total_pay_agorot
            for record in payroll
        )

        total_shifts = sum(
            record.shift_count
            for record in payroll
        )

        self.employee_count.setText(
            str(len(payroll))
        )

        self.total_hours.setText(
            f"{total_minutes / 60:,.2f}"
        )

        self.total_pay.setText(
            f"₪{total_pay / 100:,.2f}"
        )

        self.summary.setText(
            f"Report: {month_name[month]} {year}"
            f"  |  Scheduled shifts: {total_shifts}"
        )
