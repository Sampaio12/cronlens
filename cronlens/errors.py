"""Error types for CronLens."""


class CronError(ValueError):
    """Raised when a cron expression is invalid or cannot be scheduled."""


class FieldError(CronError):
    """Raised when a single cron field is invalid."""

    def __init__(self, field: str, message: str) -> None:
        self.field = field
        super().__init__(f"{field}: {message}")
