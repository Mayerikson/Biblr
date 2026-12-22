import json
import unittest
from hashlib import sha256
from vbp.model_quality import CRITERIA, review_model_output


class TestModelQuality(unittest.TestCase):
    def setUp(self):
        self.identity = dict(provider="synthetic", model="test-model", case_id="hybrid-storyboard", dataset_version="test-v1", prompt_sha256="synthetic-prompt")
        self.row = dict(self.identity, status="COMPLETED", raw_output=json.dumps({"scenes": []}))
        self.review = dict(identity=self.identity.copy(), output_sha256=sha256(self.row["raw_output"].encode()).hexdigest(), checks={k: dict(status="PASS", reason="Synthetic review") for k in CRITERIA})

    def test_complete_review_never_promotes(self):
        result = review_model_output(self.row, self.review)
        self.assertEqual(result["status"], "READY_FOR_HUMAN_REVIEW")
        self.assertFalse(result["production_authorized"])
        self.assertFalse(result["automated_approval"])
        self.assertIsNone(result["selected_model"])

    def test_unsupported_rights_block(self):
        self.review["checks"]["rights_claims"]["status"] = "FAIL"
        self.assertEqual(review_model_output(self.row, self.review)["status"], "BLOCKED")

    def test_unknown_quality(self):
        self.review["checks"]["factual_accuracy"]["status"] = "UNKNOWN"
        self.assertEqual(review_model_output(self.row, self.review)["status"], "INSUFFICIENT_DATA")

    def test_modified_output_rejected(self):
        self.row["raw_output"] += " modified"
        with self.assertRaises(ValueError):
            review_model_output(self.row, self.review)

    def test_wrong_model_rejected(self):
        self.row["model"] = "different-model"
        with self.assertRaises(ValueError):
            review_model_output(self.row, self.review)

    def test_missing_criterion_rejected(self):
        del self.review["checks"]["rights_claims"]
        with self.assertRaises(ValueError):
            review_model_output(self.row, self.review)

    def test_failed_output_rejected(self):
        self.row["status"] = "FAILED"
        with self.assertRaises(ValueError):
            review_model_output(self.row, self.review)

    def test_invalid_json_rejected_even_with_matching_hash(self):
        self.row["raw_output"] = "None"
        self.review["output_sha256"] = sha256(b"None").hexdigest()
        with self.assertRaises(ValueError):
            review_model_output(self.row, self.review)

    def test_production_quality_block(self):
        from vbp.model_quality import review_model_production
        self.review["checks"]["rights_claims"]["status"] = "FAIL"
        result = review_model_production("Synthetic topic", {}, self.row, self.review)
        self.assertEqual(result["status"], "BLOCKED")
        self.assertEqual(result["checks"]["quality"]["status"], "FAIL")

    def test_production_quality_not_sufficient(self):
        from vbp.model_quality import review_model_production
        result = review_model_production("Synthetic topic", {}, self.row, self.review)
        self.assertEqual(result["status"], "INSUFFICIENT_DATA")
        self.assertEqual(result["checks"]["quality"]["status"], "PASS")
        self.assertFalse(result["automated_approval"])

    def test_production_quality_unknown(self):
        from vbp.model_quality import review_model_production
        self.review["checks"]["task_quality"]["status"] = "UNKNOWN"
        result = review_model_production("Synthetic topic", {}, self.row, self.review)
        self.assertEqual(result["checks"]["quality"]["status"], "UNKNOWN")

    def test_production_quality_override_rejected(self):
        from vbp.model_quality import review_model_production
        with self.assertRaises(ValueError):
            review_model_production("Synthetic topic", {"quality": {"status": "PASS"}}, self.row, self.review)
