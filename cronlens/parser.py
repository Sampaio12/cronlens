"""Parsing of standard 5-field cron expressions.

Grammar per field (comma-separated list of items)::

    item  := base ["/" step]
    base  := "*" | value | value "-" value
    value := integer in range | case-insensitive name (JAN-DEC, SUN-SAT)

Supported extras:
  * ``?`` as an alias for ``*`` in day-of-month / day-of-week.
  * Sunday as both ``0`` and ``7``.
  * Aliases: @yearly @annually @monthly @weekly @midnight @daily @hourly.
  * ``@reboot`` parses but raises CronError when scheduling is requested.
"""

from __future__ import annotations

from dataclasses import dataclass

from .errors import CronError, FieldError

MONTH_NAMES = {
    "JAN": 1, "FEB": 2, "MAR": 3, "APR": 4, "MAY": 5, "JUN": 6,
    "JUL": 7, "AUG": 8, "SEP": 9, "OCT": 10, "NOV": 11, "DEC": 12,
}
DOW_NAMES = {
    "SUN": 0, "MON": 1, "TUE": 2, "WED": 3, "THU": 4, "FRI": 5, "SAT": 6,
}

ALIASES = {
    "@yearly": "0 0 1 1 *",
    "@annually": "0 0 1 1 *",
    "@monthly": "0 0 1 * *",
    "@weekly": "0 0 * * 0",
    "@midnight": "0 0 * * *",
    "@daily": "0 0 * * *",
    "@hourly": "0 * * * *",
}

# (name, minimum, maximum, names-or-None)
FIELD_SPECS = [
    ("minute", 0, 59, None),
    ("hour", 0, 23, None),
    ("day-of-month", 1, 31, None),
    ("month", 1, 12, MONTH_NAMES),
    ("day-of-week", 0, 7, DOW_NAMES),
]


@dataclass(frozen=True)
class CronExpression:
    """A parsed cron expression: the raw text plus the value set per field."""

    raw: str
    fields: tuple[frozenset, ...]  # minute, hour, dom, month, dow (dow: 0=Sun..6=Sat)
    field_texts: tuple[str, ...]
    dom_restricted: bool
    dow_restricted: bool
    reboot: bool = False

    @property
    def minutes(self) -> frozenset:
        return self.fields[0]

    @property
    def hours(self) -> frozenset:
        return self.fields[1]

    @property
    def days_of_month(self) -> frozenset:
        return self.fields[2]

    @property
    def months(self) -> frozenset:
        return self.fields[3]

    @property
    def days_of_week(self) -> frozenset:
        return self.fields[4]


def _to_int(token: str, field: str, what: str = "value",
            allow_negative: bool = True) -> int:
    """Convert *token* to int, accepting ASCII digits only.

    ``str.isdigit()``/``int()`` also accept non-ASCII digits (e.g. '٣',
    '５'), which cron fields must reject, and ``int()`` raises a raw
    ValueError past the interpreter's digit limit for giant literals.
    Both cases surface here as FieldError.
    """
    body = token[1:] if allow_negative and token.startswith("-") else token
    if not body or not body.isascii() or not body.isdigit():
        raise FieldError(field, f"invalid {what} {token!r}")
    try:
        return int(token)
    except ValueError:
        raise FieldError(field, f"invalid {what} {token!r}") from None


def _parse_value(token: str, field: str, lo: int, hi: int, names) -> int:
    token = token.strip()
    if not token:
        raise FieldError(field, "empty value")
    if names and token.upper() in names:
        return names[token.upper()]
    value = _to_int(token, field)
    if value < lo or value > hi:
        raise FieldError(field, f"value {value} out of range {lo}-{hi}")
    return value


def _parse_item(item: str, field: str, lo: int, hi: int, names) -> set:
    if "/" in item:
        base, _, step_text = item.partition("/")
        step = _to_int(step_text, field, "step", allow_negative=False)
        if step < 1:
            raise FieldError(field, "step must be >= 1")
    else:
        base, step = item, 1

    if base in ("*", "?"):
        start, end = lo, hi
    elif "-" in base[1:] if len(base) > 1 else "-" in base:
        left, _, right = base.partition("-")
        start = _parse_value(left, field, lo, hi, names)
        end = _parse_value(right, field, lo, hi, names)
        if end < start:
            raise FieldError(field, f"range {start}-{end} is reversed")
    else:
        value = _parse_value(base, field, lo, hi, names)
        if "/" in item:  # "5/15" means from 5 to max, every 15 (Vixie cron)
            start, end = value, hi
        else:
            return {value}
    return set(range(start, end + 1, step))


def parse_field(text: str, field: str, lo: int, hi: int, names) -> frozenset:
    if text == "":
        raise FieldError(field, "empty field")
    values: set = set()
    for item in text.split(","):
        if item == "":
            raise FieldError(field, "empty list item (double comma?)")
        values |= _parse_item(item, field, lo, hi, names)
    if field == "day-of-week":
        values = {0 if v == 7 else v for v in values}
    return frozenset(values)


def parse(expression: str) -> CronExpression:
    """Parse *expression* into a CronExpression, raising CronError on error."""
    if not isinstance(expression, str):
        raise CronError("expression must be a string")
    text = expression.strip()
    if not text:
        raise CronError("empty expression")
    if text.startswith("@"):
        key = text.lower()
        if key == "@reboot":
            return CronExpression(
                raw=expression, fields=(frozenset(),) * 5,
                field_texts=("@reboot",), dom_restricted=False,
                dow_restricted=False, reboot=True,
            )
        if key not in ALIASES:
            raise CronError(f"unknown alias {text!r}; known: "
                            + ", ".join(sorted(ALIASES) + ["@reboot"]))
        text = ALIASES[key]
    parts = text.split()
    if len(parts) != 5:
        raise CronError(
            f"expected 5 fields (minute hour day-of-month month day-of-week), "
            f"got {len(parts)}"
        )
    fields = tuple(
        parse_field(part, name, lo, hi, names)
        for part, (name, lo, hi, names) in zip(parts, FIELD_SPECS)
    )
    return CronExpression(
        raw=expression,
        fields=fields,
        field_texts=tuple(parts),
        dom_restricted=parts[2] not in ("*", "?"),
        dow_restricted=parts[4] not in ("*", "?"),
    )
