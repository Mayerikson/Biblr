import unittest
from copy import deepcopy

from vbp.visual_bible import VisualBibleError, validate_character_bible


class CharacterBibleTests(unittest.TestCase):
    def setUp(self):
        self.entries = [
            dict(entity_id="explorer", identity_version="1", appearance="Round face, short hair",
                 wardrobe_version="1", wardrobe="Green jacket"),
            dict(entity_id="robot", identity_version="1", appearance="Oval metal body",
                 wardrobe_version="1", wardrobe="Blue protective shell"),
        ]

    def test_two_original_characters(self):
        result = validate_character_bible(self.entries)
        self.assertEqual(set(result), {"explorer", "robot"})
        self.assertEqual(result["robot"]["wardrobe_version"], "1")

    def test_duplicate(self):
        with self.assertRaises(VisualBibleError):
            validate_character_bible(self.entries + [deepcopy(self.entries[0])])

    def test_missing_version(self):
        del self.entries[0]["identity_version"]
        with self.assertRaises(VisualBibleError):
            validate_character_bible(self.entries)

    def test_invalid_appearance(self):
        self.entries[0]["appearance"] = ""
        with self.assertRaises(VisualBibleError):
            validate_character_bible(self.entries)

    def test_empty(self):
        with self.assertRaises(VisualBibleError):
            validate_character_bible([])
