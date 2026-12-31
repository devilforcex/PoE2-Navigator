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

    def test_uncertain(self):
        for value in ("", "noise", BOW*2, BOW*400):
            self.assertFalse(compare(value, BOW, english)[1])
        self.assertFalse(compare(BOW, BOW.replace("Bows", "Axes"), english)[1])
        for text in (BOW.replace("1-3", "unknown"), BOW+"Cold Damage: 5-7",
                     BOW+"Unknown Damage: 2-4", "Attacks per Second: 1"):
            self.assertNotIn("Weapon DPS", parse_item(text).stats)
