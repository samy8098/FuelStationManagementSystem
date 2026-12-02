import sqlite3

from PySide6.QtWidgets import (
    QDialog,
    QVBoxLayout,
    QFormLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QMessageBox
)


class LoginDialog(QDialog):

    def __init__(self, auth, parent=None):
        super().__init__(parent)

        self.auth = auth
        self.token = None
        self.setup_mode = auth.needs_setup()

        self.setWindowTitle(
            "Fuel Station Management System"
        )

        self.setFixedWidth(420)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(30, 30, 30, 30)
        layout.setSpacing(18)

        title = QLabel("FUEL STATION")
        title.setObjectName("pageTitle")
        layout.addWidget(title)

        subtitle = QLabel(
            "Create your administrator account"
            if self.setup_mode
            else "Sign in to your account"
        )

        subtitle.setWordWrap(True)
        layout.addWidget(subtitle)

        form = QFormLayout()

        self.username = QLineEdit()
        self.username.setPlaceholderText("Username")
        self.username.setMaxLength(50)

        self.password = QLineEdit()
        self.password.setPlaceholderText("Password")
        self.password.setEchoMode(
            QLineEdit.EchoMode.Password
        )
        self.password.setMaxLength(128)

        form.addRow("Username", self.username)
        form.addRow("Password", self.password)

        self.confirm_password = QLineEdit()
        self.confirm_password.setEchoMode(
            QLineEdit.EchoMode.Password
        )
        self.confirm_password.setMaxLength(128)

        if self.setup_mode:
            form.addRow(
                "Confirm password",
                self.confirm_password
            )

            notice = QLabel(
                "Password must contain at least "
                "15 characters."
            )

            notice.setWordWrap(True)
            layout.addWidget(notice)

        layout.addLayout(form)

        self.submit_button = QPushButton(
            "Create Administrator"
            if self.setup_mode
            else "Sign In"
        )

        self.submit_button.setDefault(True)
        self.submit_button.clicked.connect(
            self.submit
        )

        layout.addWidget(self.submit_button)

        self.username.setFocus()

    def submit(self):
        username = self.username.text()
        password = self.password.text()

        try:
            if self.setup_mode:

                if password != self.confirm_password.text():
                    raise ValueError(
                        "Passwords do not match"
                    )

                self.auth.bootstrap_admin(
                    username, password
                )

                self.setup_mode = False

            self.token = self.auth.login(
                username, password
            )

        except (ValueError, PermissionError) as error:
            QMessageBox.warning(
                self, "Login Error", str(error)
            )
            return

        except sqlite3.Error:
            QMessageBox.critical(
                self,
                "Database Error",
                "Unable to access the database."
            )
            return

        self.password.clear()
        self.confirm_password.clear()

        self.accept()
