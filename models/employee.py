from dataclasses import dataclass


@dataclass
class Employee:
    employee_code: str
    name: str
    role: str
    hourly_rate_agorot: int
    active: bool = True

    def __post_init__(self):
        for field in ("employee_code", "name", "role"):
            value = getattr(self, field)

            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{field} cannot be empty")

            setattr(self, field, value.strip())

        if (
            type(self.hourly_rate_agorot) is not int
            or not 0 <= self.hourly_rate_agorot <= 2**63 - 1
        ):
            raise ValueError("Invalid hourly rate")

        if type(self.active) is not bool:
            raise ValueError("Invalid employee status")
