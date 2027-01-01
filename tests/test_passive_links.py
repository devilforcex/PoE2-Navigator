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
    def test_route_prefixes(self):
        def url(nodes, character=2):
            return link("".join(f"{n:04x}0000" for n in nodes), len(nodes), character)

        for path in ([63888, 9275, 5704, 62166, 19337], [35901, 62464, 17854],
                     [63888, 26068, 37389, 28061, 35878, 50884]):
            for patch in ("0_5", "1_0"):
                for i in range(1, len(path)):
                    for lang in (0, 1):
                        result = review(url(path[:i]), url(path), lambda bg, en: (bg, en)[lang], patch)
                        self.assertIn(f"#{path[i-1]} → #{path[i]}", result)

        def en(bg, english):
            return english

        current, target = url([35901]), url([35901, 62464, 17854])
        for a, b, version in [(current, target, None), (current, target, "future"),
                              (current, url([35901, 17854]), "1_0"),
                              (url([35901, 17854]), target, "1_0"),
                              (link("8c3d000101", character=2), target, "1_0"),
                              (url([35901], 3), url([35901, 62464, 17854], 3), "1_0"),
                              (target, target, "1_0")]:
            self.assertNotIn("Escape Velocity", review(a, b, en, version))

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
