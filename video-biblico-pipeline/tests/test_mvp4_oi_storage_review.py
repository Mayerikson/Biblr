import hashlib
import json
import unittest

from labs.mvp4.oi.storage_review import (
    GIB, MAX_BYTES, MAX_SNAPSHOT_BYTES, StorageReviewError,
    review_capacity, review_models, review_scratch,
)

SHA = "a" * 64
PATH = "diffusion_models/model.safetensors"


def encode(data):
    return json.dumps(data).encode()


def wan_row(**changes):
    return {"path": "split_files/" + PATH, "target": PATH,
            "bytes": 17 * GIB, "sha256": SHA, **changes}


def wan(*rows, **extra):
    return encode({"files": list(rows or (wan_row(),)), **extra})


def observation(**changes):
    return {"path": PATH, "bytes": 17 * GIB, "sha256": SHA, **changes}


def observations(*rows):
    return encode({"files": list(rows)})


def scratch_row(**changes):
    return {"path": "a.bin", "kind": "regular", "device": 1,
            "inode": 2, "bytes": 10, **changes}


def scratch(*rows, complete=True):
    return encode({"complete": complete, "files": list(rows)})


class StorageReviewTests(unittest.TestCase):
    def assert_blocked(self, result):
        for name in ("download_allowed", "execution_eligible"):
            self.assertIs(result[name], False)
        for name in ("rights_status", "quota_status", "memory_status", "actual_integrity"):
            self.assertEqual(result[name], "NOT_ASSESSED")

    def test_original_capacity_boundary(self):
        for free, budget, expected in ((30, 30, True), (24, 30, False),
                                       (30, 24, False), (25, 25, True)):
            with self.subTest(free=free, budget=budget):
                result = review_capacity(wan(), reported_free_bytes=free * GIB,
                                         declared_budget_bytes=budget * GIB)
                self.assertEqual(result["required_bytes"], 25 * GIB)
                self.assertEqual(result["capacity_status"],
                                 "DECLARED_SUFFICIENT" if expected else "DECLARED_INSUFFICIENT")
                self.assert_blocked(result)

    def test_capacity_unknown_and_known_shortfall(self):
        for free, budget, expected in ((None, None, "UNKNOWN"), (30*GIB, None, "UNKNOWN"),
                                       (None, 24*GIB, "DECLARED_INSUFFICIENT")):
            self.assertEqual(review_capacity(wan(), reported_free_bytes=free,
                             declared_budget_bytes=budget)["capacity_status"], expected)

    def test_nonpositive_or_coerced_bytes_rejected(self):
        for value in (-1, 0, True, "123", 1.0, None):
            with self.subTest(value=value), self.assertRaises(StorageReviewError):
                review_capacity(wan(wan_row(bytes=value)))

    def test_invalid_capacity_arguments_rejected(self):
        for value in (-1, True, "123", 1.0, MAX_BYTES + 1):
            with self.subTest(value=value), self.assertRaises(StorageReviewError):
                review_capacity(wan(), declared_budget_bytes=value)

    def test_duplicate_target_or_source_rejected(self):
        for row in (wan_row(path="other.bin"), wan_row(target="other.bin"),
                    wan_row(path="other.bin", target=PATH.upper())):
            with self.subTest(row=row), self.assertRaises(StorageReviewError):
                review_capacity(wan(wan_row(), row))

    def test_invalid_paths_and_prefix_conflicts_rejected(self):
        for path in ("../secret", "/root/a", "C:/a", "a\\b", "a//b", "a/./b",
                     "a/../b", "NUL.bin", "a.", "x\x00"):
            with self.subTest(path=path), self.assertRaises(StorageReviewError):
                review_capacity(wan(wan_row(target=path)))
        with self.assertRaises(StorageReviewError):
            review_capacity(wan(wan_row(), wan_row(path="other.bin", target=PATH + "/b")))

    def test_inventory_total_mismatch_and_overflow(self):
        for raw in (wan(total_bytes=1), wan(wan_row(bytes=MAX_BYTES)),
                    wan(wan_row(bytes=MAX_BYTES), wan_row(path="b", target="b", bytes=1))):
            with self.assertRaises(StorageReviewError):
                review_capacity(raw)

    def test_bounded_strict_json_and_empty_inventory(self):
        for raw in (b'{"files":[]}', b'{"files":[],"files":[]}', b'{"files":NaN}',
                    b'{"files":1e400}', b'{"models":[],"files":[]}', b'\xff',
                    b' ' * (MAX_SNAPSHOT_BYTES + 1), b'{"files":[null]}'):
            with self.subTest(length=len(raw)), self.assertRaises(StorageReviewError):
                review_models(raw)

    def test_matching_claims_never_authorize(self):
        raw, obs = wan(download_allowed=True, repository_license="approved"), observations(observation())
        result = review_models(raw, observations=obs)
        self.assertEqual(result["counts"]["DECLARED_MATCH"], 1)
        self.assertEqual(result["inventory_sha256"], hashlib.sha256(raw).hexdigest())
        self.assertEqual(result["observations_sha256"], hashlib.sha256(obs).hexdigest())
        self.assert_blocked(result)
        self.assertNotIn(PATH, repr(result))

    def test_wrong_size_or_hash_is_mismatch(self):
        for row in (observation(bytes=1), observation(sha256="b"*64), observation(bytes=0)):
            self.assertEqual(review_models(wan(), observations=observations(row))["counts"]["MISMATCH"], 1)

    def test_missing_hash_or_size_unverified(self):
        for row in (observation(sha256=None), observation(bytes=None)):
            self.assertEqual(review_models(wan(), observations=observations(row))["counts"]["UNVERIFIED"], 1)
        result = review_models(wan(wan_row(sha256=None)), observations=observations(observation()))
        self.assertEqual(result["counts"]["UNVERIFIED"], 1)
        self.assert_blocked(result)

    def test_historical_h3_manifest_without_size_or_hash(self):
        raw = encode({"models": [{"path": PATH, "sha256": None, "license_status": "unverified"}]})
        self.assertEqual(review_models(raw, observations=observations(observation()))["counts"]["UNVERIFIED"], 1)
        self.assertIsNone(review_models(raw)["declared_total_bytes"])
        with self.assertRaises(StorageReviewError):
            review_capacity(raw)

    def test_absent_observations_not_reported(self):
        for observed in (None, observations()):
            result = review_models(wan(), observations=observed)
            self.assertEqual(result["counts"]["NOT_REPORTED"], 1)
            self.assert_blocked(result)

    def test_invalid_observation_rejected(self):
        for rows in ((observation(path="unknown"),), (observation(path=PATH.upper()),),
                     (observation(), observation()), (observation(bytes=True),),
                     (observation(sha256="bad"),)):
            with self.assertRaises(StorageReviewError):
                review_models(wan(), observations=observations(*rows))

    def test_scratch_deduplicates_declared_hardlinks_per_device(self):
        raw = scratch(scratch_row(), scratch_row(path="b.bin"),
                      scratch_row(path="c.bin", device=2))
        result = review_scratch(raw, declared_budget_bytes=20)
        self.assertEqual((result["logical_bytes"], result["unique_inode_count"]), (20, 2))
        self.assertEqual(result["budget_status"], "DECLARED_WITHIN")
        self.assert_blocked(result)

    def test_scratch_incomplete_or_exceeded(self):
        raw = scratch(scratch_row(), complete=False)
        self.assertEqual(review_scratch(raw, declared_budget_bytes=10)["budget_status"], "UNKNOWN")
        self.assertEqual(review_scratch(raw, declared_budget_bytes=9)["budget_status"], "DECLARED_EXCEEDED")
        self.assertEqual(review_scratch(scratch())["budget_status"], "UNKNOWN")

    def test_scratch_rejects_nonregular_conflict_and_duplicate(self):
        for rows in ((scratch_row(kind="symlink"),), (scratch_row(), scratch_row(path="b", bytes=11)),
                     (scratch_row(), scratch_row()), (scratch_row(bytes=-1),),
                     (scratch_row(), scratch_row(path="a.bin/b")), (scratch_row(inode=True),)):
            with self.assertRaises(StorageReviewError):
                review_scratch(scratch(*rows))

    def test_scratch_overflow_rejected(self):
        with self.assertRaises(StorageReviewError):
            review_scratch(scratch(scratch_row(bytes=MAX_BYTES),
                                   scratch_row(path="b", inode=3, bytes=1)))


if __name__ == "__main__":
    unittest.main()
