import base64
import json
import math
import os
from pathlib import Path
import re
import subprocess


def read_words(png):
    exe = Path(os.environ["SystemRoot"]) / "System32/WindowsPowerShell/v1.0/powershell.exe"
    script = Path(__file__).with_name("ocr.ps1").read_text(encoding="utf-8")
    # Pass a fixed local script; no changes to system execution policy.
    proc = subprocess.run([str(exe), "-NoProfile", "-NonInteractive", "-Command", script],
                          input=base64.b64encode(png) + b"\n", capture_output=True,
                          creationflags=subprocess.CREATE_NO_WINDOW, timeout=14)
    if proc.returncode:
        raise RuntimeError(proc.stderr.decode("utf-8", "replace")[:450])
    return json.loads(proc.stdout.decode("utf-8-sig"))


def clean(label):
    return re.sub("[^a-z0-9]", "", label.lower())


def label_spans(words, labels, *, journal=False):
    """Yield the longest whole label per start, excluding contained aliases."""
    wanted = {clean(label): label for label in labels if clean(label)}
    limit, gap, tolerance = (10, 2, .6) if journal else (7, 1.65, .55)
    covered = -1
    for i, first in enumerate(words):
        if not clean(first["text"]):
            continue
        phrase = ""
        right = first["x"]
        y = first["y"] + first["h"] / 2
        match = None
        for j in range(i, min(i + limit, len(words))):
            word = words[j]
            if word.get("line") != first.get("line"):
                break
            size = max(first["h"], word["h"])
            if abs(word["y"] + word["h"] / 2 - y) > size * tolerance:
                break
            if not -size * .35 <= word["x"] - right <= size * gap:
                break
            right = word["x"] + word["w"]
            token = clean(word["text"])
            if not token:
                continue
            phrase += token
            if phrase in wanted and j > covered:
                match = (j, wanted[phrase], (first["x"] + right) / 2, y)
        if match:
            covered, label, cx, cy = match
            yield label, cx, cy


def locate(words, width, height, labels):
    matches = label_spans(words, labels)
    first = next(matches, None)
    if first is None:
        return None
    if next(matches, None):
        return "ambiguous"
    label, x, y = first
    dx, dy = x - width / 2, y - height / 2
    if math.hypot(dx, dy) < height * .028:
        return "centre"
    return label, math.degrees(math.atan2(dy, dx))


def visible_titles(words, labels):
    # Windows English OCR at 720p can misread the entire first word.
    # Only accept the complete phrase for journal review, never for a bearing.
    titles = dict.fromkeys(labels)
    if "What Lies Sealed" in titles:
        titles["Vimat Lies Sealed"] = "What Lies Sealed"
    return {titles[label] or label for label, _, _ in label_spans(words, titles, journal=True)}


def analyse(frame, labels, *, journal=False):
    import cv2
    import numpy as np
    gray = cv2.cvtColor(frame, cv2.COLOR_BGRA2GRAY)
    h, w = gray.shape
    scale = min(2., 2400 / max(w, h))
    image = cv2.resize(gray, None, fx=scale, fy=scale, interpolation=cv2.INTER_CUBIC)
    image = cv2.convertScaleAbs(image, alpha=1.35)
    ok, encoded = cv2.imencode(".png", image)
    if not ok:
        raise ValueError("PNG encoding failed")
    words = read_words(encoded.tobytes())
    if journal:
        return visible_titles(words, labels)
    return locate(words, image.shape[1], image.shape[0], labels)
