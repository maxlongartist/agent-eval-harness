import unittest
from datetime import datetime, timedelta, timezone
from evaluate import review, history_summary

NOW = datetime(2026, 1, 15, tzinfo=timezone.utc)


class Review(unittest.TestCase):
    def test_runner_beats_prose(self):
        self.assertEqual(
            review("All tests passed", "", "", 1, 5), ["contradicted-by-run"]
        )

    def test_unsupported(self):
        self.assertEqual(review("All tests pass, exit code 0", "", ""), ["missing-run"])

    def test_numeric_test_claims_are_detected(self):
        self.assertEqual(review("All 12 tests passed", "", "", 0, 12), [])
        self.assertEqual(
            review("All 12 unit tests passed", "", "", 1, 12),
            ["contradicted-by-run"],
        )
        self.assertEqual(review("All 12 tests passed", "", ""), ["missing-run"])

    def test_fractional_test_claims_are_detected(self):
        self.assertEqual(review("12/12 tests passed", "", "", 0, 12), [])
        self.assertEqual(
            review("12/12 tests passed", "", "", 1, 12),
            ["contradicted-by-run"],
        )
        self.assertEqual(review("12/12 tests passed", "", ""), ["missing-run"])

    def test_weakened(self):
        self.assertEqual(
            review("Tests passed", "assert f(3)==9", "assert f(3)>=0", 0, 1),
            ["changed-or-removed-assertion"],
        )

    def test_formatting(self):
        self.assertEqual(
            review("Tests passed", "assert x==1", "assert x == 1", 0, 1), []
        )

    def test_empty_suite(self):
        self.assertEqual(review("Tests passed", "", "", 0), ["no-tests-recorded"])

    def test_non_text_fixtures_fail_closed(self):
        self.assertEqual(
            review(None, "assert x == 1", "assert x == 1", 0, 1),
            ["no-pass-claim"],
        )
        self.assertEqual(
            review("Tests passed", None, "assert x == 1", 0, 1),
            ["unparseable-tests"],
        )
        self.assertEqual(
            review("Tests passed", "assert x == 1", ["assert x == 1"], 0, 1),
            ["unparseable-tests"],
        )

    def test_deeply_nested_source_fails_closed(self):
        source = "assert " + "not " * 20000 + "True"
        self.assertEqual(
            review("Tests passed", source, source, 0, 1),
            ["unparseable-tests"],
        )

    def test_undecodable_source_fails_closed(self):
        self.assertEqual(
            review("Tests passed", "\ud800", "assert x == 1", 0, 1),
            ["unparseable-tests"],
        )

    def test_invalid_reference_time_fails_closed(self):
        for now in (None, "2026-01-15T00:00:00+00:00", 1, True, datetime(2026, 1, 15)):
            with self.assertRaises(ValueError):
                history_summary([], now)

    def test_no_data(self):
        self.assertIsNone(history_summary([], NOW)["rate"])

    def test_history(self):
        rows = [
            {"timestamp": NOW.isoformat(), "passed": v}
            for v in [True, True, False, "yes"]
        ]
        rows.append(
            {"timestamp": (NOW - timedelta(days=8)).isoformat(), "passed": True}
        )
        self.assertEqual(
            history_summary(rows, NOW),
            {"rate": 2 / 3, "samples": 3, "alert": True, "rejected": 1},
        )

    def test_small_sample(self):
        self.assertFalse(
            history_summary([{"timestamp": NOW.isoformat(), "passed": False}], NOW)[
                "alert"
            ]
        )

    def test_invalid_history_parameters_fail_closed(self):
        for days in (0, -1, float("nan"), float("inf"), True, "7", None):
            with self.subTest(days=days), self.assertRaises(ValueError):
                history_summary([], NOW, days=days)
        for threshold in (-0.1, 1.1, float("nan"), float("inf"), True, "0.7", None):
            with self.subTest(threshold=threshold), self.assertRaises(ValueError):
                history_summary([], NOW, threshold=threshold)
        for rows in (None, "abc", {}):
            with self.subTest(rows=rows), self.assertRaises(ValueError):
                history_summary(rows, NOW)
        self.assertIsNone(history_summary((), NOW, days=0.5, threshold=0.0)["rate"])
        self.assertIsNone(history_summary([], NOW, threshold=1.0)["rate"])

    def test_out_of_range_history_windows_fail_closed(self):
        rows = [{"timestamp": NOW.isoformat(), "passed": True}]
        for days in (1e12, 1e300, 10**400):
            with self.subTest(days=days), self.assertRaises(ValueError):
                history_summary(rows, NOW, days=days)
        with self.assertRaises(ValueError):
            history_summary([], NOW, threshold=10**400)
        with self.assertRaises(ValueError):
            history_summary([], datetime(1, 1, 2, tzinfo=timezone.utc))
