import base64
import json
import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from urllib.error import HTTPError
import zlib

from navigator.builds import MAX_XML, parse_build
from navigator.advice import precision_path, route_options, ranger_review, socket_review, stat_review
from navigator.core import Journal
from navigator.hud import HudSettings
from navigator.profiles import profile_document, read_document
from navigator.sources import fetch_build, share_link


XML = '<PathOfBuilding2><Build className="Ranger" ascendClassName="Deadeye" level="23"/></PathOfBuilding2>'


class BuildTest(unittest.TestCase):
    def test_same_name_and_empty_slots(self):
        from navigator.builds import build_changes
        xml = """<PathOfBuilding2><Build className="Ranger"/>
        <Items activeItemSet="1"><Item id="2">Rarity: RARE
        Test Bow
        Unique ID: 12345
        Sockets: S
        Rune: None
        +15 to Dexterity
        +15 to Dexterity
        +8% to Cold Resistance while moving</Item>
        <ItemSet id="1"><Slot name="Weapon 1" itemId="2"/></ItemSet></Items>
        </PathOfBuilding2>"""
        def diff(new, old=xml):
            return "\n".join(build_changes(parse_build(old), parse_build(new), lambda bg, en: en))

        updated = xml.replace("12345", "999").replace("None", "Lesser Iron Rune").replace(
            "+15", "+20", 1).replace("+8%", "+9%")
        changes = diff(updated)
        for expected in ("Weapon 1 · Test Bow", "− +15 to Dexterity", "+ +20 to Dexterity",
                         "− Rune: None", "+ Rune: Lesser Iron Rune",
                         "+ +9% to Cold Resistance while moving"):
            self.assertIn(expected, changes)
        self.assertNotIn("Unique ID", changes)
        self.assertEqual(changes.count("− +15"), 1)
        empty = xml.replace('itemId="2"', 'itemId="0"')
        self.assertIn("Test Bow → —", diff(empty))
        self.assertIn("— → Test Bow", diff(xml, empty))
        self.assertIn("missing from one import", diff(XML))
        self.assertIn("ambiguous data", diff(xml.replace('itemId="2"', 'itemId="7"')))
        self.assertIn("ambiguous data", diff(xml.replace("</ItemSet>", '<Slot name="Weapon 1" itemId="2"/></ItemSet>')))
        self.assertNotIn("Test Bow", diff(xml.replace("12345", "88888")))

    def test_build_history(self):
        from navigator.core import ROOT
        with tempfile.TemporaryDirectory(dir=ROOT) as folder:
            path = Path(folder) / "build.sqlite"
            j = Journal(path)
            key = j.create_profile("Ranger", xml=XML)
            j.save_progress({"lute"}, {"altars"}, True)
            before = j.profiles.get(key)["progress"]
            updated = XML.replace('level="23"', 'level="25"')
            self.assertTrue(j.profiles.update_build(key, updated))
            self.assertFalse(j.profiles.update_build(key, updated))
            j.close()
            j = Journal(path)
            try:
                self.assertEqual(j.profiles.get(key)["progress"], before)
                self.assertEqual(j.profiles.get(key)["xml"], updated)
                self.assertTrue(j.profiles.undo_build(key))
                self.assertEqual(j.profiles.get(key)["xml"], XML)
                self.assertFalse(j.profiles.undo_build(key))
                self.assertTrue(j.undo_progress())
                self.assertFalse(j.done)
                j.profiles.update_build(key, updated)
                j.profiles.delete(key)
                self.assertFalse(j.profiles.can_undo_build(key))
            finally:
                j.close()

    def test_build_changes(self):
        from navigator.builds import build_changes
        xml = """<PathOfBuilding2><Build className="Ranger" level="23">
        <PlayerStat stat="Life" value="210"/></Build>
        <Tree activeSpec="1"><Spec nodes="63888" treeVersion="1_0"/></Tree>
        <Items activeItemSet="1"><Item id="2">Old Bow</Item>
        <ItemSet id="1"><Slot name="Weapon 1" itemId="2"/></ItemSet></Items>
        </PathOfBuilding2>"""
        new = xml.replace("210", "240").replace("63888", "63888,9275").replace("Old Bow", "New Bow")
        for language in (0, 1):
            changes = build_changes(parse_build(xml), parse_build(new), lambda bg, en: (bg, en)[language])
            self.assertIn("Life · 210 → 240 (+30)", changes)
            self.assertIn("Weapon 1 · Old Bow → New Bow", changes)
            self.assertIn("9275", str(changes))
    def test_selected_armour_runes(self):
        xml = """<PathOfBuilding2><Build>
        <PlayerStat stat="FireResist" value="15"/><PlayerStat stat="ColdResist" value="24"/>
        <PlayerStat stat="LightningResist" value="8"/></Build>
        <Items activeItemSet="2">
        <Item id="4">Rarity: RARE
        Test Armour
        Sockets: S S
        Rune: Lesser Iron Rune
        Rune: None</Item>
        <ItemSet id="1"><Slot name="Boots" itemId="4"/></ItemSet>
        <ItemSet id="2"><Slot name="Body Armour" itemId="4"/></ItemSet></Items></PathOfBuilding2>"""
        def review(text, lang=1):
            return " ".join(socket_review(parse_build(text).overview(), lambda bg, en: (bg, en)[lang]))
        for lang in (0, 1):
            result = review(xml, lang)
            for value in ("Body Armour", "1/2", "Lesser Iron Rune", "Lesser Storm Rune"):
                self.assertIn(value, result)
            self.assertNotIn("Boots", result)
        tie = review(xml.replace('"15"', '"8"'))
        self.assertIn("Lesser Desert Rune / Lesser Storm Rune", tie)
        for other in (xml.replace("Body Armour", "Weapon 1"), xml.replace("None", "Used"),
                      xml.replace("Rune: None", ""), xml.replace("S S", "J J"),
                      xml.replace("S S", "S"), xml.replace("ColdResist", "Other"),
                      xml.replace('"15"', '"8"').replace('"24"', '"8"')):
            self.assertNotIn("Lesser Storm Rune", review(other))
        self.assertIn("unknown", review(xml.replace("Rune: None", "")))

    def test_alternative_routes(self):
        import json
        from navigator.core import ROOT
        routes = json.loads((ROOT / "data/ranger.json").read_text(encoding="utf8"))["routes"]

        def options(nodes, version="1_0", specialised=False, lang=1):
            tree = dict(nodes=set(nodes), version=version, specialised=specialised)
            return list(route_options(tree, routes, lambda bg, en: (bg, en)[lang]))

        for version in ("0_4", "0_5", "1_0"):
            for lang in (0, 1):
                for path in ([63888, 26068, 37389, 28061, 35878, 50884], [35901, 62464, 17854]):
                    for i in range(1, len(path)):
                        self.assertIn(f"#{path[i]}", options(path[:i], version, lang=lang)[0])
                    self.assertFalse(options(path, version))
        self.assertFalse(options([63888, 37389]))
        self.assertFalse(options([35901, 17854]))
        self.assertFalse(options([63888], "future"))
        self.assertFalse(options([35901], specialised=True))
        self.assertEqual(len(options([63888, 35901])), 2)

    def test_selected_tree_route(self):
        def overview(nodes, version="0_5", child=""):
            xml = f"""<PathOfBuilding2><Build/><Tree activeSpec="2">
            <Spec nodes="63888,9275,5704,62166,19337" treeVersion="0_5"/>
            <Spec nodes="{nodes}" treeVersion="{version}">{child}</Spec>
            </Tree></PathOfBuilding2>"""
            return parse_build(xml).overview()["tree"]
        for language in (0, 1):
            def tr(bg, en):
                return (bg, en)[language]
            for version in ("0_4", "0_5", "1_0"):
                self.assertIn("#62166", precision_path(overview("5704,63888,9275", version), tr))
                self.assertIn("#19337", precision_path(overview("5704,63888,9275,62166", version), tr))
            for tree in (overview("63888,5704"), overview("63888", "1_1"),
                         overview("63888", child='<WeaponSet1 nodes="63888"/>'),
                         overview("63888,63888"), overview("63888,?"),
                         overview("63888,9275,5704,62166,19337"), None):
                self.assertNotIn("#", precision_path(tree, tr))

    def test_saved_player_stats(self):
        xml = """<PathOfBuilding2><Build>
        <PlayerStat stat="FireResist" value="28"/><PlayerStat stat="ColdResist" value="27"/>
        <PlayerStat stat="LightningResist" value="-3.5"/><PlayerStat stat="ChaosResist" value="-10"/>
        <PlayerStat stat="Life" value="nan"/><PlayerStat stat="SpiritUnreserved" value="0"/>
        <PlayerStat stat="Other" value="50"/></Build></PathOfBuilding2>"""
        view = parse_build(xml).overview()
        self.assertNotIn("Life", view["stats"])
        self.assertNotIn("Other", view["stats"])
        self.assertEqual(view["stats"]["SpiritUnreserved"], 0)
        for lang in (0, 1):
            self.assertIn("LightningResist (-3.5%)", stat_review(view, lambda bg, en: (bg, en)[lang])[-1])
        conflict = xml.replace("</Build>", '<PlayerStat stat="ColdResist" value="9"/></Build>')
        view = parse_build(conflict).overview()
        self.assertNotIn("ColdResist", view["stats"])
        self.assertNotIn("Lowest", " ".join(stat_review(view, lambda bg, en: en)))

    def test_reference_review(self):
        xml = """<PathOfBuilding2><Build className="Ranger" level="15"/>
        <Skills activeSkillSet="1"><SkillSet id="1">
        <Skill removed="true"><Gem nameSpec="Lightning Rod"/></Skill>
        <Skill><Gem nameSpec="Lightning Arrow" level="5"/>
        <Gem nameSpec="Innervate" level="bad"/><Gem nameSpec="Elemental Armament I" enabled="0"/></Skill>
        <Skill><Gem nameSpec="Elemental Armament I"/></Skill>
        </SkillSet></Skills></PathOfBuilding2>"""
        build = parse_build(xml)
        view = build.overview()
        self.assertEqual(view["gem_levels"], [("5", None), (None,)])
        self.assertNotIn(("Lightning Rod",), view["skills"])
        for language, marker in ((0, "До ниво 15"), (1, "Through level 15")):
            def tr(bg, en):
                return (bg, en)[language]
            notes = " ".join(ranger_review(build, view, tr))
            for label in (marker, "Lightning Rod", "Elemental Armament I"):
                self.assertIn(label, notes)
            self.assertNotIn("Innervate", notes)
            for other in (xml.replace("Ranger", "Warrior"), xml.replace("Lightning Arrow", "Other"),
                          xml.replace('activeSkillSet="1"', 'activeSkillSet="2"')):
                alt = parse_build(other)
                self.assertFalse(ranger_review(alt, alt.overview(), tr))
        for level, phrase in (("16", "After level 15"), ("?", "Level unknown")):
            alt = parse_build(xml.replace('level="15"', f'level="{level}"'))
            self.assertIn(phrase, " ".join(ranger_review(alt, alt.overview(), lambda bg, en: en)))

    def test_partial_review(self):
        groups = '<Skill><Gem nameSpec="Lightning Arrow"/></Skill>' * 21
        build = parse_build(XML.replace("</PathOfBuilding2>",
                                f"<Skills><SkillSet>{groups}</SkillSet></Skills></PathOfBuilding2>"))
        notes = " ".join(ranger_review(build, build.overview(), lambda bg, en: en))
        self.assertIn("20 groups", notes)
        self.assertNotIn("Lightning Rod", notes)

    def test_round_trip(self):
        build = parse_build(XML)
        self.assertEqual((build.character_class, build.ascendancy, build.level), ("Ranger", "Deadeye", 23))
        self.assertEqual(parse_build(build.code()), build)

    def test_selected_build_overview(self):
        xml = """<PathOfBuilding2><Build className="Ranger" level="23"/>
        <Skills activeSkillSet="2"><SkillSet id="1"><Skill><Gem nameSpec="Other"/></Skill></SkillSet>
        <SkillSet id="2"><Skill><Gem nameSpec="Lightning Arrow"/><Gem nameSpec="Innervate"/></Skill>
        <Skill enabled="false"><Gem nameSpec="Disabled"/></Skill></SkillSet></Skills>
        <Items activeItemSet="1"><Item id="4">Rarity: RARE
        Test Bow
        Dualstring Bow</Item><ItemSet id="1"><Slot name="Weapon 1" itemId="4"/></ItemSet></Items>
        <Tree activeSpec="2"><Spec nodes="1"/><Spec nodes="1,2,3"/></Tree></PathOfBuilding2>"""
        view = parse_build(xml).overview()
        self.assertEqual(view["skills"], [("Lightning Arrow", "Innervate")])
        self.assertEqual(view["equipment"], [("Weapon 1", "Test Bow")])
        self.assertEqual(view["tree_nodes"], 3)

    def test_invalid_inputs_and_limits(self):
        bomb = base64.urlsafe_b64encode(zlib.compress(b"x" * (MAX_XML + 1))).decode()
        trailing = base64.urlsafe_b64encode(zlib.compress(XML.encode()) + b"extra").decode()
        for value in ("not a code", "<PathOfBuilding><Build/></PathOfBuilding>",
                      '<!DOCTYPE x [<!ENTITY x "a">]><PathOfBuilding2><Build/></PathOfBuilding2>',
                      "<PathOfBuilding2/>", bomb, trailing):
            with self.subTest(value=value[:30]), self.assertRaises(ValueError):
                parse_build(value)

    def test_allowlist_and_no_ssrf(self):
        cases = {
            "https://maxroll.gg/poe2/pob/abc123?utm_source=x": "https://maxroll.gg/poe2/api/pob/abc123",
            "https://pobb.in/Ab_c-1": "https://pobb.in/pob/Ab_c-1",
            "https://pob.codes/b/abc": "https://api.pob.codes/abc/raw",
            "https://poe2db.tw/pob/abc": "https://poe2db.tw/pob/abc/raw",
            "https://pastebin.com/AbC123": "https://pastebin.com/raw/AbC123",
            "https://rentry.co/example": "https://rentry.co/paste/example/raw",
        }
        for url, endpoint in cases.items():
            self.assertEqual(share_link(url).endpoint, endpoint)
        for url in ("http://pobb.in/a", "https://pobb.in.evil.test/a", "https://pobb.in@127.0.0.1/a",
                    "https://pobb.in:444/a", "https://pobb.in/%2e%2e/a", "file:///etc/passwd",
                    "https://maxroll.gg/poe2/build-guides/foo", "https://mobalytics.gg/poe-2/builds/foo",
                    "https://poe.ninja/poe2/pob/foo"):
            with self.subTest(url=url), self.assertRaises(ValueError):
                share_link(url)

    def test_network_failure_is_not_retried(self):
        with patch("navigator.sources.build_opener") as opener:
            opener.return_value.open.side_effect = HTTPError("https://pobb.in/pob/a", 403, "Forbidden", {}, None)
            with self.assertRaisesRegex(ValueError, "403"):
                fetch_build("https://pobb.in/a")
            opener.return_value.open.assert_called_once()


