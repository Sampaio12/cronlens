import io
import json
import unittest
from contextlib import redirect_stderr, redirect_stdout
from datetime import datetime, timezone

from cronlens import CronError, CronSchedule, FieldError, explain, lint, parse
from cronlens.cli import main


class TestParse(unittest.TestCase):
    def test_star_fields(self):
        e = parse("* * * * *")
        self.assertEqual(len(e.minutes), 60)
        self.assertEqual(len(e.days_of_week), 7)
        self.assertFalse(e.dom_restricted)
        self.assertFalse(e.dow_restricted)

    def test_list_range_step(self):
        e = parse("0,15,30-45/5 * * * *")
        self.assertEqual(e.minutes, frozenset({0, 15, 30, 35, 40, 45}))

    def test_step_from_value(self):
        e = parse("5/20 * * * *")
        self.assertEqual(e.minutes, frozenset({5, 25, 45}))

    def test_names_case_insensitive(self):
        e = parse("0 9 * jan Mon")
        self.assertEqual(e.months, frozenset({1}))
        self.assertEqual(e.days_of_week, frozenset({1}))

    def test_sunday_zero_and_seven(self):
        self.assertEqual(parse("0 0 * * 0").days_of_week, frozenset({0}))
        self.assertEqual(parse("0 0 * * 7").days_of_week, frozenset({0}))
        self.assertEqual(parse("0 0 * * SUN").days_of_week, frozenset({0}))

    def test_aliases(self):
        self.assertEqual(parse("@daily").field_texts, parse("0 0 * * *").field_texts)
        self.assertEqual(parse("@hourly").minutes, frozenset({0}))
        self.assertEqual(parse("@weekly").days_of_week, frozenset({0}))

    def test_reboot_flag(self):
        self.assertTrue(parse("@reboot").reboot)

    def test_question_mark(self):
        e = parse("0 0 ? * MON")
        self.assertFalse(e.dom_restricted)
        self.assertTrue(e.dow_restricted)

    def test_invalid_field_count(self):
        with self.assertRaises(CronError):
            parse("* * * *")
        with self.assertRaises(CronError):
            parse("* * * * * *")

    def test_invalid_range_values(self):
        for bad in ("60 * * * *", "* 24 * * *", "* * 0 * *", "* * * 13 *",
                    "* * * * 8", "*/0 * * * *", "10-5 * * * *"):
            with self.assertRaises(CronError, msg=bad):
                parse(bad)

    def test_invalid_tokens(self):
        for bad in ("", "   ", "abc * * * *", "1,,2 * * * *", "@sometimes",
                    "5/abc * * * *", "* * * FOO *"):
            with self.assertRaises(CronError, msg=repr(bad)):
                parse(bad)

    def test_non_string(self):
        with self.assertRaises(CronError):
            parse(None)


