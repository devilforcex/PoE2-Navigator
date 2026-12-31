import sys
import ctypes
from pathlib import Path
from PySide6.QtWidgets import QApplication, QMessageBox, QSystemTrayIcon
from PySide6.QtCore import QLockFile
from navigator.core import ROOT
from navigator.ui import Controller


def main():
    app = QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(False)
    app.setApplicationName("PoE2 Navigator")
    if ROOT.drive.upper() != "D:":
        QMessageBox.warning(None, "Navigator", "Run this build from D: only.")
        return 2
    state = ROOT / ".runtime"
    state.mkdir(exist_ok=True)
    lock = QLockFile(str(state / "navigator.lock"))
    if not lock.tryLock(0):
        QMessageBox.information(None, "Navigator", "Already running. Check the system tray.")
        return 1
    if not QSystemTrayIcon.isSystemTrayAvailable():
        QMessageBox.warning(None, "Navigator", "Windows system tray is unavailable.")
        return 2
    controller = Controller(state / "journal.sqlite")
    app.aboutToQuit.connect(controller.close)
    controller.start()
    return app.exec()


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as exc:
        ctypes.windll.user32.MessageBoxW(None, str(exc), "Navigator", 16)
        raise
