# Contributing to CronLens

1. Fork, branch from `main`, keep changes focused.
2. Zero dependencies: standard library only — PRs adding a runtime
   dependency will be declined.
3. Add tests for every behaviour change; run
   `python -m unittest discover -s tests` and keep the suite green.
4. Update `TESTES.md` (test matrix) and `CHANGELOG.md` when behaviour changes.
5. Cron semantics follow classic Vixie cron; cite the behaviour you rely on.

Bug reports: include the expression, the command, the expected result and
the actual result.
