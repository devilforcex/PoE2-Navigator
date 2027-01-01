import base64
import importlib.util
import os
from pathlib import Path
import sqlite3
import subprocess
import tempfile
import time
import unittest
from unittest.mock import patch

from navigator.core import Journal, ROOT, ZoneTail, zone_line
from navigator.vision import locate, read_words
from navigator import windows
from install import validate

os.environ["QT_QPA_PLATFORM"] = "offscreen"
GUI = all(importlib.util.find_spec(m) for m in ["cv2", "numpy", "PySide6"])


def fixture():
    body = (ROOT / "tests/ocr_fixture.ps1").read_text(encoding="utf-8")
    return base64.b64decode(subprocess.check_output(
        ["powershell.exe", "-NoProfile", "-NonInteractive", "-Command", body]))


class CoreTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(dir=ROOT)
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name)

    def test_log_codes(self):
        self.assertEqual(zone_line('2026 [DEBUG Client 123] Generating level 11 area "G1_12" with seed 42'), "Freythorn")
        self.assertEqual(zone_line('You have entered Hunting Grounds.'), "Hunting Grounds")
        self.assertEqual(zone_line('Generating level 27 area "G2_2"'), "Traitor's Passage")
        self.assertIsNone(zone_line('[INFO Client 43] #User: You have entered Freythorn.'))
        self.assertIsNone(zone_line('[INFO Client 43] #User: [INFO Client 1] You have entered Freythorn.'))

    def test_tail_and_truncation(self):
        f = self.path / "Client.txt"
        tail = ZoneTail(f)
        self.assertEqual(tail.poll(), "")
        f.write_bytes(b'Generating level 15 area "G1_town"\nYou have ent')
        self.assertEqual(tail.poll(), "Clearfell Encampment")
        with f.open("ab") as stream:
            stream.write(b"ered Freythorn.\n")
        self.assertEqual(tail.poll(), "Freythorn")
        self.assertEqual(tail.poll(), "Freythorn")
        f.write_bytes(b"You have entered Clearfell.\n")
        self.assertEqual(tail.poll(), "Clearfell")

    def test_zone_rotation_and_partial_chat(self):
        f = self.path / "Client.txt"
        tail = ZoneTail(f)
        f.write_bytes(b'Generating level 1 area "G1_2"\n[INFO Client 1] #Chat: You have entered Freythorn.\n')
        self.assertEqual(tail.poll(), "Clearfell")
        replacement = self.path / "next.txt"
        replacement.write_bytes(b'You have entered Freythorn.\n' + b'x' * 200)
        replacement.replace(f)
        self.assertEqual(tail.poll(), "Freythorn")
        fragment = b"You have entered Clearfell.\n"
        with f.open("ab") as out:
            out.write(b"\n[INFO Client 2] #Chat: " + fragment + b"x" * (2_000_000-len(fragment)))
        self.assertEqual(tail.poll(), "")
        with f.open("ab") as out:
            out.write(b'\nYou have entered Freythorn.\nGenerating level 3 area "G1_2"\n')
        self.assertEqual(tail.poll(), "Clearfell")

    def test_content(self):
        j = Journal(":memory:")
        self.addCleanup(j.close)
        self.assertEqual(len(j.act_ids), 24)
        self.assertEqual(j.quest["id"], "altars")
        self.assertEqual(j.targets("Clearfell Encampment"), ["Waypoint"])
        for q in j.items:
            self.assertTrue(q["bg"] and q["en"] and (q["targets"]["*"] or q.get("manual_targets") or q["kind"] == "event"))
            if q["boss"]:
                self.assertTrue(q["boss"]["en"] and q["boss"]["bg"])
        self.assertEqual(len({(q["act"], q["title"]) for q in j.items}), 43)

    def test_change_only_follow_and_undo(self):
        file = self.path / "follow.sqlite"
        j = Journal(file)
        active = {"altars", "lute"}
        j.save_progress(set(), active, True)
        j.save_progress(set(), active, True, follow="lute")
        j.close()
        reopened = Journal(file)
        self.addCleanup(reopened.close)
        self.assertEqual(reopened.quest["id"], "lute")
        self.assertTrue(reopened.undo_progress())
        self.assertEqual(reopened.quest["id"], "altars")
        self.assertEqual(reopened.active, active)

    def test_preview_identity(self):
        from navigator.core import preview_id
        code = self.path / "main.py"
        code.write_bytes(b"first\n")
        initial = preview_id(self.path)
        code.write_bytes(b"first\r\n")
        (self.path / "journal.sqlite").write_bytes(b"synthetic")
        self.assertEqual(preview_id(self.path), initial)
        (self.path / "data").mkdir()
        (self.path / "data/act2.json").write_bytes(b"[]")
        self.assertNotEqual(preview_id(self.path), initial)

    def test_manual_act_reopen(self):
        file = self.path / "manual.sqlite"
        j = Journal(file)
        j.auto_act = False
        j.select(j.act_index(2))
        j.close()
        reopened = Journal(file)
        self.addCleanup(reopened.close)
        self.assertFalse(reopened.auto_act)
        self.assertEqual(reopened.quest["act"], 2)

    def test_act_progress(self):
        j = Journal(self.path / "acts.sqlite")
        self.addCleanup(j.close)
        j.save_progress({"lute"}, {"altars", "a2_water"}, True)
        j.select(j.act_index(2))
        self.assertEqual(j.pending(), {"a2_water"})
        self.assertEqual(j.quest["id"], "a2_water")
        j.toggle()
        self.assertFalse(j.pending())
        j.select(j.act_index(1))
        self.assertEqual(j.pending(), {"altars"})
        self.assertEqual(j.done, {"lute", "a2_water"})

    def test_progress(self):
        file = self.path / "test.sqlite"
        j = Journal(file)
        j.toggle()
        j.select(j.index+1)
        self.assertEqual(j.quest["id"], "lute")
        j.put("lang", "en")
        j.put("altars", 2)
        j.close()
        j = Journal(file)
        self.addCleanup(j.close)
        self.assertEqual((j.quest["id"], j.done, j.get("lang"), j.get("altars")), ("lute", {"altars"}, "en", "2"))
        j.select(j.ids.index("altars"))
        j.toggle()
        self.assertFalse(j.done)
        j.select(-1)
        j.select(j.index+1)
        self.assertEqual(j.index, 0)

    def test_pending_navigation(self):
        path = self.path / "progress.sqlite"
        j = Journal(path)
        j.save_progress({"lute"}, {"forge", "altars"}, False)
        self.assertEqual(j.ids[j.next_index()], "forge")
        j.select(j.next_index())
        self.assertEqual(j.ids[j.next_index(-1)], "altars")
        j.save_progress({"lute"}, {"altars"}, True)
        j.close()
        j = Journal(path)
        self.addCleanup(j.close)
        self.assertEqual(j.quest["id"], "altars")
        self.assertEqual(j.pending(), {"altars"})
        self.assertEqual(j.done, {"lute"})
        j.toggle()
        self.assertFalse(j.pending())
        self.assertEqual(j.next_index(), j.index)
        j.toggle()
        self.assertEqual(j.done, {"lute"})

    def test_title_matching(self):
        from navigator.vision import visible_titles
        words = [dict(x=i*40,y=12,w=35,h=15,text=text) for i,text in enumerate(["THE","Lost","Lute"])]
        titles = ["The Lost Lute", "The Hunt Begins"]
        self.assertEqual(visible_titles(words*2, titles), {"The Lost Lute"})
        words[-1]["y"] += 50
        self.assertFalse(visible_titles(words, titles))

    def test_ocr(self):
        words = read_words(fixture())
        self.assertTrue(all(isinstance(word["line"], int) for word in words))
        label, angle = locate(words, 900, 520, ["Ritual Altar"])
        self.assertEqual(label, "Ritual Altar")
        self.assertTrue(-180 < angle < -90)
        for target, low in [("Mawdun Mine", -90), ("The Lost City", 90), ("The Bone Pits", 0)]:
            label, angle = locate(words, 900, 520, [target])
            self.assertEqual(label, target)
            self.assertTrue(low < angle < low + 90)
        self.assertEqual(locate(words, 900, 520, ["Mawdun Mine", "The Bone Pits"]), "ambiguous")
        self.assertIsNone(locate(words, 900, 520, ["The King in the Mists"]))

    def test_ocr_line_boundaries(self):
        from navigator.vision import visible_titles
        def word(text, x, line):
            return dict(text=text, x=x, y=245, w=40, h=10, line=line)
        labels = ["Mawdun Mine"]
        pair = [word("Mawdun", 610, 0), word("Mine", 660, 1)]
        self.assertIsNone(locate(pair, 900, 500, labels))
        self.assertFalse(visible_titles(pair, labels))
        pair[1]["line"] = 0
        self.assertEqual(locate(pair, 900, 500, labels), ("Mawdun Mine", 0))
        self.assertEqual(visible_titles(pair, labels), set(labels))

    def test_single_label_with_symbols_and_aliases(self):
        def word(text, x):
            return dict(text=text, x=x, y=245, w=40, h=10)
        words = [word("*", 560), word("The", 610), word("Lost", 660),
                 word("City", 710), word("!", 760)]
        labels = ["The Lost City", "Lost City"]
        self.assertEqual(locate(words, 900, 500, labels), ("The Lost City", 0))
        self.assertEqual(locate(words + [word("Lost", 50), word("City", 100)],
                                900, 500, labels), "ambiguous")

    def test_uncertain_targets(self):
        words = [dict(x=x,y=245,w=40,h=10,text="Finn") for x in (20, 630)]
        self.assertEqual(locate(words, 900, 500, ["Finn"]), "ambiguous")
        self.assertIsNone(locate(words, 900, 500, ["Fin"]))
        self.assertEqual(locate([dict(x=430,y=245,w=40,h=10,text="Finn")], 900, 500, ["Finn"]), "centre")
        words[0]["text"] = "Una"
        self.assertEqual(locate(words, 900, 500, ["Finn"]), ("Finn", 0))
        self.assertEqual(locate(words, 900, 500, ["Finn", "Una"]), "ambiguous")

    def test_scaled_edges_and_centre_threshold(self):
        for scale in (1, 1.5, 2):
            def word(x, y, text):
                return dict(x=x*scale, y=y*scale, w=40*scale, h=10*scale, text=text)

            def match(words):
                return locate(words, 1000*scale, 1000*scale, ["Ritual Altar"])

            for x, angle in ((0, 180), (910, 0)):
                pair = [word(x, 495, "Ritual"), word(x+50, 495, "Altar")]
                self.assertEqual(match([word(200, 30, "Other"), *pair]), ("Ritual Altar", angle))
                self.assertIsNone(match([pair[0], word(x+50, 510, "Altar")]))
            self.assertEqual(match([word(507, 495, "RitualAltar")]), "centre")
            self.assertEqual(match([word(508, 495, "RitualAltar")]), ("Ritual Altar", 0))

    def test_crop_and_titles(self):
        x, y, w, h = windows.crop_size(1920, 1080)
        self.assertEqual((2*x+w, 2*y+h), (1920, 1080))
        with patch.object(windows, "title", lambda hwnd, buf, size: setattr(buf, "value", "Other app")):
            self.assertIsNone(windows.game_window())

    def test_refuse_c(self):
        with self.assertRaises(SystemExit):
            validate(Path(r"C:\project"))

    def test_no_game_input(self):
        src = (ROOT / "navigator/windows.py").read_text(encoding="utf-8")
        self.assertEqual(src.count("if not copy("), 1)
        for token in ("SendInput", "WriteProcessMemory", "ReadProcessMemory", "OpenProcess", "keybd_event"):
            self.assertNotIn(token, src)


