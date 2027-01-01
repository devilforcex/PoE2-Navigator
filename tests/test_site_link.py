import base64
import json
import unittest

from navigator.site_link import MAX_HANDOFF, SITE, profile_url


class SiteLinkTest(unittest.TestCase):
    def test_roundtrip_unicode_and_fragment(self):
        doc = {"format": "poe2-navigator-profile", "version": 1, "name": "Герой 🧭",
               "progress": {"active": ["altars"]}, "build": None}
        url = profile_url(doc)
        self.assertTrue(url.startswith(SITE + "#navigator-profile="))
        value = url.split("=", 1)[1]
        self.assertNotIn("+", value)
        self.assertNotIn("/", value)
        raw = base64.urlsafe_b64decode(value + "=" * (-len(value) % 4))
        self.assertEqual(json.loads(raw), doc)

    def test_limit_is_utf8_bytes(self):
        with self.assertRaises(ValueError):
            profile_url({"name": "я" * MAX_HANDOFF})
        with self.assertRaises(ValueError):
            profile_url({"value": float("nan")})
