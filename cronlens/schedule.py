"""Scheduling: does a datetime match, and when does the expression fire next?

Day-of-month / day-of-week semantics follow classic Vixie cron: when BOTH
fields are restricted, a day matches if EITHER matches; otherwise both
conditions must hold (an unrestricted field always matches).
"""

from __future__ import annotations

from datetime import datetime, timedelta

from .errors import CronError
from .parser import CronExpression, parse

# The next-run search is bounded by a 10-year wall-clock deadline: the
# longest possible gap for a valid 5-field expression is Feb 29 across a
# non-leap century year (8 years, e.g. 2096 -> 2104).


class CronSchedule:
    """A parsed cron expression that can test and generate run times."""

    def __init__(self, expression: str | CronExpression) -> None:
        self.expr = parse(expression) if isinstance(expression, str) else expression

    def __repr__(self) -> str:  # pragma: no cover - cosmetic
        return f"CronSchedule({self.expr.raw!r})"

    def _require_schedulable(self) -> None:
        if self.expr.reboot:
            raise CronError("@reboot has no calendar schedule; it runs at daemon startup")

    def matches(self, moment: datetime) -> bool:
        """True when *moment* (minute precision) matches the expression."""
        self._require_schedulable()
        e = self.expr
        if moment.minute not in e.minutes or moment.hour not in e.hours:
            return False
        if moment.month not in e.months:
            return False
        dom_hit = moment.day in e.days_of_month
        cron_dow = (moment.weekday() + 1) % 7  # Python Mon=0 -> cron Sun=0
        dow_hit = cron_dow in e.days_of_week
        if e.dom_restricted and e.dow_restricted:
            return dom_hit or dow_hit
        return dom_hit and dow_hit

    def next_after(self, moment: datetime, *, inclusive: bool = False) -> datetime:
        """The first run time strictly after *moment* (or at it, if inclusive).

        The result keeps the tzinfo of *moment* and always has second=0.
        Raises CronError when no run exists within the 10-year search bound.
        """
        self._require_schedulable()
        # Search bound: a wall-clock deadline, not an iteration count —
        # the month/day/hour jumps below would otherwise run past year 9999.
        deadline = _search_deadline(moment)
        # Fast path skipping: walk minute by minute but jump whole months,
        # days and hours that cannot match. Correctness is decided by matches().
        # All arithmetic is guarded: near the top of the representable range
        # (year 9999) the jumps raise OverflowError/ValueError, which must
        # surface as CronError, never as a raw datetime exception.
        try:
            candidate = moment.replace(second=0, microsecond=0)
            if not inclusive or moment.second or moment.microsecond:
                candidate += timedelta(minutes=1)
            while candidate <= deadline:
                if candidate.month not in self.expr.months:
                    candidate = _first_of_next_month(candidate)
                    continue
                if not self._day_matches(candidate):
                    candidate = (candidate + timedelta(days=1)).replace(hour=0, minute=0)
                    continue
                if candidate.hour not in self.expr.hours:
                    candidate = (candidate + timedelta(hours=1)).replace(minute=0)
                    continue
                if candidate.minute not in self.expr.minutes:
                    candidate += timedelta(minutes=1)
                    continue
                return candidate
        except (OverflowError, ValueError) as exc:
            raise CronError(
                "no run found before the maximum representable date "
                "(year 9999)") from exc
        raise CronError("no run found within 10 years; expression may never fire "
                        "(e.g. February 31)")

    def _day_matches(self, moment: datetime) -> bool:
        e = self.expr
        dom_hit = moment.day in e.days_of_month
        cron_dow = (moment.weekday() + 1) % 7
        dow_hit = cron_dow in e.days_of_week
        if e.dom_restricted and e.dow_restricted:
            return dom_hit or dow_hit
        return dom_hit and dow_hit

    def next_runs(self, moment: datetime, count: int) -> list[datetime]:
        """The next *count* run times after *moment*."""
        if count < 1:
            raise CronError("count must be >= 1")
        runs = []
        cursor = moment
        for _ in range(count):
            cursor = self.next_after(cursor)
            runs.append(cursor)
        return runs

    def runs_between(self, start: datetime, end: datetime) -> list[datetime]:
        """All run times in (start, end]."""
        if end <= start:
            raise CronError("end must be after start")
        runs = []
        cursor = start
        while True:
            try:
                nxt = self.next_after(cursor)
            except CronError:
                break
            if nxt > end:
                break
            runs.append(nxt)
            cursor = nxt
        return runs


def _search_deadline(moment: datetime) -> datetime:
    """The 10-year search bound for *moment*, clamped to what datetime can
    represent: Feb 29 + 10 years lands on Feb 28 when the target year is
    not a leap year, and a moment within 10 years of year 9999 clamps to
    datetime.max (keeping *moment*'s tzinfo)."""
    try:
        return moment.replace(year=moment.year + 10)
    except ValueError:
        pass
    try:
        return moment.replace(year=moment.year + 10, day=28)
    except ValueError:  # year + 10 is itself out of range
        return datetime.max.replace(tzinfo=moment.tzinfo)


def _first_of_next_month(moment: datetime) -> datetime:
    if moment.month == 12:
        return moment.replace(year=moment.year + 1, month=1, day=1, hour=0, minute=0)
    return moment.replace(month=moment.month + 1, day=1, hour=0, minute=0)