@unittest.skipUnless(GUI, "Needs project environment on D:")
class GuiTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from PySide6.QtWidgets import QApplication
        cls.app = QApplication.instance() or QApplication([])

    def poll_zone(self, c):
        from PySide6.QtTest import QTest
        c.poll()
        deadline = time.monotonic() + 3
        while c.polling is not None and time.monotonic() < deadline:
            QTest.qWait(10)
        self.assertIsNone(c.polling)

    def test_act2_bearings(self):
        from navigator.ui import Controller
        c = Controller(":memory:")
        self.addCleanup(c.close)
        c.choose(c.j.ids.index("a2_trail"))
        for code, label in [("G2_10_1", "Mawdun Mine"), ("G2_10_2", "Rudja"),
                            ("G2_3a", "Jamanra"), ("G2_12", "Dreadnought Vanguard")]:
            c.zone = zone_line(f'Generating level 21 area "{code}"')
            self.assertEqual(c.targets(), [label])
            for lang in ("bg", "en"):
                self.assertTrue(c.j.quest["guidance"][c.zone][lang])

    def test_act2_unconfirmed_objectives_skip_capture(self):
        from navigator.ui import Controller
        c = Controller(":memory:")
        self.addCleanup(c.close)
        for key in ("a2_the_forgotten_prisoner", "a2_back_in_the_bottle"):
            for c.lang in ("bg", "en"):
                with self.subTest(key=key, lang=c.lang):
                    c.choose(c.j.ids.index("a2_pass"))
                    c.select_target("Checkpoint")
                    c.choose(c.j.ids.index(key))
                    self.assertEqual(c.targets(), [])
                    self.assertIn("журнала" if c.lang == "bg" else "journal", c.description())
                    with patch("navigator.ui.win.game_window") as window:
                        c.handle(6)
                        window.assert_not_called()
                    self.assertIn("F6", c.status())
                    self.assertFalse(c.j.done)

    def test_act2_area_variants(self):
        for name, codes in (("The Halani Gates", ("G2_3", "G2_3a", "G2_3s")),
                            ("Deshar", ("G2_8", "G2_8a"))):
            for code in codes:
                with self.subTest(code=code):
                    self.assertEqual(zone_line(f'Generating level 21 area "{code}"'), name)
                    self.assertEqual(zone_line(f"You have entered {name}."), name)

    def test_restart_releases_lock_before_launch(self):
        import main
        with patch.object(main, "QApplication") as app, patch.object(main, "QLockFile") as lock, \
                patch.object(main, "QSystemTrayIcon") as tray, patch.object(main, "Controller") as controller, \
                patch.object(main, "QProcess") as process, patch.object(main, "QMessageBox") as message:
            app.return_value.exec.return_value = 0
            tray.isSystemTrayAvailable.return_value = True
            controller.return_value.restart_requested = False
            self.assertEqual(main.main(), 0)
            process.startDetached.assert_not_called()
            controller.return_value.restart_requested = True

            def launch(exe, args, folder):
                lock.return_value.unlock.assert_called_once()
                self.assertEqual(exe, main.sys.executable)
                self.assertEqual(args, ["-B", "-E", "-s", str(ROOT / "main.py")])
                self.assertEqual(folder, str(ROOT))
                return False, 0

            process.startDetached.side_effect = launch
            self.assertEqual(main.main(), 1)
            message.warning.assert_called_once()

    def test_restart_requires_idle_controller(self):
        from navigator.ui import Controller
        c = Controller(":memory:")
        self.addCleanup(c.close)
        self.assertIn("0.1.1", c.tray.toolTip())
        with patch("navigator.ui.QApplication.quit") as quit_app:
            for flag in ("busy", "reviewing", "import_busy"):
                setattr(c, flag, True)
                c.restart()
                setattr(c, flag, False)
            quit_app.assert_not_called()
            self.assertFalse(c.restart_requested)
            c.restart()
            c.restart()
            quit_app.assert_called_once()
            self.assertTrue(c.restart_requested)

    def test_passage_landmark(self):
        from navigator.ui import Controller
        c = Controller(":memory:")
        self.addCleanup(c.close)
        c.set_act(2)
        for c.lang in ("bg", "en"):
            c.select_target(None)
            self.assertIn("Hyenic Raiders", c.description())
            self.assertEqual(c.targets(), [])
            self.assertIn("F6", c.status())
            c.select_target("Checkpoint")
            self.assertEqual(c.targets(), ["Checkpoint"])
            self.assertIn("Checkpoint", c.description())
            c.select_target("The Ardura Caravan")
            self.assertIn("Sekhema Asala", c.description())
            self.assertEqual(c.targets(), ["The Ardura Caravan"])
            self.assertFalse(c.j.done)

    def test_act_startup(self):
        from navigator.ui import Controller
        c = Controller(":memory:")
        self.addCleanup(c.close)
        c.polling = c.tail = object()
        c.apply_zone(c.tail, "G2_1")
        self.assertEqual(c.j.quest["id"], "a2_pass")
        self.assertFalse(c.j.done)
        c.set_act(1)
        c.polling = c.tail
        c.apply_zone(c.tail, "Keth")
        self.assertEqual(c.j.quest["act"], 1)

    def test_act_transition_and_profile_override(self):
        from navigator.ui import Controller
        c = Controller(":memory:")
        self.addCleanup(c.close)
        c.tail = object()

        def enter(zone):
            c.polling = c.tail
            c.apply_zone(c.tail, zone)

        c.j.save_progress({"lute"}, {"altars"}, True)
        enter("Clearfell")
        c.reviewing = True
        enter("Vastiri Outskirts")
        self.assertEqual(c.j.quest["act"], 1)
        c.reviewing = False
        enter("Vastiri Outskirts")
        self.assertEqual(c.j.quest["act"], 2)
        self.assertFalse(c.j.pending())
        c.lang = "en"
        self.assertEqual(c.display_title(), "No active quests in this act")
        self.assertEqual(c.j.done, {"lute"})
        self.assertEqual(c.j.active, {"altars"})
        enter("Clearfell")
        self.assertEqual(c.j.quest["act"], 2)
        c.set_act(1)
        enter("Keth")
        self.assertEqual(c.j.pending(), {"altars"})
        original = c.j.profile_id
        c.change_profile(c.j.profiles.create("Second"))
        self.assertTrue(c.j.auto_act)
        enter("Keth")
        self.assertEqual(c.j.quest["act"], 1)
        c.change_profile(original)
        self.assertFalse(c.j.auto_act)
        c.set_act(None)
        self.assertEqual(c.j.quest["act"], 2)

    def test_zone_worker_switch(self):
        from navigator.ui import Controller
        from threading import Event
        from unittest.mock import Mock
        c = Controller(":memory:")
        self.addCleanup(c.close)
        started, release = Event(), Event()
        def delayed():
            started.set()
            release.wait(2)
            return "Clearfell"
        old = c.tail = Mock()
        old.poll.side_effect = delayed
        try:
            c.poll()
            self.assertTrue(started.wait(1))
            c.poll()
            c.tail = Mock()
            c.tail.poll.return_value = "Freythorn"
            c.poll()
            c.tail.poll.assert_not_called()
        finally:
            release.set()
        self.poll_zone(c)
        old.poll.assert_called_once()
        c.tail.poll.assert_called_once()
        self.assertEqual(c.zone, "Freythorn")
        self.assertEqual(c.generation, 1)

    def test_journal_ocr_full_phrase_only(self):
        from navigator.vision import visible_titles, label_spans
        words = [dict(text=text, x=i*50, y=0, w=45, h=20, line=1)
                 for i, text in enumerate(("Vimat", "Lies", "Sealed"))]
        titles = ["What Lies Sealed"]
        self.assertEqual(visible_titles(words, titles), set(titles))
        self.assertFalse(visible_titles(words[1:], titles))
        self.assertFalse(visible_titles(words, ["The Lost Lute"]))
        self.assertFalse(list(label_spans(words, titles)))
        words[-1]["line"] = 2
        self.assertFalse(visible_titles(words, titles))

    def test_scan_pipeline(self):
        import numpy as np
        import cv2
        from navigator.vision import analyse
        frame = cv2.imdecode(np.frombuffer(fixture(), dtype=np.uint8), cv2.IMREAD_COLOR)
        result = analyse(cv2.cvtColor(frame, cv2.COLOR_BGR2BGRA), ["Ritual Altar"])
        self.assertIsNotNone(result)
        self.assertEqual(result[0], "Ritual Altar")
        self.assertEqual(analyse(cv2.cvtColor(frame, cv2.COLOR_BGR2BGRA),
                                 ["Ritual Altar", "The Lost Lute"], journal=True), {"Ritual Altar"})

    def test_compact_empty_selection(self):
        from navigator.ui import Controller
        from navigator.hud import HudSettings
        c = Controller(":memory:")
        self.addCleanup(c.close)
        c.set_hud(HudSettings(compact=True))
        c.j.save_progress(set(c.j.ids), set(), True)
        for c.lang, title in (("bg", "Няма задачи за показване"), ("en", "No matching quests")):
            c.choose(c.j.index)
            self.assertEqual(c.display_title(), title)
            c.toggle_complete()
            self.assertEqual(c.j.done, set(c.j.ids))
            with patch.object(windows, "game_window") as focus:
                c.handle(6)
                focus.assert_not_called()
            c.choose(c.j.index, preview=True)
            self.assertEqual(c.display_title(), "✓ " + c.j.quest["title"])
            c.handle(7)
            self.assertEqual(c.display_title(), title)

    def test_altar_indicator_is_visible(self):
        from navigator.ui import Controller, GOLD, QColor
        from navigator.hud import HudSettings
        c = Controller(":memory:")
        self.addCleanup(c.close)
        c.zone = "Freythorn"
        for c.lang in ("bg", "en"):
            for scale in (.8, 1, 1.5):
                c.set_hud(HudSettings(scale=scale))
                for count in range(4):
                    c.set_count(count)
                    image = c.panel.grab().toImage()
                    from navigator.hud_paint import layout_size
                    base_w, base_h = layout_size(c.hud)
                    ratio = min(c.panel.width()/base_w, c.panel.height()/base_h) * image.devicePixelRatio()
                    for i in range(3):
                        from navigator.hud_paint import altar_segments
                        x, y = altar_segments(420)[i]
                        color = image.pixelColor(round((x+4)*ratio), round((y+2)*ratio))
                        self.assertEqual(color, QColor(GOLD if i < count else "#4b252a"))

    def test_overlay(self):
        from navigator.ui import Controller, Qt
        c = Controller(":memory:")
        self.addCleanup(c.close)
        c.populate()
        c.panel.show()
        self.assertTrue(c.panel.windowFlags() & Qt.WindowType.WindowTransparentForInput)
        for lang in ("bg", "en"):
            c.lang = lang
            for i in range(len(c.j.items)):
                c.choose(i)
                self.assertTrue(c.description())
                self.assertFalse(c.panel.grab().isNull())
        c.choose(c.j.ids.index("altars"))
        c.zone = "Freythorn"
        c.set_count(3)
        self.assertIn("Cultists", c.description())
        c.handle(8)
        self.assertIn("King", c.description())
        c.handle(7)
        self.assertFalse(c.boss)
        self.assertEqual(c.j.quest["id"], "lute")
        self.assertFalse(c.j.done)
        ticket = c.generation
        c.handle(9)
        c.finish(ticket, ("Finn", 160))
        self.assertIsNone(c.angle)
        self.assertFalse(c.panel.isVisible())
        c.handle(9)
        with patch.object(windows, "game_window", return_value=None), patch.object(windows, "snapshot") as grab:
            c.handle(6)
            grab.assert_not_called()
            self.assertEqual(c.message, "focus")

    def test_native_hotkey_dispatch(self):
        from navigator.ui import Actions
        import ctypes
        from unittest.mock import Mock
        owner = Mock()
        actions = Actions(owner)
        with patch.object(windows, "register", return_value=True) as register, patch.object(windows, "unregister") as release:
            actions.start()
            self.assertEqual(register.call_count, len(windows.KEYS))
            for key, n in windows.KEYS.items():
                register.assert_any_call(None, key, 0x4000, 0x70+n-1)
                msg = ctypes.wintypes.MSG()
                msg.message, msg.wParam = windows.HOTKEY, key
                handled, _ = actions.nativeEventFilter(b"windows_dispatcher_MSG", ctypes.addressof(msg))
                self.assertTrue(handled)
                owner.handle.assert_called_with(n)
            actions.close()
            self.assertEqual(release.call_count, len(windows.KEYS))

    def test_journal_scan(self):
        from navigator.ui import Controller
        from PySide6.QtTest import QTest
        c = Controller(":memory:")
        self.addCleanup(c.close)
        c.arm_journal()
        with patch.object(windows, "game_window", return_value=42), patch.object(windows, "monitor_name", return_value=""), \
             patch.object(windows, "snapshot", return_value=None) as grab, patch("navigator.ui.analyse", return_value={"The Lost Lute"}) as scan, \
             patch.object(c, "review") as review:
            c.handle(6)
            c.handle(6)
            deadline = time.monotonic() + 3
            while c.busy and time.monotonic() < deadline:
                QTest.qWait(20)
            grab.assert_called_once_with(42, journal=True)
            self.assertTrue(scan.call_args.kwargs["journal"])
            targets = scan.call_args.args[1]
            self.assertIn("Earning Passage", targets)
            self.assertEqual(targets.count("The Trail of Corruption"), 1)
            review.assert_called_once_with({"The Lost Lute"})
            self.assertFalse(c.journal_scan)
            self.assertFalse(c.j.done)

    def test_reopen_preview_respects_active_filter_across_restart(self):
        from navigator.ui import Controller
        from contextlib import closing
        with tempfile.TemporaryDirectory(dir=ROOT) as folder:
            for lang in ("bg", "en"):
                db = Path(folder) / f"{lang}.sqlite"
                with closing(Controller(db)) as c:
                    c.lang = lang
                    c.set_act(2)
                    c.j.save_progress({"a2_water"}, {"a2_pass", "altars"}, True)
                    c.choose(c.j.ids.index("a2_water"), preview=True)
                    c.toggle_complete()
                    self.assertEqual(c.j.quest["id"], "a2_pass")
                    self.assertFalse(c.j.done)
                    self.assertEqual(c.j.active, {"a2_pass", "altars"})
                with closing(Controller(db)) as c:
                    self.assertEqual(c.j.quest["id"], "a2_pass")
                    c.undo_progress()
                    self.assertEqual(c.j.done, {"a2_water"})
                    self.assertTrue(c.j.only_active)
                    self.assertEqual(c.j.quest["id"], "a2_pass")
                with closing(Controller(db)) as c:
                    self.assertEqual(c.j.done, {"a2_water"})
                    self.assertEqual(c.j.active, {"a2_pass", "altars"})
                    self.assertEqual(c.j.quest["id"], "a2_pass")

    def test_partial_journal_follow_and_undo_after_restart(self):
        from contextlib import closing
        from PySide6.QtWidgets import QComboBox, QDialog, QPushButton
        from navigator.ui import Controller

        def review(dialog):
            title = c.t("Добави разпознатите без замяна", "Add matches without replacing")
            next(b for b in dialog.findChildren(QPushButton) if b.text() == title).click()
            follow = dialog.findChild(QComboBox, "followQuest")
            follow.setCurrentIndex(follow.findData("a2_water"))
            self.assertEqual(follow.currentData(), "a2_water")
            return save

        with tempfile.TemporaryDirectory(dir=ROOT) as folder:
            for lang in ("bg", "en"):
                db = Path(folder) / f"{lang}.sqlite"
                with closing(Controller(db)) as c:
                    c.set_act(2)
                    c.j.save_progress({"a2_ivory"}, {"a2_pass", "altars"}, True)
                for save in (False, True):
                    with closing(Controller(db)) as c:
                        c.lang = lang
                        with patch.object(QDialog, "exec", review):
                            c.review({"The City of Seven Waters", "A Theft of Ivory",
                                      "The Trail of Corruption", "The Lost Lute"})
                    with closing(Controller(db)) as c:
                        self.assertEqual(c.j.quest["id"], "a2_water" if save else "a2_pass")
                        self.assertEqual(c.j.done, {"a2_ivory"})
                        self.assertTrue(c.j.only_active)
                        self.assertEqual(c.j.active, {"altars", "a2_pass"} | ({"a2_water"} if save else set()))
                        if save:
                            c.undo_progress()
                with closing(Controller(db)) as c:
                    self.assertEqual(c.j.quest["id"], "a2_pass")
                    self.assertEqual(c.j.active, {"altars", "a2_pass"})
                    self.assertEqual(c.j.done, {"a2_ivory"})

    def test_follow_active_after_journal(self):
        from navigator.ui import Controller
        from PySide6.QtWidgets import QDialog, QComboBox, QTableWidget
        c = Controller(":memory:")
        self.addCleanup(c.close)
        c.set_act(2)
        c.j.save_progress(set(), {"a2_pass", "altars"}, False)

        def edit(dialog):
            follow = dialog.findChild(QComboBox, "followQuest")
            self.assertEqual(follow.findData("altars"), -1)
            table = dialog.findChild(QTableWidget)
            status = table.cellWidget(0, 1)
            status.setCurrentIndex(1)
            follow.setCurrentIndex(follow.findData("a2_water"))
            self.assertEqual(follow.currentData(), "a2_water")
            status.setCurrentIndex(2)
            self.assertIsNone(follow.currentData())
            status.setCurrentIndex(1)
            follow.setCurrentIndex(follow.findData("a2_water"))
            self.assertEqual(c.j.quest["id"], "a2_pass")
            return save

        for c.lang in ("bg", "en"):
            for save in (False, True):
                c.select_target("Checkpoint")
                with patch.object(QDialog, "exec", edit):
                    c.review({"The City of Seven Waters"})
                if save:
                    self.assertEqual(c.j.quest["id"], "a2_water")
                    self.assertIsNone(c.target)
                    self.assertIn("a2_water", c.j.active)
                    c.undo_progress()
                self.assertEqual(c.j.quest["id"], "a2_pass")
                self.assertEqual(c.j.active, {"a2_pass", "altars"})
        with self.assertRaises(ValueError):
            c.j.save_progress(set(), c.j.active, False, follow="altars")

    def test_mixed_act_partial_journal(self):
        from navigator.ui import Controller
        from PySide6.QtWidgets import QDialog, QPushButton, QLabel
        c = Controller(":memory:")
        self.addCleanup(c.close)
        c.set_act(2)
        c.j.save_progress({"a2_water"}, {"a2_ivory", "altars"}, True)

        def edit(dialog):
            buttons = {b.text(): b for b in dialog.findChildren(QPushButton)}
            labels = " ".join(label.text() for label in dialog.findChildren(QLabel))
            self.assertIn("The Lost Lute", labels)
            self.assertIn("The Trail of Corruption", labels)
            self.assertFalse(buttons[c.t("Само разпознатите като активни", "Use only recognized titles as active")].isEnabled())
            buttons[c.t("Добави разпознатите без замяна", "Add matches without replacing")].click()
            self.assertNotIn("a2_pass", c.j.active)
            return save

        for c.lang in ("bg", "en"):
            for save in (False, True):
                with patch.object(QDialog, "exec", edit):
                    c.review({"The Trail of Corruption", "The Lost Lute", "Earning Passage", "The City of Seven Waters"})
                self.assertEqual(c.j.active, {"altars", "a2_ivory"} | ({"a2_pass"} if save else set()))
                self.assertEqual(c.j.done, {"a2_water"})
                self.assertTrue(c.j.only_active)
                if save:
                    c.undo_progress()
                    self.assertEqual(c.j.active, {"altars", "a2_ivory"})

    def test_review_profile_json(self):
        import json
        from navigator.ui import Controller, QDialog, QTableWidget, QCheckBox
        from navigator.profiles import profile_document
        c = Controller(":memory:")
        self.addCleanup(c.close)
        c.j.save_progress({"miller"}, {"altars"}, True)
        c.set_count(2)
        initial = c.j.profiles.get(c.j.profile_id)
        backup = profile_document(initial, set(c.j.ids))
        backup["name"] = "Incoming"
        backup["build"] = {"xml": '<PathOfBuilding2><Build className="Ranger"/></PathOfBuilding2>'}
        backup["progress"].update(done=["miller", "altars"], active=["lute"], altars=3)

        def edit(dialog):
            table = dialog.findChild(QTableWidget)
            self.assertEqual(table.columnCount(), 3)
            self.assertTrue(dialog.findChild(QCheckBox).isChecked())
            self.assertEqual({table.item(i, 0).text() for i in range(2)}, {"Ominous Altars", "The Lost Lute"})
            for i in range(2):
                self.assertNotEqual(table.item(i, 2).text(), table.cellWidget(i, 1).currentText())
            return save

        with tempfile.TemporaryDirectory(dir=ROOT) as folder:
            path = Path(folder) / "profile.json"
            path.write_text(json.dumps(backup), encoding="utf-8")
            with patch("navigator.profile_ui.QFileDialog.getOpenFileName", return_value=(str(path), "")), \
                    patch.object(QDialog, "exec", edit):
                for c.lang in ("bg", "en"):
                    for save in (False, True):
                        c.import_profile(journal_only=True)
                        self.assertFalse(c.panel.isVisible())
                        self.assertEqual(c.count, 2)
                        self.assertEqual(len(c.j.profiles.list()), 1)
                        if save:
                            self.assertEqual(c.j.pending(), {"lute"})
                            self.assertEqual(c.j.quest["id"], "lute")
                            self.assertEqual(c.j.done, {"miller", "altars"})
                            c.undo_progress()
                        self.assertEqual(initial, c.j.profiles.get(c.j.profile_id))
                path.write_text("invalid", encoding="utf-8")
                with patch.object(c, "problem") as error:
                    c.import_profile(journal_only=True)
                    error.assert_called_once()
                    self.assertEqual(initial, c.j.profiles.get(c.j.profile_id))

    def test_review_visible_selection(self):
        from navigator.ui import Controller, QDialog, QPushButton, QCheckBox
        c = Controller(":memory:")
        self.addCleanup(c.close)
        c.j.save_progress({"miller"}, {"altars"}, False)
        titles = {q["id"]: q["title"] for q in c.j.items}

        def edit(dialog):
            button = next(b for b in dialog.findChildren(QPushButton)
                          if b.text() in ("Само разпознатите като активни", "Use only recognized titles as active"))
            self.assertEqual(button.isEnabled(), enabled)
            button.click()
            self.assertEqual(dialog.findChild(QCheckBox).isChecked(), enabled)
            self.assertEqual(c.j.active, {"altars"})
            return save

        for c.lang in ("bg", "en"):
            for matched, enabled, save in ((set(), False, False), ({"miller"}, False, False),
                                            ({"lute"}, True, False), ({"lute", "miller"}, True, True)):
                with patch.object(QDialog, "exec", edit):
                    c.review({titles[key] for key in matched})
                self.assertEqual(c.j.done, {"miller"})
                if save:
                    self.assertEqual(c.j.pending(), {"lute"})
                    self.assertEqual(c.j.quest["id"], "lute")
                    c.undo_progress()
                self.assertEqual(c.j.active, {"altars"})
                self.assertFalse(c.j.only_active)

    def test_review_progress(self):
        from navigator.ui import Controller, QDialog, QTableWidget, QCheckBox
        c = Controller(":memory:")
        self.addCleanup(c.close)
        def edit(dialog):
            table = dialog.findChild(QTableWidget)
            self.assertEqual(table.item(0, 0).text(), "★ The Lost Lute")
            table.cellWidget(0, 1).setCurrentIndex(1)
            dialog.findChild(QCheckBox).setChecked(True)
            return save
        for c.lang, save in (("bg", False), ("en", True)):
            with patch.object(QDialog, "exec", edit):
                c.review({"The Lost Lute"})
            self.assertEqual(c.j.active, {"lute"} if save else set())
            self.assertEqual(c.j.only_active, save)
            self.assertFalse(c.j.done)
        self.assertEqual(c.j.quest["id"], "lute")
        c.toggle_complete()
        self.assertFalse(c.j.pending())
        self.assertFalse(c.panel.grab().isNull())
        with patch.object(windows, "game_window") as focus:
            c.handle(6)
            focus.assert_not_called()

    def test_drawn_bearings(self):
        from navigator.ui import compass, QPainter, QPixmap, QColor, GOLD
        for dx, dy in [(1,0), (1,1), (0,1), (-1,1), (-1,0), (-1,-1), (0,-1), (1,-1)]:
            word = dict(x=480+dx*300, y=495+dy*300, w=40, h=10, text="Finn")
            _, angle = locate([word], 1000, 1000, ["Finn"])
            pm = QPixmap(64, 64)
            pm.fill(QColor("black"))
            with QPainter(pm) as p:
                compass(p, 32, 32, angle)
            step = 9 if dx and dy else 13
            image = pm.toImage()
            self.assertEqual(image.pixelColor(32+step*dx, 32+step*dy), QColor(GOLD))
            self.assertNotEqual(image.pixelColor(32-step*dx, 32-step*dy), QColor(GOLD))

    def test_lute_zone_guidance(self):
        from navigator.ui import Controller
        from unittest.mock import Mock
        c = Controller(":memory:")
        self.addCleanup(c.close)
        c.choose(c.j.ids.index("lute"))
        c.tail = Mock()
        for c.lang in ("bg", "en"):
            c.tail.poll.return_value = "Clearfell Encampment"
            self.poll_zone(c)
            self.assertEqual(c.guide_area(), c.zone)
            self.assertIn("Waypoint", c.description())
            self.assertEqual(c.targets(), ["Una", "Waypoint"])
            c.select_target("Una")
            self.assertEqual(c.targets(), ["Una"])
            ticket = c.generation
            c.tail.poll.return_value = "Ogham Farmlands"
            self.poll_zone(c)
            c.finish(ticket, ("Una", 35))
            self.assertIsNone(c.angle)
            self.assertIsNone(c.target)
            self.assertEqual(c.guide_area(), c.zone)
            self.assertIn("Lute Box", c.description())
            self.assertEqual(c.targets(), ["Una's Hut", "Lute Box", "Una's Lute"])
            self.assertIsNone(locate([], 900, 500, c.targets()))
            c.tail.poll.return_value = "?"
            self.poll_zone(c)
            self.assertEqual(c.description(), c.j.quest[c.lang])
            self.assertIn("Ogham Farmlands", c.targets())
            self.assertFalse(c.j.done)

    def test_item_dialog(self):
        from navigator.ui import Controller
        from navigator.dialogs import CompareDialog
        c = Controller(":memory:")
        self.addCleanup(c.close)
        for c.lang, loss in (("bg", "загубата"), ("en", "loss")):
            dialog = CompareDialog(c.t)
            for value, edit in zip((25, 16), dialog.inputs):
                edit.setPlainText(f"+{value} to maximum Life")
            dialog.calculate()
            self.assertIn(loss, dialog.summary.text())
            self.assertEqual(dialog.table.item(0, 3).text(), "-9.00")
            dialog.inputs[0].clear()
            self.assertEqual(dialog.table.rowCount(), 0)
            self.assertFalse(dialog.summary.text())

    def test_local_questions(self):
        from navigator.ui import Controller
        from navigator.questions import Questions
        c = Controller(":memory:")
        self.addCleanup(c.close)
        c.zone = "Freythorn"
        c.boss = True
        for c.lang, old, absent, privacy in (
                ("bg", "СТАРИ куестове?", "Не виждам", "личните данни"),
                ("en", "OLD quests?", "No target", "private content")):
            c.set_count(0)
            c.finish(c.generation, None)
            before = (c.j.index, c.generation, c.j.done.copy(), c.j.active.copy())
            dialog = Questions(c)
            output = dialog.output.toPlainText
            self.assertIn(absent, output())
            self.assertIn("Ritual Altar", output())
            dialog.search.setText(old)
            self.assertIn("F7", output())
            dialog.search.setText("lute LOST")
            self.assertIn("The Lost Lute", output())
            dialog.search.setText("unmatched123")
            self.assertEqual(output(), dialog.empty)
            self.assertEqual(before, (c.j.index, c.generation, c.j.done, c.j.active))
            self.assertTrue(c.boss)
            self.assertIsNone(c.angle)
            c.arm_journal()
            armed = Questions(c)
            armed.search.setText("F6 стрелка" if c.lang == "bg" else "F6 arrow")
            self.assertIn(privacy, armed.output.toPlainText().split("\n\n")[0])
            self.assertTrue(c.journal_scan)
            c.arm_journal()

    def test_act2_question_filter(self):
        from navigator.ui import Controller
        from navigator.questions import Questions
        c = Controller(":memory:")
        self.addCleanup(c.close)
        c.set_act(2)
        c.j.save_progress({"a2_pass"}, {"altars"}, True)
        for c.lang, state, empty in [("bg", "завършен", "Няма активни"), ("en", "done", "No active")]:
            dialog = Questions(c)
            output = dialog.output.toPlainText
            self.assertIn(empty, output())
            for stale in ("Rathbreaker", "Earning Passage", "Freythorn", "Mawdun Quarry"):
                self.assertNotIn(stale, output())
            dialog.search.setText("Earning Passage")
            self.assertIn("Earning Passage · " + state, output())
            dialog.search.clear()
            self.assertNotIn("Rathbreaker", output())
            self.assertEqual(c.j.done, {"a2_pass"})
        c.choose(c.j.ids.index("a2_back_in_the_bottle"), preview=True)
        dialog = Questions(c)
        self.assertIn("No verified map label", dialog.output.toPlainText())

    def test_f6_outcome_lifetime(self):
        from navigator.ui import Controller
        c = Controller(":memory:")
        self.addCleanup(c.close)
        c.set_act(2)
        c.zone = "Vastiri Outskirts"
        for c.lang in ("bg", "en"):
            c.select_target("Checkpoint")
            for outcome in ("ambiguous", "centre", None, "timeout", "error"):
                c.finish(c.generation, outcome)
                self.assertFalse(c.expiry.isActive())
                status = c.status()
                c.expiry.timeout.emit()
                self.assertEqual(c.status(), status)
                with patch("navigator.ui.QMessageBox.information") as show:
                    c.help_f6()
                    for text in (status, "Checkpoint", c.zone):
                        self.assertIn(text, show.call_args.args[2])
            c.finish(c.generation, ("Checkpoint", 176))
            self.assertTrue(c.expiry.isActive())
            c.expiry.timeout.emit()
            self.assertIsNone(c.angle)
            self.assertIn("F6", c.status())
            c.select_target("Rathbreaker")
            self.assertEqual(c.message, "")

    def test_build_update_dialog(self):
        from navigator.ui import Controller
        from navigator.dialogs import CharacterDialog
        from navigator.builds import parse_build
        from PySide6.QtWidgets import QPushButton
        c = Controller(":memory:")
        self.addCleanup(c.close)
        key = c.j.profile_id
        build = parse_build('<PathOfBuilding2><Build className="Ranger" level="14"/></PathOfBuilding2>')

        def choose(dialog):
            if save:
                button = next(b for b in dialog.findChildren(QPushButton)
                              if b.text() == c.t("Обнови текущия билд", "Update current build"))
                button.click()
            return dialog.result()

        for c.lang in ("bg", "en"):
            for save in (False, True):
                with patch.object(CharacterDialog, "exec", choose):
                    c.accept_build(build, "")
                self.assertEqual(c.j.profiles.get(key)["xml"], build.xml if save else "")
                self.assertEqual(c.j.profiles.undo_build(key), save)

    def test_tree_link_dialog(self):
        from navigator.dialogs import TreeDialog
        from PySide6.QtWidgets import QPlainTextEdit, QPushButton
        url = "https://pathofexile2.com/game/passive-skill-tree/AAAABwoAAAXO9AAArTcAAjpP1-wAAjpPNGMAAjpPvEYAAA=="
        for language in (0, 1):
            dialog = TreeDialog(lambda bg, en: (bg, en)[language])
            current, target, result = dialog.findChildren(QPlainTextEdit)
            button = dialog.findChild(QPushButton)
            current.setPlainText(url)
            target.setPlainText(url)
            button.click()
            self.assertIn(("Съвпадат", "Identical")[language] + " · 5", result.toPlainText())
            target.setPlainText("invalid")
            self.assertEqual(result.toPlainText(), "")
            button.click()
            self.assertIn("PoE2", result.toPlainText())
            dialog.close()

    def test_target_and_help(self):
        from navigator.ui import Controller
        c = Controller(":memory:")
        self.addCleanup(c.close)
        c.zone = "Freythorn"
        self.assertEqual(c.targets(), ["Ritual Altar"])
        c.set_count(3)
        self.assertNotIn("Ritual Altar", c.targets())
        c.select_target("Gembloom Skull")
        self.assertEqual(c.targets(), ["Gembloom Skull"])
        for c.lang in ("bg", "en"):
            with patch("navigator.ui.QMessageBox.information") as show:
                c.help_f6()
                self.assertIn("Gembloom Skull", show.call_args.args[2])
            for result in ("centre", "ambiguous", "timeout", None):
                c.finish(c.generation, result)
                self.assertTrue(c.status())
                self.assertIsNone(c.angle)
        ticket = c.generation
        c.set_count(0)
        c.finish(ticket, ("Gembloom Skull", 45))
        self.assertIsNone(c.angle)
        self.assertEqual(c.targets(), ["Ritual Altar"])

    def test_cancel_before_capture(self):
        from navigator.ui import Controller
        for action in (7, 9, "focus", "close"):
            c = Controller(":memory:")
            c.panel.show()
            with patch.object(windows, "game_window", return_value=42) as focus, patch.object(
                    windows, "snapshot") as grab, patch("navigator.ui.QTimer.singleShot") as timer:
                c.handle(6)
                if action == "focus":
                    focus.return_value = None
                elif action == "close":
                    c.close()
                else:
                    c.handle(action)
                timer.call_args.args[1]()
                grab.assert_not_called()
                self.assertEqual(c.panel.isVisible(), action in (7, "focus"))
                self.assertFalse(c.busy)
                if action != "close":
                    c.close()

    def test_boss_toggle_during_capture_delay(self):
        from navigator.ui import Controller
        from PySide6.QtTest import QTest
        c = Controller(":memory:")
        self.addCleanup(c.close)
        c.panel.show()
        visible = []
        def capture(hwnd):
            visible.append(c.panel.isVisible())
            return None
        with patch.object(windows, "game_window", return_value=42), \
             patch.object(windows, "monitor_name", return_value=""), \
             patch.object(windows, "snapshot", side_effect=capture), \
             patch("navigator.ui.analyse", return_value=None):
            c.handle(6)
            c.handle(8)
            deadline = time.monotonic() + 3
            while c.busy and time.monotonic() < deadline:
                QTest.qWait(20)
            self.assertFalse(c.busy)
            self.assertEqual(visible, [False])
            self.assertTrue(c.boss and c.panel.isVisible())
            self.assertIsNone(c.angle)

    def test_pending_ocr_transitions(self):
        from navigator.ui import Controller
        from unittest.mock import Mock
        for action in ("next", "hide", "zone", "altar", "focus", "expiry", "close"):
            with self.subTest(action=action), patch.object(windows, "game_window", return_value=42) as game:
                c = Controller(":memory:")
                try:
                    c.panel.show()
                    c.busy, c.scan_window = True, 42
                    ticket = c.generation
                    if action == "next":
                        c.handle(7)
                    elif action == "hide":
                        c.handle(9)
                    elif action == "zone":
                        c.tail = Mock()
                        c.tail.poll.return_value = "Ogham Manor"
                        self.poll_zone(c)
                    elif action == "altar":
                        c.set_count(3)
                    elif action == "focus":
                        game.return_value = 0
                    elif action == "close":
                        c.close()
                    c.finish(ticket, ("Ritual Altar", 40))
                    if action == "expiry":
                        self.assertEqual(c.angle, 40)
                        self.assertTrue(c.expiry.isActive())
                        c.expiry.timeout.emit()
                    self.assertFalse(c.busy)
                    self.assertIsNone(c.angle)
                    self.assertEqual(c.message, {"focus": "focus", "expiry": "expired"}.get(action, ""))
                    self.assertEqual(c.panel.isVisible(), action not in ("hide", "close"))
                finally:
                    if not c.closed:
                        c.close()

    def test_single_manual_capture(self):
        from navigator.ui import Controller
        from PySide6.QtTest import QTest
        c = Controller(":memory:")
        self.addCleanup(c.close)
        c.panel.show()
        with patch.object(windows, "game_window", return_value=42), patch.object(windows, "monitor_name", return_value=""), \
             patch.object(windows, "snapshot", return_value=None) as grab, patch("navigator.ui.analyse", return_value=("Ritual Altar", 40)):
            c.handle(6)
            c.handle(6)
            deadline = time.monotonic() + 3
            while c.busy and time.monotonic() < deadline:
                QTest.qWait(20)
            self.assertFalse(c.busy)
            grab.assert_called_once_with(42)
            self.assertEqual(c.angle, 40)
            c.handle(7)
            self.assertIsNone(c.angle)

    def test_hud_and_character_profiles(self):
        from navigator.ui import Controller
        from navigator.hud import HudSettings
        from navigator.dialogs import HudDialog, BuildDialog
        from PySide6.QtWidgets import QMenu
        c = Controller(":memory:")
        self.addCleanup(c.close)
        for lang in ("bg", "en"):
            c.lang = lang
            hud = HudSettings("bottom-right", 1.2, 75, True, False, True)
            c.set_hud(hud)
            c.panel.show()
            self.app.processEvents()
            self.assertFalse(c.panel.grab().isNull())
            self.assertEqual(HudDialog(hud, c.t).settings(), hud)
            self.assertEqual(BuildDialog(c.t).value(), "")
            menu = QMenu()
            c.profile_menu(menu)
            self.assertGreater(len(menu.actions()), 5)
        key = c.j.profiles.create("Ranger")
        c.change_profile(key)
        c.set_count(2)
        c.change_profile("default")
        self.assertEqual(c.count, 0)
        c.change_profile(key)
        self.assertEqual(c.count, 2)


if __name__ == "__main__":
    unittest.main()
