
import unittest

from vbp.temporal_classification import classify_temporal


def classify(values):
    observations = [
        (f"{2023 + i // 12}-{i % 12 + 1:02d}", value)
        for i, value in enumerate(values)
    ]

    return classify_temporal(
        observations,
        source_id="synthetic-test",
        market="BR",
        term="test-topic",
    )


class TemporalClassificationTests(unittest.TestCase):

    def test_insufficient_history(self):
        self.assertEqual(
            classify([10] * 6)["status"],
            "INSUFFICIENT_DATA",
        )

    def test_trending(self):
        result = classify([10] * 11 + [40])
        self.assertIn("TRENDING", result["classifications"])

    def test_emerging(self):
        result = classify([10] * 9 + [15, 20, 30])
        self.assertIn("EMERGING", result["classifications"])

    def test_evergreen(self):
        result = classify([20] * 24)
        self.assertIn("EVERGREEN", result["classifications"])

    def test_seasonal(self):
        result = classify(([10] * 11 + [40]) * 3)
        self.assertIn("SEASONAL", result["classifications"])

    def test_no_false_prediction(self):
        result = classify([10] * 24)
        self.assertIsNone(result["predicted_views"])
        self.assertIsNone(result["recommendation"])

    def test_invalid_value(self):
        with self.assertRaises(ValueError):
            classify([10] * 11 + [-1])

    def test_missing_period(self):
        result = classify_temporal(
            [("2023-01", 10)] +
            [(f"2024-{m:02d}", 10) for m in range(1, 13)],
            source_id="synthetic-test",
            market="BR",
            term="test-topic",
        )
        self.assertEqual(result["status"], "INSUFFICIENT_DATA")


if __name__ == "__main__":
    unittest.main()
