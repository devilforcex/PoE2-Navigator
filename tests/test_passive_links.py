import base64
import struct
import unittest

from navigator.passive_links import decode, review

ROOT = "https://pathofexile2.com/game/passive-skill-tree/"
EXAMPLE = ROOT + "AAAABwoAAAXO9AAArTcAAjpP1-wAAjpPNGMAAjpPvEYAAA=="


def link(body, count=1, character=10, version=7):
    raw = struct.pack(">IBBH", version, character, 0, count) + bytes.fromhex(body)
    return ROOT + base64.urlsafe_b64encode(raw).decode()


class PassiveLinks(unittest.TestCase):
    def test_reference(self):
        tree = decode(EXAMPLE)
        self.assertEqual(tree, decode(EXAMPLE.rstrip("=")))
        self.assertEqual((tree.character, tree.ascendancy, len(tree.nodes)), (10, 0, 5))
        self.assertEqual(tree.nodes[0xad37], (None, 0x3a4f))

    def test_compare(self):
        a = link("0001000301000200030000", 2)
        b = link("000100010200040000", 2)
        for lang in (0, 1):
            def t(bg, en):
                return (bg, en)[lang]
            self.assertIn("#3", review(a, "", t))
            result = review(a, b, t)
            self.assertIn("#4", result)
            self.assertIn("#3", result)
            self.assertIn("→ #1", result)
            self.assertNotIn("#", review(a, link("", 0, 1), t))

    def test_invalid(self):
        for value in (EXAMPLE + "?x", EXAMPLE.replace(".com", ".com.invalid"), link(""),
                      link("00010004"), link("00010003"), link("0001000000"),
                      link("0001000000010000", 2), link("", 0, version=6), ROOT + "a"*20000):
            with self.assertRaises(ValueError):
                decode(value)
