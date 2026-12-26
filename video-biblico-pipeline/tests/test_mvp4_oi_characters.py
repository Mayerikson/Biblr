"""Adapted registry and consent cases from OI e833ecc/test_components.py."""

import json
import tempfile
import unittest
from pathlib import Path

from labs.mvp4.oi.characters import check_characters
from vbp.asset_registry import add_asset, init_registry, load_registry, registry_path


class CharacterTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        init_registry(self.root)
        self.image = self.root / "ref.png"
        self.image.write_bytes(b"test fixture")
        asset = add_asset(self.root, file="ref.png", kind="image", license_name="fixture",
                          evidence="synthetic", rights_status="OWNED",
                          source_url="https://example.invalid/ref.png")
        self.row = dict(id="c1", image="ref.png", authorized=True,
                        asset_id=asset["asset_id"], sha256=asset["sha256"])

    def test_registry(self):
        before = registry_path(self.root).read_bytes()
        rows = [dict(self.row, id=str(i)) for i in range(4)]
        result = check_characters(self.root, rows)
        self.assertEqual(len(result["characters"]), 4)
        self.assertEqual(result["characters"][0]["sha256"], self.row["sha256"])
        self.assertFalse(result["publication_eligible"])
        self.assertEqual(result["artistic_status"], "NOT_ASSESSED")
        self.assertEqual(before, registry_path(self.root).read_bytes())

    def test_consent_and_binding(self):
        for field, value in [("authorized", 1), ("authorized", False), ("id", " "),
                             ("image", "../ref.png"), ("image", "ref.txt"),
                             ("asset_id", "other"), ("sha256", "0" * 64)]:
            with self.subTest(field=field), self.assertRaises(ValueError):
                check_characters(self.root, [dict(self.row, **{field: value})])
        for field in ("authorized", "sha256", "asset_id"):
            row = self.row.copy()
            del row[field]
            with self.assertRaises(ValueError):
                check_characters(self.root, [row])

    def test_cardinality(self):
        for rows in ([], [self.row] * 2, [dict(self.row, id=str(i)) for i in range(5)]):
            with self.assertRaises(ValueError):
                check_characters(self.root, rows)

    def test_tampering(self):
        self.image.write_bytes(b"changed")
        with self.assertRaises(ValueError):
            check_characters(self.root, [self.row])

    def test_symlink(self):
        other = self.image.rename(self.root / "other.png")
        self.image.symlink_to(other)
        with self.assertRaises(ValueError):
            check_characters(self.root, [self.row])

    def test_registry_defects(self):
        data = load_registry(self.root)
        original = data["assets"][0]
        for change in ({"kind": "video"}, {"rights_status": "NOT_CONFIRMED"},
                       {"rights_status": "UNKNOWN"}, {"license": " "}, {"evidence": ""}):
            data["assets"] = [{**original, **change}]
            registry_path(self.root).write_text(json.dumps(data), encoding="utf-8")
            with self.subTest(change=change), self.assertRaises(ValueError):
                check_characters(self.root, [self.row])
