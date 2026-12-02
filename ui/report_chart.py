from PySide6.QtCore import Qt

from PySide6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QLabel,
    QProgressBar,
    QScrollArea
)


class ProductSalesChart(QScrollArea):

    def __init__(self):
        super().__init__()

        self.setWidgetResizable(True)

        container = QWidget()

        self.chart_layout = QVBoxLayout(container)

        self.chart_layout.setContentsMargins(
            20, 20, 20, 20
        )

        self.chart_layout.setSpacing(15)

        self.setWidget(container)

    def clear_chart(self):
        while self.chart_layout.count():

            item = self.chart_layout.takeAt(0)

            if item.widget():
                item.widget().deleteLater()

    def set_products(self, products):
        self.clear_chart()

        title = QLabel("Best-selling Products")

        title.setStyleSheet(
            "font-size: 20px; font-weight: bold;"
        )

        self.chart_layout.addWidget(title)

        if not products:

            self.chart_layout.addWidget(
                QLabel(
                    "No product sales in this period."
                )
            )

            self.chart_layout.addStretch()

            return

        maximum = max(
            1,
            max(
                product.units_sold
                for product in products
            )
        )

        for product in products:

            label = QLabel(
                f"{product.name} ({product.sku})"
            )

            label.setTextFormat(
                Qt.TextFormat.PlainText
            )

            self.chart_layout.addWidget(label)

            bar = QProgressBar()

            bar.setRange(0, 1000)

            bar.setValue(
                product.units_sold * 1000 // maximum
            )

            bar.setFormat(
                f"{product.units_sold:,} units"
            )

            bar.setMinimumHeight(28)

            self.chart_layout.addWidget(bar)

        self.chart_layout.addStretch()
