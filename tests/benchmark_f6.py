"""Local synthetic Windows benchmark. Run with python -m tests.benchmark_f6."""
import math
import os
from statistics import median
from time import perf_counter
from unittest.mock import patch

os.environ["QT_QPA_PLATFORM"] = "offscreen"
import cv2
import numpy as np
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication

from navigator import vision, windows
from navigator.ui import Controller
from .test_navigator import fixture


def main():
    app = QApplication([])
    frame = cv2.imdecode(np.frombuffer(fixture(), dtype=np.uint8), cv2.IMREAD_COLOR)
    frame = cv2.cvtColor(frame, cv2.COLOR_BGR2BGRA)
    c = Controller(":memory:")
    c.panel.show()
    samples = []
    misses = wrong = 0
    read = vision.read_words

    def snapshot(hwnd):
        times.append(perf_counter())
        copy = frame.copy()
        times.append(perf_counter())
        return copy

    def timed_read(png):
        times.append(perf_counter())
        words = read(png)
        times.append(perf_counter())
        return words

    try:
        with patch.object(windows, "game_window", return_value=42), \
             patch.object(windows, "monitor_name", return_value=""), \
             patch.object(windows, "snapshot", side_effect=snapshot), \
             patch.object(c, "targets", return_value=["Ritual Altar"]), \
             patch.object(vision, "read_words", side_effect=timed_read):
            for _ in range(20):
                times = [perf_counter()]
                c.handle(6)
                while c.busy and perf_counter() - times[0] < 18:
                    QTest.qWait(5)
                app.processEvents()
                times.append(perf_counter())
                if c.busy or len(times) != 6:
                    raise RuntimeError("Incomplete synthetic scan")
                samples.append([(b-a)*1000 for a, b in zip(times, times[1:])])
                if c.angle is None:
                    misses += 1
                elif not -160 <= c.angle <= -140:
                    wrong += 1
    finally:
        c.close()
    for label, values in zip(("delay", "frame copy", "prepare + dispatch", "OCR", "match + UI", "total"),
                             [*zip(*samples), list(map(sum, samples))]):
        p95 = sorted(values)[math.ceil(.95 * len(values))-1]
        print(f"{label}: median {median(values):.2f} ms, p95 {p95:.2f} ms")
    print(f"{len(samples)} runs, {misses} misses, {wrong} wrong bearings")
    return int(bool(misses or wrong))


if __name__ == "__main__":
    raise SystemExit(main())
