import unittest

from navigator.items import compare, parse_item


def english(bg, en):
    return en


BOW = """Item Class: Bows
Physical Damage: 10-20 (augmented)
Elemental Damage: 1-3 (augmented), 1-5 (augmented)
Attacks per Second: 1.50
Sockets: S S
Adds 4 to 7 Physical Damage
30% increased Physical Damage
"""


class CompareTest(unittest.TestCase):
    def test_weapon(self):
        note, rows = compare(BOW, BOW.replace("10-20", "20-30"), english)
        self.assertIn(("Weapon DPS", "30.00", "45.00", "+15.00"), rows)
        self.assertIn("candidate", note)
        self.assertIn(("Sockets", "S S", "S S", "—"), rows)

    def test_defence(self):
        a = "+10% to all Elemental Resistances\n+5% to Cold and Lightning Resistances\n+30 to maximum Life"
        b = "+9% to Cold Resistance (rune)\n+50% to Cold Resistance while moving\nArmour: 130"
        note, rows = compare(a, b, english)
        self.assertIn(("Cold Resistance %", "15", "9", "-6.00"), rows)
        self.assertIn("loss", note)
        self.assertIn(("maximum Life", "30", "—", "—"), rows)
        self.assertEqual(parse_item(a).stats["Fire Resistance %"], 10)

    def test_inline_requirements(self):
        new = BOW.replace("10-20", "20-30") + "Requires: Level 21, 40 Dex, 12 Int"
        note, rows = compare(BOW, new, english, {"Level": 20, "Dex": 36})
        self.assertIn("Level 20 of 21", note)
        self.assertIn("Dex 36 of 40", note)
        self.assertNotIn("choose", note)
        self.assertIn(("Required Int", "—", "12", "—"), rows)
        self.assertFalse(compare(BOW, new + ", 50 Dex", english)[1])

    def test_snapshot(self):
        old = "+15% to Cold Resistance"
        new = "Requirements:\nLevel: 20\nDexterity: 35\n--------\n+7% to Cold Resistance"
        stats = dict(ColdResist=12, LightningResist=33, FireResist=24, Dex=30, Level=22)
        note, rows = compare(old, new, english, stats)
        self.assertIn("-8 points", note)
        self.assertIn("No bonus detected", compare(old, BOW, english, stats)[0])
        self.assertIn("Dex 30 of 35", note)
        self.assertNotIn("Level 22", note)
        self.assertIn(("Required Dex", "—", "35", "—"), rows)
        self.assertNotIn("PoB2", compare(old, new, english, {"ColdResist": 12})[0])
        self.assertIn("нужни 35", compare(old, new, lambda bg, en: bg, stats)[0])
        self.assertNotIn("PoB2", compare(old, new, english)[0])

    def test_uncertain(self):
        for value in ("", "noise", BOW*2, BOW*400):
            self.assertFalse(compare(value, BOW, english)[1])
        self.assertFalse(compare(BOW, BOW.replace("Bows", "Axes"), english)[1])
        for text in (BOW.replace("1-3", "unknown"), BOW+"Cold Damage: 5-7",
                     BOW+"Unknown Damage: 2-4", "Attacks per Second: 1"):
            self.assertNotIn("Weapon DPS", parse_item(text).stats)
