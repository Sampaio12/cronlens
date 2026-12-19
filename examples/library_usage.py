"""CronLens as a library: parse, explain, lint and schedule.

Run:  python examples/library_usage.py
"""

from datetime import datetime

from cronlens import CronSchedule, explain, lint, parse

expression = "30 9 * * MON-FRI"
parsed = parse(expression)

print("Expression :", expression)
print("Explanation:", explain(parsed))
print("Explanation (pt):", explain(parsed, lang="pt"))

schedule = CronSchedule(parsed)
print("Next 3 runs from 2026-01-05 08:00:")
for run in schedule.next_runs(datetime(2026, 1, 5, 8, 0), 3):
    print("  -", run.isoformat(sep=" "))

print("Lint for '0 0 31 2 *':")
for warning in lint(parse("0 0 31 2 *")):
    print(f"  [{warning.severity}] {warning.code}: {warning.message}")
