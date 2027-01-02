"""Pure positioning and labels for the optional HUD controls."""
from dataclasses import dataclass


@dataclass(frozen=True)
class ControlLabels:
    journal: str
    character: str
    next: str
    hud: str
    expand: str
    collapse: str
    boss: str


def labels(language):
    if language == "bg":
        return ControlLabels("Журнал", "Герой", "Следващ", "HUD", "Разгъни", "Свий", "Бос")
    return ControlLabels("Journal", "Character", "Next", "HUD", "Expand", "Collapse", "Boss")


def toolbar_position(area, hud, size, corner, margin=8):
    """Return a screen-relative top-left, preferring the side away from the HUD.

    Rectangles use (x, y, width, height), including negative monitor origins.
    The caller constrains the toolbar size to the available screen.
    """
    left, top, width, height = area
    hx, hy, hw, hh = hud
    tw, th = size
    right, bottom = left + max(0, width), top + max(0, height)
    tw, th = min(max(1, tw), max(1, width)), min(max(1, th), max(1, height))
    x = hx + hw - tw if corner.endswith("right") else hx
    below, above = hy + hh + margin, hy - th - margin
    candidates = (above, below) if corner.startswith("bottom") else (below, above)
    y = next((v for v in candidates if top <= v and v + th <= bottom), candidates[0])
    x = min(max(x, left), max(left, right - tw))
    y = min(max(y, top), max(top, bottom - th))
    return x, y
