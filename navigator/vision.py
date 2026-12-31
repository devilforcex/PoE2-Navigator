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


def locate(words, width, height, labels):
    """Match adjacent whole words in a single row. Never guess a missing label."""
    wanted = {clean(label): label for label in labels if clean(label)}
    found = []
    for i, first in enumerate(words):
        phrase = ""
        right = x = first["x"]
        y = first["y"] + first["h"] / 2
        for word in words[i:i+7]:
            size = max(first["h"], word["h"])
            if abs(word["y"] + word["h"]/2 - y) > size * .55:
                break
            if not -size * .35 <= word["x"] - right <= size * 1.65:
                break
            right = word["x"] + word["w"]
            phrase += clean(word["text"])
            if phrase not in wanted:
                continue
            cx = (x + right)/2
            dx, dy = cx - width/2, y - height/2
            distance = math.hypot(dx, dy)
            # Keep the longest alias starting at this word (e.g. Beira).
            match = (i, distance, wanted[phrase], math.degrees(math.atan2(dy, dx)))
            if found and found[-1][0] == i:
                found[-1] = match
            else:
                found.append(match)
    if len(found) > 1:
        return "ambiguous"
    if found:
        _, distance, label, angle = found[0]
        if distance < height * .028:
            return "centre"
        return label, angle


def visible_titles(words, labels):
    wanted = {clean(label): label for label in labels}
    found = set()
    for i, first in enumerate(words):
        text = ""
        right = first["x"]
        for word in words[i:i+10]:
            size = max(first["h"], word["h"])
            if abs(word["y"] - first["y"]) > .6*size or not -.35*size <= word["x"]-right <= 2*size:
                break
            text += clean(word["text"])
            right = word["x"] + word["w"]
            if text in wanted:
                found.add(wanted[text])
    return found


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
