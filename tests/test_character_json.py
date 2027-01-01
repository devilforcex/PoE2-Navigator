import json
import tempfile
import unittest
from pathlib import Path

from navigator.character_json import preview
from navigator.core import ROOT


class CharacterPreviewTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(dir=ROOT)
        self.addCleanup(temp.cleanup)
        self.path = Path(temp.name) / "sample.json"

    def test_preview(self):
        char = {"class": "Ranger", "level": 16, "name": "excluded",
                "equipment": [{"inventoryId": "Weapon", "typeLine": "Bow",
                               "sockets": [{}], "runeMods": ["Fire"]}],
                "skills": [{"typeLine": "Lightning Arrow", "gemSockets": ["W", "W"],
                            "socketedItems": [{"typeLine": "Innervate"}]}],
                "passives": {"hashes": [63888], "specialisations": {"set2": [9275]},
                             "quest_stats": ["Bonus"]}}
        self.path.write_text(json.dumps({"character": char}), encoding="utf-8-sig")
        for language in (0, 1):
            body = preview(self.path, lambda bg, en: (bg, en)[language])
            self.assertNotIn("excluded", body)
            for value in ("Ranger", "16", "Weapon", "Bow", "Fire", "Lightning Arrow",
                          "Innervate", "63888", "set2 · 9275", "Bonus"):
                self.assertIn(value, body)

    def test_nullable_fields(self):
        for language in (0, 1):
            def read(char):
                self.path.write_text(json.dumps({"character": char}), encoding="utf8")
                return preview(self.path, lambda bg, en: (bg, en)[language])

            base = {"class": "Ranger", "level": 16}
            self.assertEqual(read(base), read(dict(base, equipment=None, skills=None, passives=None)))
            self.assertIn(("не съдържа герой", "No character")[language], read(None))
            item = {"typeLine": "Bow"}
            nullable = dict(item, inventoryId=None, sockets=None, gemSockets=None,
                            socketedItems=None, runeMods=None)
            tree = {"hashes": [12], "specialisations": {"set1": [42]}}
            known = read(dict(base, equipment=[item], passives=tree))
            self.assertEqual(known, read(dict(base, equipment=[nullable], skills=None,
                                              passives=dict(tree, quest_stats=None))))
            self.assertIn("set1 · 42", known)
            self.assertNotIn(" · 0", known)
            self.assertIn(" · 0", read(dict(base, skills=[dict(item, gemSockets=[])])))

    def test_invalid(self):
        for bad in ({"level": True}, {"skills": "x"}, {"equipment": [None]},
                    {"passives": {"hashes": None}}, {"passives": {"specialisations": None}},
                    {"passives": {"specialisations": {"set2": None}}},
                    {"passives": {"quest_stats": False}}, {"equipment": 0},
                    {"skills": [{"typeLine": "Bow", "inventoryId": False}]},
                    {"skills": [{"typeLine": "Bow", "gemSockets": [False]}]},
                    {"skills": [{"typeLine": "Bow", "sockets": [None]}]},
                    {"skills": [{"typeLine": "Bow", "socketedItems": {}}]},
                    {"skills": [{"typeLine": "Bow", "runeMods": 0}]},
                    {"passives": {"hashes": [False]}}, {"skills": [{"typeLine": "a\nb"}]}):
            char = dict({"class": "Ranger", "level": 20, "skills": []}, **bad)
            self.path.write_text(json.dumps({"character": char}), encoding="utf8")
            with self.assertRaises(ValueError):
                preview(self.path, lambda bg, en: en)
