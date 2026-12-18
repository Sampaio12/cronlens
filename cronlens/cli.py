"""Command-line interface: cronlens explain|next|lint|validate|check."""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime

from .errors import CronError
from .explain import explain
from .lint import lint
from .parser import parse
from .schedule import CronSchedule

EXIT_OK, EXIT_INVALID, EXIT_USAGE = 0, 1, 2


def _parse_from(text: str | None) -> datetime:
    if text is None:
        return datetime.now().replace(second=0, microsecond=0)
    cleaned = text.strip().replace("Z", "+00:00")
    try:
        moment = datetime.fromisoformat(cleaned)
    except ValueError:
        raise CronError(f"invalid --from datetime {text!r}; use ISO 8601, "
                        "e.g. 2026-01-05T09:00")
    return moment


def _emit(data, as_json: bool, text: str) -> None:
    print(json.dumps(data, indent=2, ensure_ascii=False) if as_json else text)


def cmd_explain(args) -> int:
    expr = parse(args.expression)
    sentence = explain(expr, lang=args.lang)
    _emit({"expression": args.expression, "explanation": sentence,
           "lang": args.lang}, args.json, sentence)
    return EXIT_OK


def cmd_next(args) -> int:
    schedule = CronSchedule(args.expression)
    start = _parse_from(args.from_time)
    runs = schedule.next_runs(start, args.count)
    iso = [r.isoformat(sep=" ") for r in runs]
    text = "\n".join(f"{i + 1}. {stamp}" for i, stamp in enumerate(iso))
    _emit({"expression": args.expression, "from": start.isoformat(sep=" "),
           "next": iso}, args.json, text)
    return EXIT_OK


def cmd_lint(args) -> int:
    expr = parse(args.expression)
    warnings = lint(expr)
    data = [{"code": w.code, "severity": w.severity, "message": w.message}
            for w in warnings]
    if args.json:
        _emit(data, True, "")
    elif warnings:
        for w in warnings:
            print(f"[{w.severity.upper()}] {w.code}: {w.message}")
    else:
        print("No lint warnings.")
    return EXIT_OK


def cmd_validate(args) -> int:
    parse(args.expression)
    _emit({"expression": args.expression, "valid": True}, args.json, "Valid.")
    return EXIT_OK


def cmd_check(args) -> int:
    failures = 0
    total = 0
    with open(args.file, encoding="utf-8") as handle:
        lines = handle.readlines()
    for lineno, line in enumerate(lines, 1):
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        total += 1
        expression = stripped.split("#", 1)[0].strip()
        try:
            expr = parse(expression)
            warnings = lint(expr)
            status = "OK" + (f" ({len(warnings)} lint warning(s))" if warnings else "")
            print(f"line {lineno}: {status}  {expression}")
        except CronError as exc:
            failures += 1
            print(f"line {lineno}: INVALID  {expression}  -> {exc}")
    print(f"{total - failures}/{total} expressions valid.")
    return EXIT_INVALID if failures else EXIT_OK


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="cronlens",
        description="Explain, validate, lint and schedule cron expressions.")
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("explain", help="explain an expression in plain language")
    p.add_argument("expression")
    p.add_argument("--lang", choices=["en", "pt"], default="en")
    p.add_argument("--json", action="store_true")
    p.set_defaults(func=cmd_explain)

    p = sub.add_parser("next", help="list the next run times")
    p.add_argument("expression")
    p.add_argument("--from", dest="from_time", default=None,
                   help="ISO 8601 start (default: now)")
    p.add_argument("--count", type=int, default=5)
    p.add_argument("--json", action="store_true")
    p.set_defaults(func=cmd_next)

    p = sub.add_parser("lint", help="warn about valid-but-suspicious expressions")
    p.add_argument("expression")
    p.add_argument("--json", action="store_true")
    p.set_defaults(func=cmd_lint)

    p = sub.add_parser("validate", help="exit 0 if the expression is valid")
    p.add_argument("expression")
    p.add_argument("--json", action="store_true")
    p.set_defaults(func=cmd_validate)

    p = sub.add_parser("check", help="validate every expression in a file")
    p.add_argument("file")
    p.set_defaults(func=cmd_check)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        return args.func(args)
    except CronError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return EXIT_INVALID
    except FileNotFoundError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return EXIT_USAGE


if __name__ == "__main__":
    raise SystemExit(main())
