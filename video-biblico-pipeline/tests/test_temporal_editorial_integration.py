
import sqlite3
import unittest
from contextlib import contextmanager
from pathlib import Path
from tempfile import TemporaryDirectory

from vbp.trend_intelligence import (
    classify_verified_history,
    import_history_csv,
)
from vbp.editorial_opportunity import (
    assess_topic,
    assess_topic_with_temporal_history,
)


class LocalState:
    def __init__(self, path):
        self.path = path

    @contextmanager
    def conn(self):
        conn = sqlite3.connect(self.path)
        conn.row_factory = sqlite3.Row

        try:
            with conn:
                yield conn
        finally:
            conn.close()


class TemporalEditorialIntegrationTests(unittest.TestCase):

    def setUp(self):
        self.temp = TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.state = LocalState(self.root / "test.sqlite3")

    def import_series(self, values, year=2024, geo="BR"):
        path = self.root / f"history-{year}-{geo}.csv"
        rows = [f"Month,example: ({geo})"]

        for i, value in enumerate(values):
            period = f"{year + i // 12}-{i % 12 + 1:02d}"
            rows.append(f"{period},{value}")

        path.write_text(
            "\n".join(rows),
            encoding="utf-8",
        )

        import_history_csv(self.state, path, geo=geo)

    def review(self, month="2025-01"):
        return classify_verified_history(
            self.state,
            term="example",
            geo="BR",
            as_of_month=month,
        )

    def test_missing_history(self):
        self.assertEqual(
            self.review()["status"],
            "INSUFFICIENT_DATA",
        )

    def test_verified_trending(self):
        self.import_series([10] * 11 + [40])
        result = self.review()

        self.assertEqual(result["status"], "ASSESSABLE")
        self.assertIn(
            "TRENDING",
            result["series"][0]["classifications"],
        )

    def test_separate_exports_not_combined(self):
        self.import_series([10] * 6, year=2023)
        self.import_series([20] * 6, year=2024)

        result = self.review()

        self.assertEqual(len(result["series"]), 2)
        self.assertFalse(result["series_combined"])
        self.assertEqual(
            result["status"],
            "INSUFFICIENT_DATA",
        )

    def test_markets_not_combined(self):
        self.import_series([10] * 12, geo="US")

        self.assertEqual(
            self.review()["status"],
            "INSUFFICIENT_DATA",
        )

    def test_stale_history(self):
        self.import_series([10] * 12)

        self.assertEqual(
            self.review("2026-01")["status"],
            "INSUFFICIENT_DATA",
        )

    def test_censored_values(self):
        self.import_series([10] * 11 + ["<1"])

        self.assertEqual(
            self.review()["status"],
            "INSUFFICIENT_DATA",
        )

    def test_future_month_excluded(self):
        self.import_series([10] * 12 + [100])

        result = self.review()

        self.assertEqual(
            result["series"][0]["observations"],
            12,
        )

    def test_editorial_score_preserved(self):
        self.import_series([10] * 11 + [40])

        baseline = assess_topic("example", {})

        result = assess_topic_with_temporal_history(
            "example",
            {},
            state=self.state,
            market="BR",
            as_of_month="2025-01",
        )

        temporal = result.pop("temporal_review")

        self.assertEqual(result, baseline)
        self.assertEqual(temporal["status"], "ASSESSABLE")
        self.assertIsNone(result["opportunity_score"])
        self.assertIsNone(temporal["predicted_views"])


if __name__ == "__main__":
    unittest.main()
