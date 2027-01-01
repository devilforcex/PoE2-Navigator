"""Opt-in native Windows tray restart check in a disposable profile."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import _winapi
from unittest.mock import patch

from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QApplication, QMessageBox, QSystemTrayIcon

import main
from navigator import windows
from navigator.core import ROOT


def launch(folder, lang):
    # Both processes enter production main() through the same temporary launcher.
    os.environ["QT_QPA_PLATFORM"] = "windows"
    marker = folder / "first"
    second = marker.exists()
    original = main.Controller.start

    def start(controller):
        if not second and controller.lang != lang:
            controller.language()
        original(controller)

        def check():
            if second:
                ok = (controller.j.quest["id"] == "a2_water" and controller.panel.isVisible()
                      and controller.lang == lang and controller.tail is None)
                QApplication.exit(0 if ok else 3)
                return
            controller.set_act(2)
            controller.choose(controller.j.ids.index("a2_water"))
            marker.write_text(str(os.getpid()))
            label = controller.t("Рестартирай Navigator", "Restart Navigator")
            action = next(a for a in controller.menu.actions() if a.text() == label)
            action.trigger()

        QTimer.singleShot(0, check)
        QTimer.singleShot(5000, lambda: QApplication.exit(4))

    with patch.object(main, "ROOT", folder), patch.object(main.Controller, "start", start), \
            patch.dict(windows.KEYS, {}, clear=True), patch.object(QSystemTrayIcon, "showMessage"), \
            patch.object(QMessageBox, "question", return_value=QMessageBox.StandardButton.No), \
            patch.object(QMessageBox, "warning"), patch.object(QMessageBox, "information"):
        result = main.main()
    if second and result == 0:
        # The venv launcher also holds the working directory until its child exits.
        (folder / "second").write_text(f"{os.getpid()} {os.getppid()}")
    return result


def run(lang):
    with tempfile.TemporaryDirectory(dir=ROOT / ".runtime") as tmp:
        folder = Path(tmp)
        launcher = folder / "main.py"
        launcher.write_text(
            f"import sys\nsys.path.insert(0, {str(ROOT)!r})\n"
            "from pathlib import Path\nfrom tests.restart_smoke import launch\n"
            f"raise SystemExit(launch(Path(__file__).parent, {lang!r}))\n", encoding="utf-8")
        subprocess.run([sys.executable, "-B", "-E", "-s", str(launcher)], cwd=folder,
                       check=True, timeout=15)
        deadline = time.monotonic() + 15
        while time.monotonic() < deadline:
            second = folder / "second"
            if second.exists() and len(ids := second.read_text().split()) == 2:
                if ids[0] == (folder / "first").read_text():
                    raise RuntimeError("Expected a new process")
                for pid in ids:
                    try:
                        handle = _winapi.OpenProcess(_winapi.SYNCHRONIZE, False, int(pid))
                    except OSError as exc:
                        if exc.winerror == 87:  # Process already exited.
                            continue
                        raise
                    try:
                        if _winapi.WaitForSingleObject(handle, 5000) != 0:
                            raise RuntimeError("Restart process did not exit")
                    finally:
                        _winapi.CloseHandle(handle)
                if not (folder / ".runtime/navigator.lock").exists():
                    print(lang, "tray action restarted Navigator and restored Act 2 in a new process")
                    return
            time.sleep(.1)
        raise RuntimeError("Restart did not restore the selection and release the lock")


if __name__ == "__main__":
    for language in ("bg", "en"):
        run(language)
