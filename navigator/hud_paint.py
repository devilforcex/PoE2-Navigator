"""Paint the passive, click-through HUD. All coordinates are logical pixels."""
from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QFont, QFontMetricsF, QLinearGradient, QPen, QPolygonF

BG = "#101012"
EDGE = "#472b30"
TEXT = "#f0e9e9"
MUTED = "#b4a9ab"
GOLD = "#ff5964"
TEAL = "#ff737d"
DIM = "#49383c"


def layout_size(hud):
    if hud.compact:
        return 352, 84
    return 420, 282 + 25 * int(hud.targets) + 28 * int(hud.shortcuts)


def altar_segments(width=420):
    return [(width - 48 + i * 12, 114) for i in range(3)]


def font(size, weight=QFont.Weight.Normal):
    f = QFont("Segoe UI")
    f.setPixelSize(size)
    f.setWeight(weight)
    return f


def one(p, rect, value, size=13, color=TEXT, weight=QFont.Weight.Normal, right=False):
    f = font(size, weight)
    p.setFont(f)
    p.setPen(QColor(color))
    value = QFontMetricsF(f).elidedText(str(value), Qt.TextElideMode.ElideRight, max(1, rect.width()))
    align = Qt.AlignmentFlag.AlignRight if right else Qt.AlignmentFlag.AlignLeft
    p.drawText(rect, align | Qt.AlignmentFlag.AlignVCenter, value)


def lines(p, rect, value, size, color, max_lines, weight=QFont.Weight.Normal):
    f = font(size, weight)
    m = QFontMetricsF(f)
    words = str(value).split()
    out, current = [], ""
    for word in words:
        trial = (current + " " + word).strip()
        if current and m.horizontalAdvance(trial) > rect.width():
            out.append(current)
            current = word
        else:
            current = trial
    if current:
        out.append(current)
    if len(out) > max_lines:
        out = out[:max_lines - 1] + [" ".join(out[max_lines - 1:])]
    p.setFont(f)
    p.setPen(QColor(color))
    y = rect.top() + m.ascent()
    for line in out:
        line = m.elidedText(line, Qt.TextElideMode.ElideRight, rect.width())
        p.drawText(QPointF(rect.left(), y), line)
        y += m.lineSpacing()


def rounded(p, rect, color, border=None, radius=8):
    p.setPen(QPen(QColor(border), 1) if border else Qt.PenStyle.NoPen)
    p.setBrush(QColor(color))
    p.drawRoundedRect(rect, radius, radius)


def compass(p, x, y, angle, radius=19):
    p.save()
    p.translate(x, y)
    p.setPen(QPen(QColor(EDGE), 1))
    p.setBrush(QColor("#100e10"))
    p.drawEllipse(QPointF(0, 0), radius, radius)
    for i in range(12):
        p.setPen(QPen(QColor(MUTED if i % 3 == 0 else DIM), 1))
        p.drawLine(QPointF(0, -radius + 2), QPointF(0, -radius + (6 if i % 3 == 0 else 4)))
        p.rotate(30)
    if angle is None:
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(MUTED))
        p.drawEllipse(QPointF(0, 0), 2.5, 2.5)
    else:
        p.rotate(float(angle))
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(TEAL))
        p.drawPolygon(QPolygonF([QPointF(radius - 6, 0), QPointF(-radius + 8, -6),
                                  QPointF(-radius + 11, 0), QPointF(-radius + 8, 6)]))
    p.restore()


def paint(p, c, width, height):
    w, h = layout_size(c.hud)
    # Fit even on a small display; Qt already handles the device pixel ratio.
    scale = min(width / w, height / h)
    p.save()
    p.scale(scale, scale)
    p.setRenderHint(p.RenderHint.Antialiasing)
    bg = QLinearGradient(0, 0, w, h)
    bg.setColorAt(0, QColor(25, 20, 23, 248))
    bg.setColorAt(1, QColor(12, 12, 14, 245))
    p.setPen(QPen(QColor(EDGE), 1))
    p.setBrush(bg)
    p.drawRoundedRect(QRectF(1, 1, w - 2, h - 2), 12, 12)
    rounded(p, QRectF(16, 1, 42, 3), GOLD, radius=1)
    if c.hud.compact:
        one(p, QRectF(16, 8, w - 32, 29), c.display_title(), 19, TEXT, QFont.Weight.DemiBold)
        compass(p, 31, 57, c.angle, 14)
        one(p, QRectF(52, 43, w - 68, 28), c.status(), 13, TEAL if c.angle is not None else MUTED)
        p.restore()
        return

    q, t = c.j.quest, c.t
    rounded(p, QRectF(16, 11, 70, 23), "#301a20", radius=6)
    one(p, QRectF(23, 11, 60, 23), t("АКТ", "ACT") + f" {q['act']:02}", 12, GOLD, QFont.Weight.DemiBold)
    one(p, QRectF(98, 11, w - 114, 23), c.j.profile_name, 13, MUTED, right=True)
    total = max(1, len(c.j.act_items))
    done = len(c.j.done & c.j.act_ids)
    rounded(p, QRectF(16, 39, w - 32, 3), "#382629", radius=1)
    if done:
        rounded(p, QRectF(16, 39, (w - 32) * done / total, 3), GOLD, radius=1)
    lines(p, QRectF(16, 48, w - 32, 51), c.display_title(), 21, TEAL, 2, QFont.Weight.DemiBold)
    altars = q["id"] == "altars" and not c.boss and (c.j.pending() or c.preview)
    one(p, QRectF(16, 102, w - (154 if altars else 32), 22),
        c.guide_area(), 14, TEAL, QFont.Weight.DemiBold)
    if altars:
        one(p, QRectF(w - 135, 102, 82, 22), t("Олтари", "Altars") + f" {c.count}/3", 12, MUTED)
        for i, (x, y) in enumerate(altar_segments(w)):
            p.fillRect(QRectF(x, y, 9, 4), QColor(GOLD if i < c.count else "#4b252a"))
    p.fillRect(QRectF(16, 130, w - 32, 1), QColor(EDGE))
    description = c.description()
    if not c.j.pending() and not c.preview:
        description = t("Отвори „Журнал“, за да промениш статуса или филтъра.",
                        "Open Journal to change the filter or quest status.")
    lines(p, QRectF(16, 139, w - 32, 72), description, 15, TEXT, 4)
    rounded(p, QRectF(16, 218, w - 32, 55), "#1c1518", EDGE, 9)
    compass(p, 43, 245, c.angle)
    one(p, QRectF(72, 222, w - 90, 24), c.status(), 14,
        TEAL if c.angle is not None else GOLD, QFont.Weight.DemiBold)
    one(p, QRectF(72, 246, w - 90, 23), t("Зона · ", "Area · ") +
        (c.zone or t("без данни", "no data")), 13, MUTED)
    y = 279
    if c.hud.targets:
        one(p, QRectF(16, y, w - 32, 22), t("Цел · ", "Target · ") + (" / ".join(c.targets()) or "—"), 13, MUTED)
        y += 25
    if c.hud.shortcuts:
        one(p, QRectF(16, y, w - 32, 22),
            t("F6 Карта   F7 Следващ   F8 Бос   F9 Скрий   F10 Панел",
              "F6 Map   F7 Next   F8 Boss   F9 Hide   F10 Panel"), 12, MUTED)
    p.restore()
