"""Run with python -m tests.journal_ocr on Windows with English OCR."""
import numpy as np
from PySide6.QtGui import QFont, QImage, QPainter
from PySide6.QtWidgets import QApplication

from navigator.core import Journal
from navigator.vision import analyse


def recognize(rows, titles, width):
    image = QImage(width, width * 9 // 16, QImage.Format.Format_RGB32)
    image.fill(0xff171819)
    font = QFont("Georgia")
    font.setPixelSize(width // 80)
    painter = QPainter(image)
    painter.setFont(font)
    painter.setPen("#f2db99")
    for line, title in enumerate(rows):
        painter.drawText(width // 2, (line + 2) * (width // 24), title)
    painter.end()
    frame = np.frombuffer(image.bits(), np.uint8).reshape(image.height(), width, 4)
    return analyse(frame, titles, journal=True)


def main():
    app = QApplication([])
    if app.platformName() != "windows":
        raise RuntimeError("Use the native Windows Qt platform for system fonts.")
    journal = Journal(":memory:")
    titles = list(dict.fromkeys(q["title"] for q in journal.items))
    journal.close()
    cases = [titles[i:i+9] for i in range(0, len(titles), 9)]
    cases += [[], ["The Lost Lute", "The Trail of Corruption", "Earning Passage"]]
    failures = 0
    for width in (1280, 1920):
        for rows in cases:
            result = recognize(rows, titles, width)
            if result != set(rows):
                failures += 1
                print(width, "missing", set(rows) - result, "unexpected", result - set(rows))
    print(len(titles), "unique titles,", len(cases)*2, "frames,", failures, "failed")
    return int(bool(failures))


if __name__ == "__main__":
    raise SystemExit(main())
