"""Synthetic log rotation and Qt heartbeat while a slow OCR job runs."""
import os
from pathlib import Path
from statistics import median
import tempfile
import time
from unittest.mock import patch

os.environ["QT_QPA_PLATFORM"] = "offscreen"
from PySide6.QtCore import QEventLoop, QTimer
from PySide6.QtWidgets import QApplication

from navigator.core import ROOT, ZoneTail
from navigator.ui import Controller


def main():
    app = QApplication([])
    c = Controller(":memory:")
    ticks, calls, elapsed = [], [], []
    timer = QTimer()
    timer.timeout.connect(lambda: ticks.append(time.perf_counter()))
    timer.start(10)
    loop = QEventLoop()
    try:
        with tempfile.TemporaryDirectory(dir=ROOT) as folder:
            path = Path(folder) / "Client.txt"
            replacement = path.with_suffix(".new")
            c.tail = ZoneTail(path)
            padding = b"[INFO Client 1] unrelated synthetic entry\n" * 46000
            c.panel.show()
            with patch("navigator.ui.win.game_window", return_value=42), \
                 patch("navigator.ui.win.snapshot", return_value=None), \
                 patch("navigator.ui.win.monitor_name", return_value=""), \
                 patch("navigator.ui.analyse", side_effect=lambda *a, **kw: time.sleep(1)):
                c.handle(6)
                QTimer.singleShot(170, loop.quit)
                loop.exec()
                if not c.busy or c.message != "busy":
                    raise RuntimeError("Slow scan did not start")
                for n in range(20):
                    zone = ("Freythorn", "Clearfell")[n % 2]
                    replacement.write_bytes(f"You have entered {zone}.\n".encode() + padding)
                    replacement.replace(path)
                    start = time.perf_counter()
                    c.poll()
                    calls.append(time.perf_counter()-start)
                    while c.zone != zone and time.perf_counter()-start < 3:
                        QTimer.singleShot(2, loop.quit)
                        loop.exec()
                    if c.zone != zone:
                        raise RuntimeError("Missed synthetic zone")
                    elapsed.append(time.perf_counter()-start)
                    QTimer.singleShot(55, loop.quit)
                    loop.exec()
                app.processEvents()
                if c.busy or c.angle is not None or len(ticks) < 2:
                    raise RuntimeError("Unexpected OCR or heartbeat state")
    finally:
        timer.stop()
        c.close()
    for label, series in (("poll call", calls), ("zone applied", elapsed)):
        print(f"{label} median {median(series)*1000:.2f} ms, p95 {sorted(series)[18]*1000:.2f} ms")
    print(f"largest timer gap {max(b-a for a,b in zip(ticks,ticks[1:]))*1000:.2f} ms")


if __name__ == "__main__":
    main()
