# CronLens — Architecture

## Pipeline

```
text ──► parser.parse() ──► CronExpression ──► schedule.CronSchedule ──► datetimes
                                  │
                                  ├──► explain.explain() ──► sentence (en/pt)
                                  └──► lint.lint() ──► [LintWarning]
cli.py wires all of it to argparse subcommands with exit codes 0/1/2.
```

## Parser (`parser.py`)

Each of the 5 fields is parsed independently against its spec
(name, min, max, optional name table). A field is a comma list of items;
an item is a base (`*`, value, or `lo-hi` range) with an optional `/step`.
`value/step` follows Vixie cron: it means `value-max/step`. Day-of-week
value 7 is normalised to 0 (Sunday). All failures raise `FieldError`
(a `CronError`) naming the field and the reason — the CLI prints it and
exits 1, so CI logs say exactly what is wrong.

## Scheduler (`schedule.py`)

`matches()` implements Vixie dom/dow semantics: if both day fields are
restricted, a day matches when either does; otherwise both must match
(an unrestricted field contains every value, so it always matches).

`next_after()` walks forward with skipping: whole months, days and hours
that cannot match are jumped over, minutes are stepped. The search is
bounded by a **wall-clock deadline 10 years ahead** (not an iteration
count — an earlier iteration-count version could run past year 9999 when
jumps were large; the regression is covered by the test suite and the
NEVER_RUNS path). The longest real gap for a valid expression is a
Feb 29 across a non-leap century year (2096 → 2104, 8 years), so a
10-year bound never rejects a schedulable expression.

## Explainer (`explain.py`)

Renders the value sets back into compact text: consecutive values collapse
into ranges, month/weekday values use names, and the classic fixed-time
case renders as `HH:MM`. Restricted dom+dow appends an explicit note
about OR semantics. Languages: `en`, `pt`.

## Linter (`lint.py`)

Static rules (impossible days per month, dom/dow OR, every-minute,
weekend-only) plus one dynamic rule: HIGH_FREQUENCY counts the runs in a
fixed reference week (Mon 2026-01-05 → Mon 2026-01-12) with the real
scheduler, so the estimate can never drift from scheduling behaviour.

## Error model

- `CronError` — invalid expression, unschedulable request, bad CLI input.
- Exit codes: `0` ok, `1` invalid/no-run (CronError), `2` usage problems
  (missing file). argparse itself also exits 2 on bad flags.

## Non-goals

Quartz extensions (`L`, `W`, `#`, seconds), cron daemons, job execution,
network access. CronLens inspects expressions; it never runs jobs.