class TestSchedule(unittest.TestCase):
    def test_matches_simple(self):
        s = CronSchedule("30 9 * * MON-FRI")
        self.assertTrue(s.matches(datetime(2026, 1, 5, 9, 30)))   # Monday
        self.assertFalse(s.matches(datetime(2026, 1, 3, 9, 30)))  # Saturday
        self.assertFalse(s.matches(datetime(2026, 1, 5, 9, 31)))

    def test_dom_dow_or_semantics(self):
        s = CronSchedule("0 0 13 * FRI")
        self.assertTrue(s.matches(datetime(2026, 2, 13, 0, 0)))   # Friday 13th
        self.assertTrue(s.matches(datetime(2026, 3, 13, 0, 0)))   # 13th, Friday
        self.assertTrue(s.matches(datetime(2026, 2, 20, 0, 0)))   # Friday, not 13th
        self.assertFalse(s.matches(datetime(2026, 2, 14, 0, 0)))  # neither

    def test_next_after_strict(self):
        s = CronSchedule("0 9 * * *")
        self.assertEqual(s.next_after(datetime(2026, 1, 5, 9, 0)),
                         datetime(2026, 1, 6, 9, 0))
        self.assertEqual(s.next_after(datetime(2026, 1, 5, 8, 59)),
                         datetime(2026, 1, 5, 9, 0))

    def test_next_after_inclusive(self):
        s = CronSchedule("0 9 * * *")
        self.assertEqual(s.next_after(datetime(2026, 1, 5, 9, 0), inclusive=True),
                         datetime(2026, 1, 5, 9, 0))
        self.assertEqual(s.next_after(datetime(2026, 1, 5, 9, 0, 30), inclusive=True),
                         datetime(2026, 1, 6, 9, 0))

    def test_next_leap_day(self):
        s = CronSchedule("0 0 29 2 *")
        self.assertEqual(s.next_after(datetime(2025, 3, 1)),
                         datetime(2028, 2, 29, 0, 0))

    def test_next_month_boundary(self):
        s = CronSchedule("15 3 1 * *")
        self.assertEqual(s.next_after(datetime(2026, 1, 31, 23, 59)),
                         datetime(2026, 2, 1, 3, 15))

    def test_never_runs_raises(self):
        s = CronSchedule("0 0 31 2 *")
        with self.assertRaises(CronError):
            s.next_after(datetime(2026, 1, 1))

    def test_next_runs_count_and_order(self):
        s = CronSchedule("*/30 * * * *")
        runs = s.next_runs(datetime(2026, 1, 5, 0, 0), 3)
        self.assertEqual(runs, [datetime(2026, 1, 5, 0, 30),
                                datetime(2026, 1, 5, 1, 0),
                                datetime(2026, 1, 5, 1, 30)])

    def test_next_runs_invalid_count(self):
        with self.assertRaises(CronError):
            CronSchedule("* * * * *").next_runs(datetime(2026, 1, 1), 0)

    def test_runs_between(self):
        s = CronSchedule("0 * * * *")
        runs = s.runs_between(datetime(2026, 1, 5, 0, 0), datetime(2026, 1, 5, 3, 0))
        self.assertEqual(len(runs), 3)
        with self.assertRaises(CronError):
            s.runs_between(datetime(2026, 1, 5, 3, 0), datetime(2026, 1, 5, 0, 0))

    def test_timezone_preserved(self):
        s = CronSchedule("0 12 * * *")
        nxt = s.next_after(datetime(2026, 1, 5, 0, 0, tzinfo=timezone.utc))
        self.assertEqual(nxt.tzinfo, timezone.utc)

    def test_reboot_not_schedulable(self):
        with self.assertRaises(CronError):
            CronSchedule("@reboot").next_after(datetime(2026, 1, 1))


class TestExplain(unittest.TestCase):
    def test_daily_en(self):
        text = explain(parse("0 9 * * *"))
        self.assertIn("9:00", text)

    def test_weekday_pt(self):
        text = explain(parse("30 9 * * MON-FRI"), lang="pt")
        self.assertIn("segunda-feira", text)
        self.assertIn("sexta-feira", text)

    def test_every_minute(self):
        self.assertIn("every minute", explain(parse("* * * * *")).lower())

    def test_or_semantics_noted(self):
        self.assertIn("OR", explain(parse("0 0 13 * FRI")))

    def test_reboot_explain(self):
        self.assertIn("@reboot", explain(parse("@reboot")))

    def test_bad_lang(self):
        with self.assertRaises(ValueError):
            explain(parse("* * * * *"), lang="xx")


class TestLint(unittest.TestCase):
    def codes(self, expression):
        return {w.code for w in lint(parse(expression))}

    def test_clean(self):
        self.assertEqual(lint(parse("0 9 * * MON-FRI")), [])

    def test_every_minute(self):
        self.assertIn("EVERY_MINUTE", self.codes("* * * * *"))

    def test_never_runs(self):
        self.assertIn("NEVER_RUNS", self.codes("0 0 31 2 *"))
        self.assertIn("NEVER_RUNS", self.codes("0 0 30 2 *"))

    def test_impossible_day_partial(self):
        self.assertIn("IMPOSSIBLE_DAY", self.codes("0 0 31 2,3 *"))

    def test_dom_dow_or(self):
        self.assertIn("DOM_DOW_OR", self.codes("0 0 13 * FRI"))

    def test_high_frequency(self):
        self.assertIn("HIGH_FREQUENCY", self.codes("*/5 * * * *"))

    def test_weekend_info(self):
        self.assertIn("WEEKEND_ONLY", self.codes("0 10 * * SAT,SUN"))


