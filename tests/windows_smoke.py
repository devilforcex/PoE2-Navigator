"""Opt-in Windows desktop check. Never send input or read a game window."""
import ctypes
import sqlite3
import tempfile
from pathlib import Path

from PySide6.QtWidgets import QApplication, QSystemTrayIcon

from navigator.core import ROOT
from navigator.hud import CORNERS, HudSettings
from navigator.ui import Controller
from navigator.windows import KEYS


def main():
    app = QApplication([])
    if app.platformName() != "windows" or not QSystemTrayIcon.isSystemTrayAvailable():
        raise RuntimeError("Run on an interactive Windows desktop with a system tray.")
    app.setQuitOnLastWindowClosed(False)
    with tempfile.TemporaryDirectory(dir=ROOT) as folder:
        db = Path(folder) / "smoke.sqlite"
        original = ROOT / ".runtime" / "journal.sqlite"
        if original.exists():
            src = sqlite3.connect(original.as_uri() + "?mode=ro", uri=True)
            dst = sqlite3.connect(db)
            try:
                src.backup(dst)
            finally:
                dst.close()
                src.close()
        c = Controller(db)
        try:
            c.hotkeys.start()
            missing = set(KEYS) - set(c.hotkeys.registered)
            c.hotkeys.close()
            if missing:
                raise RuntimeError(f"Unavailable function keys: {[KEYS[k] for k in missing]}")
            c.populate()
            get_style = ctypes.windll.user32.GetWindowLongW
            get_style.argtypes = [ctypes.c_void_p, ctypes.c_int]
            cases = 0
            for corner in CORNERS:
                for compact in (True, False):
                    for lang in ("bg", "en"):
                        c.lang = lang
                        c.set_hud(HudSettings(corner, 1, 75, compact))
                        c.panel.show()
                        app.processEvents()
                        flags = get_style(int(c.panel.winId()), -20)
                        # WS_EX_TRANSPARENT and WS_EX_NOACTIVATE.
                        if flags & 0x08000020 != 0x08000020:
                            raise RuntimeError("Missing transparent or no-activate native style.")
                        if not c.panel.screen().availableGeometry().contains(c.panel.geometry()):
                            raise RuntimeError(f"Panel outside available area at {corner}")
                        if abs(c.panel.windowOpacity() - .75) > .01:
                            raise RuntimeError("Unexpected opacity")
                        cases += 1
            print(f"{cases} Windows HUD cases passed, Qt DPR {c.panel.devicePixelRatioF()}, F6-F10 registered and released")
        finally:
            c.close()


if __name__ == "__main__":
    main()
