from dataclasses import dataclass


@dataclass(frozen=True)
class DailyReport:
    date: str
    store_revenue_agorot: int = 0
    fuel_revenue_agorot: int = 0
    fuel_volume_ml: int = 0
    store_transactions: int = 0
    fuel_transactions: int = 0
    purchase_cost_agorot: int = 0

    @property
    def total_revenue_agorot(self) -> int:
        return (
            self.store_revenue_agorot
            + self.fuel_revenue_agorot
        )


@dataclass(frozen=True)
class ProductSales:
    sku: str
    name: str
    units_sold: int
    revenue_agorot: int


@dataclass(frozen=True)
class ReportSummary:
    start_date: str
    end_date: str
    daily_reports: tuple[DailyReport, ...]
    top_products: tuple[ProductSales, ...]

    @property
    def store_revenue_agorot(self):
        return sum(
            day.store_revenue_agorot
            for day in self.daily_reports
        )

    @property
    def fuel_revenue_agorot(self):
        return sum(
            day.fuel_revenue_agorot
            for day in self.daily_reports
        )

    @property
    def total_revenue_agorot(self):
        return (
            self.store_revenue_agorot
            + self.fuel_revenue_agorot
        )

    @property
    def fuel_volume_ml(self):
        return sum(
            day.fuel_volume_ml
            for day in self.daily_reports
        )

    @property
    def fuel_liters(self):
        return self.fuel_volume_ml / 1000

    @property
    def store_transactions(self):
        return sum(
            day.store_transactions
            for day in self.daily_reports
        )

    @property
    def fuel_transactions(self):
        return sum(
            day.fuel_transactions
            for day in self.daily_reports
        )

    @property
    def purchase_cost_agorot(self):
        return sum(
            day.purchase_cost_agorot
            for day in self.daily_reports
        )
