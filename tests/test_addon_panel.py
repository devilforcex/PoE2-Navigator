"""Offscreen interaction tests; no game capture or global key registration."""
import importlib.util
import os
import unittest
from unittest.mock import patch

os.environ["QT_QPA_PLATFORM"] = "offscreen"
GUI = all(importlib.util.find_spec(m) for m in ("PySide6", "cv2", "numpy"))


@unittest.skipUnless(GUI, "Needs project environment")
class AddonPanelTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from PySide6.QtWidgets import QApplication
        cls.app = QApplication.instance() or QApplication([])

    def test_toggle_and_manual_progress(self):
        from navigator.ui import Controller
        c = Controller(":memory:")
        self.addCleanup(c.close)
        c.handle(10)
        self.assertTrue(c.addon.isVisible())
        self.assertEqual(c.addon.tabs.count(), 3)
        self.assertFalse(c.j.done)
        # Selecting a journal entry must never mark it complete.
        c.addon.quests.setCurrentRow(1)
        self.assertFalse(c.j.done)
        key = c.j.quest["id"]
        c.addon.mark()
        self.assertIn(key, c.j.done)
        c.undo_progress()
        self.assertNotIn(key, c.j.done)
        with patch("navigator.windows.game_window") as game:
            c.handle(6)
            game.assert_not_called()
        c.handle(10)
        self.assertFalse(c.addon.isVisible())

    def test_hud_layout_modes_and_theme(self):
        from navigator.hud import HudSettings
        from navigator.hud_paint import layout_size, altar_segments
        from navigator.ui import Controller
        c = Controller(":memory:")
        self.addCleanup(c.close)
        for compact in (False, True):
            for targets in (False, True):
                for shortcuts in (False, True):
                    hud = HudSettings(compact=compact, targets=targets, shortcuts=shortcuts)
                    w, h = layout_size(hud)
                    self.assertGreater(w, 0)
                    self.assertGreater(h, 0)
                    c.set_hud(hud)
                    self.assertFalse(c.panel.grab().isNull())
        self.assertEqual(len(altar_segments()), 3)