class TestCli(unittest.TestCase):
    def run_cli(self, argv):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = main(argv)
        return code, out.getvalue(), err.getvalue()

    def test_explain(self):
        code, out, _ = self.run_cli(["explain", "0 9 * * MON-FRI"])
        self.assertEqual(code, 0)
        self.assertIn("9:00", out)

    def test_explain_pt_json(self):
        code, out, _ = self.run_cli(["explain", "0 9 * * *", "--lang", "pt", "--json"])
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(out)["lang"], "pt")

    def test_next_json(self):
        code, out, _ = self.run_cli(
            ["next", "0 9 * * *", "--from", "2026-01-05T08:00", "--count", "2", "--json"])
        self.assertEqual(code, 0)
        data = json.loads(out)
        self.assertEqual(data["next"], ["2026-01-05 09:00:00", "2026-01-06 09:00:00"])

    def test_validate_ok_and_bad(self):
        self.assertEqual(self.run_cli(["validate", "*/15 * * * *"])[0], 0)
        code, _, err = self.run_cli(["validate", "99 * * * *"])
        self.assertEqual(code, 1)
        self.assertIn("error:", err)

    def test_lint_output(self):
        code, out, _ = self.run_cli(["lint", "* * * * *"])
        self.assertEqual(code, 0)
        self.assertIn("EVERY_MINUTE", out)

    def test_bad_from(self):
        code, _, err = self.run_cli(["next", "* * * * *", "--from", "not-a-date"])
        self.assertEqual(code, 1)
        self.assertIn("error:", err)


class TestRegressionH1ScheduleBounds(unittest.TestCase):
    """H1: next_after must raise CronError — never a raw ValueError or
    OverflowError — when the search runs into the top of the representable
    date range (year 9999), including searches starting on Feb 29.
    (CronError subclasses ValueError, so assertRaises(CronError) also
    proves the exception is not a *plain* ValueError.)"""

    def test_feb29_expression_from_feb29_near_max(self):
        # The next Feb 29 after 9996-02-29 would be in year 10000.
        s = CronSchedule("0 0 29 2 *")
        with self.assertRaises(CronError):
            s.next_after(datetime(9996, 2, 29))

    def test_every_minute_at_end_of_datetime_range(self):
        s = CronSchedule("* * * * *")
        with self.assertRaises(CronError):
            s.next_after(datetime(9999, 12, 31, 23, 59, 30))

    def test_search_starting_in_year_9999(self):
        s = CronSchedule("0 0 1 1 *")
        with self.assertRaises(CronError):
            s.next_after(datetime(9999, 6, 1))

    def test_hour_jump_at_end_of_datetime_range(self):
        s = CronSchedule("0 23 * * *")
        with self.assertRaises(CronError):
            s.next_after(datetime(9999, 12, 31, 23, 30))

    def test_next_runs_near_max(self):
        s = CronSchedule("0 0 29 2 *")
        with self.assertRaises(CronError):
            s.next_runs(datetime(9996, 2, 29), 1)

    def test_feb29_search_from_feb29_still_works(self):
        s = CronSchedule("0 0 29 2 *")
        self.assertEqual(s.next_after(datetime(2024, 2, 29)),
                         datetime(2028, 2, 29, 0, 0))

    def test_run_that_exists_near_max_still_found(self):
        s = CronSchedule("0 0 25 12 *")
        self.assertEqual(s.next_after(datetime(9999, 12, 1)),
                         datetime(9999, 12, 25, 0, 0))


class TestRegressionH2ParserStrictness(unittest.TestCase):
    """H2: the parser must reject non-ASCII digits and surface giant
    integer literals as FieldError — int()/str.isdigit() accept Unicode
    digits and int() leaks a raw ValueError past the interpreter's
    digit limit; neither may reach the caller."""

    def test_unicode_digits_rejected(self):
        for bad in ("٣ * * * *",        # Arabic-Indic 3
                    "５ * * * *",        # fullwidth 5
                    "१२ * * * *",        # Devanagari 12
                    "١-٥ * * * *",       # Unicode range
                    "*/５ * * * *"):     # Unicode step
            with self.assertRaises(FieldError, msg=repr(bad)):
                parse(bad)

    def test_giant_integer_rejected(self):
        giant = "9" * 5000  # past the int() conversion digit limit
        with self.assertRaises(FieldError):
            parse(f"{giant} * * * *")
        with self.assertRaises(FieldError):
            parse(f"*/{giant} * * * *")

    def test_large_integer_out_of_range(self):
        with self.assertRaises(FieldError):
            parse("1" + "0" * 200 + " * * * *")

    def test_ascii_digits_still_work(self):
        self.assertEqual(parse("5 * * * *").minutes, frozenset({5}))
        self.assertEqual(parse("*/5 * * * *").minutes,
                         frozenset(range(0, 60, 5)))


if __name__ == "__main__":
    unittest.main()
