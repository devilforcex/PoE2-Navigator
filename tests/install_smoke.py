"""Exercise the installed UI and real single-instance lock without desktop input."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from unittest.mock import patch

os.environ["QT_QPA_PLATFORM"] = "offscreen"

from PySide6.QtCore import QLockFile
from PySide6.QtWidgets import QApplication
import main
from navigator.core import PREVIEW_ID, ROOT


def check():
    if Path(sys.prefix).resolve() != ROOT / ".venv":
        raise RuntimeError("Run with the installed project interpreter")
    with tempfile.TemporaryDirectory(dir=ROOT / ".runtime") as directory:
        state = Path(directory) / ".runtime"
        state.mkdir()
        lock = QLockFile(str(state / "navigator.lock"))
        if not lock.tryLock(0):
            raise RuntimeError("Could not lock fresh profile")
        try:
            subprocess.run([sys.executable, "-B", "-m", "tests.install_smoke", directory],
                           cwd=ROOT, check=True, timeout=20)
        finally:
            lock.unlock()
        app = QApplication([])
        controller = main.Controller(state / "journal.sqlite")
        try:
            controller.set_act(2)
            controller.populate()
            controller.panel.show()
            app.processEvents()
            if not controller.panel.isVisible() or controller.j.quest["id"] != "a2_pass":
                raise RuntimeError("Fresh Act 2 HUD failed")
            if PREVIEW_ID not in controller.tray.toolTip():
                raise RuntimeError("Incorrect preview identity")
            print(PREVIEW_ID, "fresh HUD and second-instance rejection passed")
        finally:
            controller.close()


if __name__ == "__main__":
    if len(sys.argv) == 1:
        check()
    else:
        with patch.object(main, "ROOT", Path(sys.argv[1])), patch.object(main, "QMessageBox") as message, \
                patch.object(main, "Controller", side_effect=RuntimeError("Duplicate instance")):
            if main.main() != 1:
                raise RuntimeError("Expected second-instance rejection")
            message.information.assert_called_once()
