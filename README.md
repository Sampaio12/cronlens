# CronLens

**Explain, validate, lint and schedule cron expressions — with zero dependencies.**

![CronLens real terminal output](assets/banner.svg)

Everyone who operates servers has stared at a crontab line like `*/15 2-4 * * 1,5`
and wondered: *when does this actually run — and does it even run at all?*
CronLens answers that in plain language (English or Portuguese), computes the
next run times exactly, and lints expressions that are syntactically valid but
silently wrong — February 31, the classic day-of-month/day-of-week OR trap,
jobs that fire every minute by accident.

Pure Python 3.10+ standard library. No dependencies, no network, no telemetry.

## What it does

| Command | Purpose |
|---|---|
| `cronlens explain "<expr>"` | One-sentence explanation (`--lang en\|pt`, `--json`) |
| `cronlens next "<expr>"` | Next run times (`--from ISO8601`, `--count N`, `--json`) |
| `cronlens lint "<expr>"` | Warn about valid-but-suspicious expressions |
| `cronlens validate "<expr>"` | CI-friendly check: exit 0 valid, 1 invalid, 2 usage error |
| `cronlens check <file>` | Validate every expression in a crontab-style file |

Also a library: `parse`, `CronSchedule`, `explain`, `lint` (see
`examples/library_usage.py`).

## Install

```bash
pip install cronlens          # after publication to PyPI
# or straight from this repository:
git clone https://github.com/Sampaio12/cronlens.git
cd cronlens
pip install -e .
python -m unittest discover -s tests   # 54 tests
```

No install at all (library use from the repo root): `PYTHONPATH=. python3 -m cronlens ...`

## Usage — real output

```console
$ cronlens explain "30 9 * * MON-FRI"
At 9:30, on Monday-Friday.

$ cronlens explain "30 9 * * MON-FRI" --lang pt
Às 9:30, em segunda-feira-sexta-feira.

$ cronlens next "0 0 29 2 *" --from 2025-03-01T00:00 --count 2
1. 2028-02-29 00:00:00
2. 2032-02-29 00:00:00

$ cronlens lint "0 0 31 2 *"
[WARNING] NEVER_RUNS: This expression can never run: none of the selected
day-of-month values exist in the selected months (February 31).

$ cronlens check examples/crontab.txt
line 4: OK  0 9 * * MON-FRI
line 5: OK (1 lint warning(s))  */15 * * * *
line 6: OK  0 0 29 2 *
line 7: OK  0 3 * * SUN
line 8: OK (1 lint warning(s))  0 0 31 2 *
line 9: INVALID  99 * * * *  -> minute: value 99 out of range 0-59
5/6 expressions valid.        (exit code 1)
```

Full captured session: [`docs/demo-output.txt`](docs/demo-output.txt).

## Supported syntax

Standard 5 fields (`minute hour day-of-month month day-of-week`) with `*`,
lists (`1,15`), ranges (`MON-FRI`, `9-17`), steps (`*/15`, `2-10/3`, `5/20`),
month/weekday names (case-insensitive), Sunday as `0` or `7`, `?` as `*`,
and the aliases `@yearly @annually @monthly @weekly @midnight @daily @hourly`
plus `@reboot` (parses and explains; scheduling it raises a clear error).

**Semantics that matter:** when *both* day-of-month and day-of-week are
restricted, CronLens follows classic Vixie cron — the job runs when **either**
matches. The linter flags this (`DOM_DOW_OR`) because it surprises most authors.

## Lint rules

| Code | Severity | Meaning |
|---|---|---|
| `NEVER_RUNS` | warning | Selected days exist in none of the selected months (e.g. Feb 31) |
| `IMPOSSIBLE_DAY` | warning | Some selected dates never occur and are silently skipped |
| `DOM_DOW_OR` | warning | dom + dow both restricted → OR semantics |
| `EVERY_MINUTE` | warning | `* * * * *` — 1,440 runs/day |
| `HIGH_FREQUENCY` | warning | > 500 runs in the reference week (2026-01-05 → 2026-01-12) |
| `WEEKEND_ONLY` | info | Runs only on Saturday/Sunday |
| `REBOOT` | info | `@reboot` has no calendar schedule |

## Architecture

```
cronlens/
  parser.py    grammar → CronExpression (value sets per field)
  schedule.py  matches(), next_after() (deadline-bounded, month/day/hour skipping),
               next_runs(), runs_between()
  explain.py   plain-language rendering, EN + PT
  lint.py      the rules above, incl. a reference-week frequency probe
  cli.py       argparse front-end, exit codes 0/1/2, --json output
  errors.py    CronError / FieldError
tests/         54 unittest tests (parser, schedule, explain, lint, CLI, regression)
examples/      library_usage.py, crontab.txt (with two planted problems)
docs/          ARCHITECTURE.md, demo-output.txt
```

Design notes and known limits are in [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md);
the full test matrix is in [`TESTES.md`](TESTES.md).

## Known limitations (declared, not hidden)

- Naive datetimes are treated as wall-clock; DST transitions are the caller's
  timezone policy (tz-aware datetimes keep their tzinfo, offsets are not
  re-normalised across DST).
- No seconds field, no `L`/`W`/`#` Quartz extensions — standard crontab only.
- `next_after` searches at most 10 years ahead; expressions that can never
  fire raise `CronError` instead of looping forever.

## Why this exists / who it is for

DevOps engineers, SREs, backend developers and students who write or review
crontabs, CI schedules and backup jobs — anyone who has ever shipped a job
that never ran, or ran 1,440 times a day. CronLens is the pre-flight check
before the crontab goes live.

## Contributing

See [`CONTRIBUTING.md`](CONTRIBUTING.md). Security reports: [`SECURITY.md`](SECURITY.md).

## License

MIT — © 2026 Marcelo Sampaio. See [`LICENSE`](LICENSE).