class ProfileTest(unittest.TestCase):
    def test_migration_and_isolation(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "legacy.sqlite"
            db = sqlite3.connect(path)
            db.executescript("CREATE TABLE prefs(key TEXT PRIMARY KEY,value TEXT);"
                             "CREATE TABLE done(id TEXT PRIMARY KEY);"
                             "INSERT INTO done VALUES('lute');"
                             "INSERT INTO prefs VALUES('active','[\"altars\"]');"
                             "INSERT INTO prefs VALUES('altars','2');")
            db.close()
            j = Journal(path)
            self.assertEqual((j.done, j.active, j.get("altars")), ({"lute"}, {"altars"}, "2"))
            second = j.create_profile("Ranger", xml=XML, source="https://pobb.in/abc")
            self.assertFalse(j.done)
            self.assertEqual(j.get("altars"), "0")
            j.toggle()
            j.put("altars", 3)
            j.switch_profile("default")
            self.assertEqual((j.done, j.get("altars")), ({"lute"}, "2"))
            j.switch_profile(second)
            self.assertEqual((j.done, j.get("altars")), ({"altars"}, "3"))
            j.close()
            j = Journal(path)
            self.assertEqual((j.profile_id, j.profile_name), (second, "Ranger"))
            self.assertEqual(j.profiles.get(second)["xml"], XML)
            j.close()

    def test_backup_round_trip_and_validation(self):
        j = Journal(":memory:")
        self.addCleanup(j.close)
        key = j.create_profile("Ranger", xml=XML, source="https://pobb.in/abc")
        j.toggle()
        data = profile_document(j.profiles.get(key), set(j.ids))
        parsed = read_document(json.dumps(data), set(j.ids))
        self.assertEqual(parsed["xml"], XML)
        self.assertEqual(parsed["progress"]["done"], ["altars"])
        self.assertEqual(parsed["source"], "https://pobb.in/abc")
        data["progress"]["done"] = ["missing"]
        with self.assertRaises(ValueError):
            read_document(json.dumps(data), set(j.ids))
        data["version"] = 999
        with self.assertRaises(ValueError):
            read_document(json.dumps(data), set(j.ids))

    def test_unique_names_and_delete(self):
        j = Journal(":memory:")
        self.addCleanup(j.close)
        key = j.create_profile("Ranger")
        with self.assertRaises(ValueError):
            j.profiles.create("ranger")
        j.profiles.delete(key)
        j.switch_profile(j.profiles.current())
        self.assertEqual(j.profile_id, "default")
        with self.assertRaises(ValueError):
            j.profiles.delete("default")

    def test_undo_restores_previous_status_per_profile(self):
        j = Journal(":memory:")
        self.addCleanup(j.close)
        j.save_progress(set(), {"altars"}, False)
        j.toggle()
        self.assertEqual(j.done, {"altars"})
        j.put("altars", 2)
        other = j.create_profile("Other")
        self.assertFalse(j.undo_progress())
        j.switch_profile("default")
        self.assertTrue(j.undo_progress())
        self.assertEqual((j.done, j.active, j.get("altars")), (set(), {"altars"}, "2"))
        self.assertFalse(j.undo_progress())
        j.switch_profile(other)
        self.assertFalse(j.active)

    def test_hud_settings(self):
        config = HudSettings.load('{"corner":"bottom-right","scale":1.4,"opacity":75,"compact":true}')
        self.assertEqual(HudSettings.load(config.dump()), config)
        self.assertEqual(HudSettings.load("not json"), HudSettings())
        clipped = HudSettings.load('{"scale":99,"opacity":1,"corner":"invalid"}')
        self.assertEqual((clipped.scale, clipped.opacity), (1.5, 55))


if __name__ == "__main__":
    unittest.main()
