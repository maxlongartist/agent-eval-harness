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
