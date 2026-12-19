"""Lint rules: catch cron expressions that are valid but probably wrong."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

from .parser import CronExpression
from .schedule import CronSchedule

DAYS_IN_MONTH = {1: 31, 2: 29, 3: 31, 4: 30, 5: 31, 6: 30,
                 7: 31, 8: 31, 9: 30, 10: 31, 11: 30, 12: 31}
MONTH_EN = ["", "January", "February", "March", "April", "May", "June", "July",
            "August", "September", "October", "November", "December"]


@dataclass(frozen=True)
class LintWarning:
    code: str
    severity: str  # "warning" | "info"
    message: str


def lint(expr: CronExpression) -> list[LintWarning]:
    """Return lint warnings for a parsed expression (empty list = clean)."""
    warnings: list[LintWarning] = []
    if expr.reboot:
        warnings.append(LintWarning(
            "REBOOT", "info",
            "@reboot runs at daemon startup only; it has no calendar schedule."))
        return warnings

    if len(expr.minutes) == 60 and len(expr.hours) == 24:
        warnings.append(LintWarning(
            "EVERY_MINUTE", "warning",
            "Runs every minute of every day (1,440 runs/day). "
            "Confirm this load is intended."))

    # Days that can never occur in the selected months.
    if expr.dom_restricted:
        impossible = []
        for month in sorted(expr.months):
            for day in sorted(expr.days_of_month):
                if day > DAYS_IN_MONTH[month]:
                    impossible.append(f"{MONTH_EN[month]} {day}")
        if impossible:
            never_months = [m for m in sorted(expr.months)
                            if all(d > DAYS_IN_MONTH[m] for d in expr.days_of_month)]
            if len(never_months) == len(expr.months) and not expr.dow_restricted:
                warnings.append(LintWarning(
                    "NEVER_RUNS", "warning",
                    "This expression can never run: none of the selected "
                    "day-of-month values exist in the selected months ("
                    + ", ".join(impossible) + ")."))
            else:
                warnings.append(LintWarning(
                    "IMPOSSIBLE_DAY", "warning",
                    "These dates never occur and are silently skipped: "
                    + ", ".join(impossible) + "."))

    if expr.dom_restricted and expr.dow_restricted:
        warnings.append(LintWarning(
            "DOM_DOW_OR", "warning",
            "Both day-of-month and day-of-week are restricted: classic cron "
            "runs when EITHER matches, not both. This surprises most authors."))

    if expr.days_of_week == frozenset({0, 6}):
        warnings.append(LintWarning(
            "WEEKEND_ONLY", "info",
            "Runs only on weekends (Saturday and Sunday)."))

    # Frequency estimate over a fixed reference week (Mon 2026-01-05 00:00).
    schedule = CronSchedule(expr)
    reference = datetime(2026, 1, 5, 0, 0)
    try:
        week_runs = schedule.runs_between(reference, datetime(2026, 1, 12, 0, 0))
    except Exception:
        week_runs = []
    if len(week_runs) > 500 and not any(w.code == "EVERY_MINUTE" for w in warnings):
        warnings.append(LintWarning(
            "HIGH_FREQUENCY", "warning",
            f"High frequency: {len(week_runs)} runs in the reference week "
            "(2026-01-05 to 2026-01-12)."))
    return warnings
