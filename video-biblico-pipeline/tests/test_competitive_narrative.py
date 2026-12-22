import unittest
from vbp.editorial_coverage import review_competitive_sample


class CompetitiveNarrativeTests(unittest.TestCase):
    def setUp(self):
        self.sample = dict(topic="Synthetic", market="BR", locale="pt-BR",
                           start="2026-01-01", end="2026-01-31", angles=["history"], records=[])
        for work in ("a", "b"):
            self.sample["records"].append(dict(topic="Synthetic", market="BR", locale="pt-BR",
                published="2026-01-02", work_id=work, source_id="manual", angle="history",
                reviewed=True, narrative_structure="chronology"))
        self.row = dict(work_id="a", producer_id="producer-1", hook="question", format="documentary",
                        evidence_ref="synthetic-reference", reviewed=True, source_policy="manual_qualitative")

    def test_counts_and_boundaries(self):
        result = review_competitive_sample(sample=self.sample, annotations=[self.row, dict(self.row, work_id="b")])
        self.assertEqual(result["distinct_producer_count"], 1)
        self.assertEqual(result["hook_counts"]["question"], 2)
        self.assertEqual(result["observed_combinations"][0]["count"], 2)
        self.assertFalse(result["ranking_authorized"])
        self.assertFalse(result["market_gap_confirmed"])
        self.assertIsNone(result["performance_prediction"])

    def test_missing_annotations(self):
        result = review_competitive_sample(sample=self.sample, annotations=[dict(self.row, hook=None)])
        self.assertEqual(result["unknown_hook_count"], 2)
        self.assertEqual(result["unannotated_work_count"], 1)
        self.assertEqual(result["observed_combinations"], [])

    def test_empty(self):
        result = review_competitive_sample(sample=self.sample, annotations=[])
        self.assertEqual(result["status"], "INSUFFICIENT_DATA")

    def test_reject_invalid(self):
        for rows in ([self.row, self.row], [dict(self.row, work_id="missing")],
                     [dict(self.row, reviewed=False)], [dict(self.row, source_policy="isolated")],
                     [dict(self.row, evidence_ref="")], [dict(self.row, hook="invalid")],
                     [dict(self.row, views=100)]):
            with self.subTest(rows=rows), self.assertRaises(ValueError):
                review_competitive_sample(sample=self.sample, annotations=rows)

    def test_assessment_integration(self):
        from vbp.editorial_opportunity import assess_topic_with_coverage
        sample = dict(self.sample)
        topic = sample.pop("topic")
        result = assess_topic_with_coverage(topic, {}, coverage_sample=sample, competitive_annotations=[self.row])
        self.assertEqual(result["competitive_review"]["annotated_work_count"], 1)
        self.assertIsNone(result["opportunity_score"])
        self.assertFalse(result["automated_approval"])

    def test_assessment_rejects_isolated_evidence(self):
        from vbp.editorial_opportunity import assess_topic_with_coverage
        sample = dict(self.sample)
        topic = sample.pop("topic")
        with self.assertRaises(ValueError):
            assess_topic_with_coverage(topic, {}, coverage_sample=sample, competitive_annotations=[dict(self.row, source_policy="isolated")])
