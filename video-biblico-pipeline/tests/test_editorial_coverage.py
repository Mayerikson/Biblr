import unittest

from vbp.editorial_coverage import review_coverage


class EditorialCoverageTests(unittest.TestCase):
    def review(self, records):
        return review_coverage(topic="example", market="BR", locale="pt-BR",
                               start="2026-01-01", end="2026-01-31",
                               angles=["history", "science"], records=records)

    def row(self, **changes):
        return dict(dict(topic="example", market="BR", locale="pt-BR",
                         published="2026-01-15", work_id="a", source_id="s",
                         angle="history", reviewed=True), **changes)

    def test_empty(self):
        self.assertEqual(self.review([])["status"], "INSUFFICIENT_DATA")

    def test_duplicate_and_unobserved(self):
        result = self.review([self.row(), self.row()])
        self.assertEqual(result["sample_size"], 1)
        self.assertEqual(result["unobserved_angles"], ["science"])
        self.assertIsNone(result["editorial_gap_score"])
        self.assertEqual(result["market_saturation"], "UNKNOWN")
        self.assertFalse(result["ranking_authorized"])

    def test_invalid_scope(self):
        for changes in ({"market": "US"}, {"reviewed": False},
                        {"published": "2025-01-01"}, {"angle": "other"}):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                self.review([self.row(**changes)])

    def test_conflicting_duplicate(self):
        with self.assertRaises(ValueError):
            self.review([self.row(), self.row(angle="science")])

    def test_provenance_is_deterministic(self):
        rows = [self.row(work_id="b", source_id="s2", angle="science"), self.row()]
        result = self.review(rows)
        self.assertEqual(result, self.review(list(reversed(rows))))
        self.assertEqual(result["reviewed_works"], [
            {"work_id": "a", "published": "2026-01-15", "angle": "history", "source_id": "s"},
            {"work_id": "b", "published": "2026-01-15", "angle": "science", "source_id": "s2"},
        ])

    def test_assessment_does_not_promote_sample_to_score(self):
        from vbp.editorial_opportunity import assess_topic_with_coverage

        result = assess_topic_with_coverage(
            "example", {}, owner_selected=True,
            coverage_sample=dict(market="BR", locale="pt-BR",
                                 start="2026-01-01", end="2026-01-31",
                                 angles=["history", "science"], records=[self.row()]))
        self.assertEqual(result["status"], "INSUFFICIENT_DATA")
        self.assertIsNone(result["opportunity_score"])
        self.assertEqual(result["dimensions"], {})
        self.assertEqual(result["editorial_coverage"]["sample_size"], 1)
        self.assertTrue(result["owner_selected"])

    def test_narrative_classification_separate_from_angle(self):
        result = self.review([
            self.row(narrative_structure="investigation"),
            self.row(work_id="b"),
        ])
        self.assertEqual(result["angle_counts"]["history"], 2)
        self.assertEqual(result["narrative_structure_counts"]["investigation"], 1)
        self.assertEqual(result["narrative_classified_count"], 1)
        self.assertEqual(result["narrative_unclassified_count"], 1)
        self.assertEqual(result["reviewed_works"][0]["narrative_structure"], "investigation")
        self.assertIsNone(result["editorial_gap_score"])

    def test_invalid_or_conflicting_narrative(self):
        with self.assertRaises(ValueError):
            self.review([self.row(narrative_structure="unknown")])
        with self.assertRaises(ValueError):
            self.review([self.row(), self.row(narrative_structure="chronology")])

    def test_malformed_evidence_rejected_consistently(self):
        for field in ("published", "work_id", "source_id", "angle"):
            with self.subTest(field=field):
                row = self.row()
                del row[field]
                with self.assertRaises(ValueError):
                    self.review([row])
        with self.assertRaises(ValueError):
            self.review([self.row(published=None)])

    def test_hypothesis_distinguishes_absence_from_missing_classification(self):
        from vbp.editorial_coverage import review_editorial_hypothesis
        for rows, expected in (
            ([], "INSUFFICIENT_DATA"),
            ([self.row()], "INSUFFICIENT_DATA"),
            ([self.row(narrative_structure="chronology")], "NOT_OBSERVED_IN_REVIEWED_ANGLE"),
            ([self.row(narrative_structure="investigation")], "OBSERVED"),
        ):
            with self.subTest(expected=expected):
                sample = dict(topic="example", market="BR", locale="pt-BR",
                              start="2026-01-01", end="2026-01-31",
                              angles=["history"], records=rows)
                result = review_editorial_hypothesis(sample=sample, angle="history",
                                                     narrative_structure="investigation")
                self.assertEqual(result["status"], expected)
                self.assertFalse(result["market_gap_confirmed"])
                self.assertIsNone(result["recommendation"])

    def test_hypothesis_integration_preserves_assessment(self):
        from vbp.editorial_opportunity import assess_topic_with_coverage
        options = dict(coverage_sample=dict(
            market="BR", locale="pt-BR", start="2026-01-01", end="2026-01-31",
            angles=["history"], records=[self.row(narrative_structure="chronology")]))
        baseline = assess_topic_with_coverage("example", {}, **options)
        result = assess_topic_with_coverage(
            "example", {}, editorial_hypothesis=dict(
                angle="history", narrative_structure="investigation"), **options)
        hypothesis = result.pop("editorial_hypothesis")
        self.assertEqual(result, baseline)
        self.assertEqual(hypothesis["status"], "NOT_OBSERVED_IN_REVIEWED_ANGLE")
        self.assertFalse(hypothesis["market_gap_confirmed"])


    def test_production_review_preserves_editorial_assessment(self):
        from vbp.editorial_opportunity import assess_topic_with_coverage
        options = dict(coverage_sample=dict(
            market="BR", locale="pt-BR", start="2026-01-01", end="2026-01-31",
            angles=["history"], records=[self.row()]))
        baseline = assess_topic_with_coverage("example", {}, **options)
        result = assess_topic_with_coverage(
            "example", {}, production_checks={"budget": {
                "status": "FAIL", "evidence_ids": ["synthetic-budget"]}}, **options)
        production = result.pop("production_review")
        self.assertEqual(result, baseline)
        self.assertEqual(production["status"], "BLOCKED")
        self.assertFalse(production["automated_approval"])
