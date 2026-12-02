from dataclasses import dataclass


@dataclass(frozen=True)
class PerformanceMetric:
    metric: str
    actual_value: int | None
    target_value: int | None

    @property
    def achievement_percentage(self) -> float | None:
        if (
            self.actual_value is None
            or self.target_value is None
            or self.target_value <= 0
        ):
            return None

        return (
            self.actual_value / self.target_value
        ) * 100

    @property
    def achieved(self) -> bool:
        if self.achievement_percentage is None:
            return False

        return self.actual_value >= self.target_value
