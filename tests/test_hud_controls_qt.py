"""Offscreen interaction checks; native Windows focus still requires a smoke test."""
import importlib.util
import os
from types import SimpleNamespace
import unittest

HAS_QT = importlib.util.find_spec("PySide6") is not None


@unittest.skipUnless(HAS_QT, "PySide6 is not installed")
class HudControlsQtTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
        from PySide6.QtWidgets import QApplication
        cls.app = QApplication.instance() or QApplication([])

    def test_controls_use_only_explicit_navigator_actions(self):
        from PySide6.QtWidgets import QWidget
        from navigator.hud_controls import HudControls

        calls = []
        panel = QWidget()
        panel.setGeometry(20, 40, 350, 190)
        panel.show()
        controller = SimpleNamespace(
            panel=panel, lang="bg", screen="", hud=SimpleNamespace(corner="top-left"),
            closed=False, reviewing=False, busy=False, import_busy=False, addon=None,
            handle=lambda key: calls.append(key),
        )
        controls = HudControls(controller)
        controls.show()
        try:
            controls.next.click()
            self.assertEqual(calls, [7])
            controls.hud.click()
            self.assertTrue(panel.isHidden())
            controls.hud.click()
            self.assertFalse(panel.isHidden())
            controls.toggle_collapse()
            self.assertTrue(controls.next.isHidden())
            controls.toggle_collapse()
            self.assertFalse(controls.next.isHidden())
            controller.busy = True
            controls.next.click()
            self.assertEqual(calls, [7])
        finally:
            controls.close()
            panel.close()

    def test_controller_toolbar_shortcuts_and_modal(self):
        from unittest.mock import patch
        from navigator.ui import Controller

        c = Controller(":memory:")
        self.addCleanup(c.close)
        c.panel.show()
        c.hud_controls.show()
        c.hud_controls.journal.click()
        self.assertTrue(c.addon.isVisible())
        self.assertEqual(c.addon.tabs.currentIndex(), 0)
        c.hud_controls.character.click()
        self.assertEqual(c.addon.tabs.currentIndex(), 1)
        c.addon.hide()

        c.hud_controls.hud.click()
        self.assertTrue(c.panel.isHidden())
        c.handle(9)
        self.assertTrue(c.panel.isVisible())
        c.handle(9)
        self.assertTrue(c.panel.isHidden())
        self.assertTrue(c.hud_controls.isHidden())
        c.handle(9)
        self.assertTrue(c.hud_controls.isVisible())

        boss = next(i for i, q in enumerate(c.j.items) if q.get("boss"))
        c.choose(boss)
        self.assertTrue(c.hud_controls.boss.isVisible())
        c.hud_controls.boss.click()
        self.assertTrue(c.boss)
        with c.modal():
            self.assertTrue(c.panel.isHidden())
            self.assertTrue(c.hud_controls.isHidden())
        self.assertTrue(c.panel.isVisible())
        self.assertTrue(c.hud_controls.isVisible())

        c.journal_scan = True
        with patch("navigator.windows.game_window", return_value=None) as game, \
             patch("navigator.windows.snapshot") as snapshot:
            c.handle(6)
            game.assert_called_once()
            snapshot.assert_not_called()


if __name__ == "__main__":
    unittest.main()
