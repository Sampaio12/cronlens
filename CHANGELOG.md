# Changelog

## 1.0.0 — 2026-12-18

- Parser for standard 5-field cron expressions: lists, ranges, steps,
  names, Sunday 0/7, `?`, aliases including `@reboot`.
- Scheduler with Vixie dom/dow OR semantics, leap-year correct,
  deadline-bounded next-run search (10 years).
- Plain-language explanations in English and Portuguese.
- Linter: NEVER_RUNS, IMPOSSIBLE_DAY, DOM_DOW_OR, EVERY_MINUTE,
  HIGH_FREQUENCY, WEEKEND_ONLY, REBOOT.
- CLI: explain / next / lint / validate / check, `--json`, exit codes 0/1/2.
- 54 automated tests; independent audit applied before release
  (see TESTES.md). The audit's two High findings (raw datetime
  exceptions escaping `next_after` near year 9999; non-ASCII digits
  and giant literals in the parser) were fixed and are covered by
  dedicated regression tests.
