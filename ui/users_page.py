import sqlite3

from PySide6.QtGui import QColor

from PySide6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QFormLayout,
    QLabel,
    QPushButton,
    QLineEdit,
    QComboBox,
    QTableWidget,
    QTableWidgetItem,
    QHeaderView,
    QAbstractItemView,
    QDialog,
    QDialogButtonBox,
    QMessageBox
)


class UserDialog(QDialog):

    def __init__(self, parent=None):
        super().__init__(parent)

        self.setWindowTitle("Create User")
        self.setMinimumWidth(420)

        layout = QFormLayout(self)

        self.username = QLineEdit()
        self.username.setMaxLength(50)

        self.password = QLineEdit()
        self.password.setMaxLength(128)
        self.password.setEchoMode(
            QLineEdit.EchoMode.Password
        )

        self.confirm_password = QLineEdit()
        self.confirm_password.setMaxLength(128)
        self.confirm_password.setEchoMode(
            QLineEdit.EchoMode.Password
        )

        self.role = QComboBox()

        self.role.addItems([
            "Cashier",
            "Manager",
            "Admin"
        ])

        layout.addRow("Username", self.username)
        layout.addRow("Password", self.password)

        layout.addRow(
            "Confirm Password",
            self.confirm_password
        )

        layout.addRow("Role", self.role)

        notice = QLabel(
            "Password must contain at least "
            "15 characters."
        )

        notice.setWordWrap(True)

        layout.addRow(notice)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok
            | QDialogButtonBox.StandardButton.Cancel
        )

        buttons.accepted.connect(self.validate)
        buttons.rejected.connect(self.reject)

        layout.addRow(buttons)

    def validate(self):
        if not self.username.text().strip():
            QMessageBox.warning(
                self,
                "Invalid Username",
                "Username is required."
            )
            return

        if len(self.password.text()) < 15:
            QMessageBox.warning(
                self,
                "Invalid Password",
                "Password must contain at least "
                "15 characters."
            )
            return

        if (
            self.password.text()
            != self.confirm_password.text()
        ):
            QMessageBox.warning(
                self,
                "Password Error",
                "Passwords do not match."
            )
            return

        self.accept()

    def get_data(self):
        return (
            self.username.text(),
            self.password.text(),
            self.role.currentText()
        )


class UsersPage(QWidget):

    def __init__(self, session):
        super().__init__()

        self.session = session
        self.users = {}

        layout = QVBoxLayout(self)
        layout.setSpacing(15)

        title = QLabel("User Management")
        title.setObjectName("pageTitle")

        layout.addWidget(title)

        layout.addWidget(
            QLabel("Manage accounts and access permissions")
        )

        self.summary = QLabel()
        layout.addWidget(self.summary)

        actions = QHBoxLayout()

        create_button = QPushButton("Create User")

        create_button.clicked.connect(
            lambda: self.execute(self.create_user)
        )

        status_button = QPushButton("Change Status")

        status_button.clicked.connect(
            lambda: self.execute(self.change_status)
        )

        refresh_button = QPushButton("Refresh")

        refresh_button.clicked.connect(
            lambda: self.execute(self.refresh)
        )

        actions.addWidget(create_button)
        actions.addWidget(status_button)
        actions.addWidget(refresh_button)

        layout.addLayout(actions)

        self.table = QTableWidget()

        self.table.setColumnCount(4)

        self.table.setHorizontalHeaderLabels([
            "User ID",
            "Username",
            "Role",
            "Status"
        ])

        self.table.setEditTriggers(
            QAbstractItemView.EditTrigger.NoEditTriggers
        )

        self.table.setSelectionBehavior(
            QAbstractItemView.SelectionBehavior.SelectRows
        )

        self.table.setSelectionMode(
            QAbstractItemView.SelectionMode.SingleSelection
        )

        self.table.horizontalHeader().setSectionResizeMode(
            QHeaderView.ResizeMode.Stretch
        )

        self.table.verticalHeader().setVisible(False)

        layout.addWidget(self.table, 1)

        notice = QLabel(
            "Admin: Full system access\n"
            "Manager: Station management and reports\n"
            "Cashier: Inventory viewing and sales"
        )

        notice.setStyleSheet("color: #94a3b8;")
        notice.setWordWrap(True)

        layout.addWidget(notice)

        self.refresh()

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
                self,
                "Operation Failed",
                message
            )

    def refresh(self):
        users = self.session.list_users()

        self.users = {
            user.user_id: user
            for user in users
        }

        active = sum(
            user.active for user in users
        )

        disabled = len(users) - active

        self.summary.setText(
            f"Total Users: {len(users)}  |  "
            f"Active: {active}  |  "
            f"Disabled: {disabled}"
        )

        self.table.clearSelection()
        self.table.setRowCount(len(users))

        for row, user in enumerate(users):

            values = [
                user.user_id,
                user.username,
                user.role,
                "Active" if user.active
                else "Disabled"
            ]

            for column, value in enumerate(values):

                item = QTableWidgetItem(str(value))

                if column == 3:
                    color = (
                        "#86efac"
                        if user.active
                        else "#f87171"
                    )

                    item.setForeground(
                        QColor(color)
                    )

                self.table.setItem(
                    row, column, item
                )

    def create_user(self):
        dialog = UserDialog(self)

        try:
            if dialog.exec() != QDialog.DialogCode.Accepted:
                return

            self.session.create_user(
                *dialog.get_data()
            )

        finally:
            dialog.password.clear()
            dialog.confirm_password.clear()
            dialog.deleteLater()

        self.refresh()

        QMessageBox.information(
            self,
            "User Created",
            "User account created successfully."
        )

    def change_status(self):
        rows = self.table.selectionModel().selectedRows()

        if not rows:
            QMessageBox.warning(
                self,
                "Selection Required",
                "Please select a user first."
            )
            return

        user_id = int(
            self.table.item(
                rows[0].row(), 0
            ).text()
        )

        user = self.users[user_id]

        new_status = not user.active

        action = (
            "Activate" if new_status
            else "Disable"
        )

        answer = QMessageBox.question(
            self,
            "Change User Status",
            f"{action} account '{user.username}'?"
        )

        if answer != QMessageBox.StandardButton.Yes:
            return

        self.session.set_user_active(
            user_id,
            new_status
        )

        self.refresh()
