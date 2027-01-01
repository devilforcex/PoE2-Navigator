import ctypes
from dataclasses import replace
import json
import subprocess
from pathlib import Path
from PySide6.QtCore import (QAbstractNativeEventFilter, QObject, QPointF, QRunnable,
                            Qt, QThreadPool, QTimer, Signal)
from PySide6.QtGui import QColor, QFont, QIcon, QLinearGradient, QPainter, QPen, QPixmap, QPolygonF
from PySide6.QtWidgets import QApplication, QFileDialog, QMenu, QMessageBox, QSystemTrayIcon, QWidget
from PySide6.QtWidgets import (QCheckBox, QComboBox, QDialog, QDialogButtonBox,
                               QLabel, QPushButton, QTableWidget, QTableWidgetItem, QVBoxLayout)
from . import windows as win
from .core import ACT2, DEFAULT_LOG, Journal, PREVIEW_ID, ROOT, ZoneTail
from .dialogs import HudDialog
from .hud import HudSettings
from .profile_ui import ProfileActions
from .vision import analyse

GOLD = "#edc879"
WHITE = "#fff4d9"
MUTED = "#c0b9ab"
NOTICE = "This product isn't affiliated with or endorsed by Grinding Gear Games in any way."


def compass(p, x, y, angle, radius=23):
    p.save()
    p.translate(x, y)
    p.setBrush(QColor("#211d19"))
    p.setPen(QPen(QColor("#976e38"), 1.4))
    p.drawEllipse(QPointF(0, 0), radius, radius)
    for _ in range(4):
        p.drawLine(0, -radius, 0, 4-radius)
        p.rotate(90)
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(QColor(GOLD))
    if angle is None:
        p.drawEllipse(QPointF(), 3, 3)
    else:
        p.rotate(angle)
        p.drawPolygon(QPolygonF([QPointF(16, 0), QPointF(-11, -9),
                                 QPointF(-6, 0), QPointF(-11, 9)]))
    p.restore()


def icon():
    pm = QPixmap(52, 52)
    pm.fill(Qt.GlobalColor.transparent)
    with QPainter(pm) as p:
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        compass(p, 26, 26, -48)
    return QIcon(pm)


class Actions(QAbstractNativeEventFilter):
    def __init__(self, owner):
        super().__init__()
        self.owner = owner
        self.registered = []

    def start(self):
        for key, n in win.KEYS.items():
            if win.register(None, key, 0x4000, 0x70+n-1):  # MOD_NOREPEAT
                self.registered.append(key)

    def close(self):
        for key in self.registered:
            win.unregister(None, key)
        self.registered.clear()

    def nativeEventFilter(self, kind, message):
        if bytes(kind) in (b"windows_generic_MSG", b"windows_dispatcher_MSG"):
            msg = ctypes.wintypes.MSG.from_address(int(message))
            if msg.message == win.HOTKEY and msg.wParam in self.registered:
                self.owner.handle(win.KEYS[msg.wParam])
                return True, 0
        return False, 0


class Results(QObject):
    ready = Signal(int, object)
    zone_ready = Signal(object, str)


class ReadZone(QRunnable):
    def __init__(self, tail, channel):
        super().__init__()
        self.tail, self.channel = tail, channel

    def run(self):
        zone = ""
        try:
            zone = self.tail.poll()
        finally:
            self.channel.zone_ready.emit(self.tail, zone)


class Scan(QRunnable):
    def __init__(self, frame, targets, generation, channel, journal=False):
        super().__init__()
        self.journal = journal
        self.args = frame, targets
        self.generation, self.channel = generation, channel

    def run(self):
        try:
            result = analyse(*self.args, journal=self.journal)
        except subprocess.TimeoutExpired:
            result = "timeout"
        except Exception:
            result = "error"
        self.channel.ready.emit(self.generation, result)


class Panel(QWidget):
    def __init__(self, c):
        super().__init__()
        self.c = c
        self.setWindowFlags(Qt.WindowType.FramelessWindowHint | Qt.WindowType.Tool |
                            Qt.WindowType.WindowStaysOnTopHint | Qt.WindowType.WindowTransparentForInput |
                            Qt.WindowType.WindowDoesNotAcceptFocus)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self.setWindowTitle("PoE2 Navigator")

    def place(self):
        screen = next((s for s in QApplication.screens() if s.name() == self.c.screen),
                      QApplication.primaryScreen())
        area = screen.availableGeometry()
        hud = self.c.hud
        logical_height = 82 if hud.compact else 355 - (30 if not hud.targets else 0) - (32 if not hud.shortcuts else 0)
        width = min(round(378*hud.scale), max(1, area.width()-36))
        height = min(round(logical_height*hud.scale), max(1, area.height()-48))
        self.resize(width, height)
        self.setWindowOpacity(hud.opacity/100)
        x = area.right()-width-18 if hud.corner.endswith("right") else area.left()+18
        y = area.bottom()-height-18 if hud.corner.startswith("bottom") else area.top()+40
        self.move(x, y)
        self.update()

    def paintEvent(self, event):
        c = self.c
        w, h = int(self.width()/c.hud.scale), int(self.height()/c.hud.scale)
        q, t = c.j.quest, c.t
        with QPainter(self) as p:
            p.scale(c.hud.scale, c.hud.scale)
            p.setRenderHint(QPainter.RenderHint.Antialiasing)
            background = QLinearGradient(0, 0, w, h)
            background.setColorAt(0, QColor(35, 40, 40, 243))
            background.setColorAt(1, QColor(13, 18, 19, 232))
            p.setPen(QPen(QColor("#8c744d"), 1))
            p.setBrush(background)
            p.drawRoundedRect(1, 1, w-2, h-2, 14, 14)

            def label(x, y, space, height, value, size=14, color=WHITE, bold=False):
                font = QFont("Segoe UI")
                font.setPixelSize(size)
                font.setBold(bold)
                p.setFont(font)
                p.setPen(QColor(color))
                flags = Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter
                if height > 36:
                    flags = int(flags) | int(Qt.TextFlag.TextWordWrap)
                else:
                    value = p.fontMetrics().elidedText(value, Qt.TextElideMode.ElideRight, space)
                p.drawText(x, y, space, height, flags, value)

            if c.hud.compact:
                label(19, 8, w-38, 29, c.display_title(), 19, WHITE, True)
                compass(p, 36, 55, c.angle, radius=14)
                label(58, 42, w-76, 25, c.status() + " · " + c.j.profile_name, 13, GOLD)
                return
            label(19, 9, 90, 22, t("АКТ", "ACT") + f" {q['act']:02}", 12, GOLD, True)
            label(111, 9, w-130, 22, c.j.profile_name + f" · {len(c.j.done & c.j.act_ids)}/{len(c.j.act_items)}", 12, MUTED)
            p.fillRect(19, 34, w-38, 2, QColor("#343d3a"))
            p.fillRect(19, 34, round((w-38)*len(c.j.done & c.j.act_ids)/max(1, len(c.j.act_items))), 2, QColor(GOLD))
            if not c.j.pending() and not c.preview:
                label(19, 44, w-38, 40, c.display_title(), 19, GOLD, True)
                label(19, 98, w-38, 90, t("Отвори „Журнал“ от иконата до часовника, за да промениш статуса или филтъра.",
                                          "Open Journal in the tray to change the filter or quest status."))
                label(19, 225, w-38, 40, c.status(), 14, GOLD)
                return
            label(19, 42, w-38, 29, c.display_title(), 21, WHITE, True)
            altars = q["id"] == "altars" and not c.boss
            label(19, 73, w-38-(155 if altars else 0), 21, c.guide_area(), 14, GOLD)
            p.fillRect(19, 99, w-38, 1, QColor("#4b5047"))
            label(19, 105, w-38, 80, c.description(), 14)
            if altars:
                for i in range(3):
                    p.fillRect(w-168+i*20, 82, 16, 4, QColor(GOLD if i < c.count else "#574a37"))
                label(w-102, 73, 84, 21, t("Олтари", "Altars")+f"  {c.count}/3", 12, MUTED)
            p.setPen(QPen(QColor("#46534d"), 1))
            p.setBrush(QColor(20, 27, 26, 205))
            p.drawRoundedRect(17, 192, w-34, 75, 9, 9)
            compass(p, 43, 229, c.angle)
            label(78, 201, w-96, 25, c.status(), 14, GOLD, True)
            label(78, 232, w-96, 23, t("Зона · ", "Area · ") + (c.zone or t("без данни", "no data")), 13, MUTED)
            if c.hud.targets:
                label(19, 275, w-38, 22, t("Цел · ", "Target · ") + (" / ".join(c.targets()) or "—"), 13)
            if c.hud.shortcuts:
                label(19, 314 if c.hud.targets else 280, w-34, 24,
                      t("F6 Карта     F7 Следващ     F8 Бос     F9 Скрий",
                        "F6 Map     F7 Next     F8 Boss     F9 Hide"), 13, MUTED)


class Controller(QObject, ProfileActions):
    def __init__(self, db):
        super().__init__()
        self.j = Journal(db)
        self.lang = self.j.get("lang", "bg")
        self.tail = None
        self.polling = None
        self.deferred_act = None
        self.zone = ""
        self.screen = self.j.get("screen")
        self.hud = HudSettings.load(self.j.get("hud"), legacy_right=self.j.get("right") == "1")
        self.count = int(self.j.get("altars", "0"))
        self.boss = self.busy = False
        self.target = None
        self.scan_window = None
        self.restart_requested = False
        self.closed = False
        self.journal_scan = False
        self.reviewing = False
        self.preview = False
        self.restore_panel = False
        self.generation, self.angle, self.message = 0, None, ""
        self.panel = Panel(self)
        self.panel.place()
        self.hotkeys = Actions(self)
        self.channel = Results(self)
        self.channel.ready.connect(self.finish, Qt.ConnectionType.QueuedConnection)
        self.channel.zone_ready.connect(self.apply_zone, Qt.ConnectionType.QueuedConnection)
        self.expiry = QTimer(self)
        self.expiry.setSingleShot(True)
        self.expiry.timeout.connect(self.expire_bearing)
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.poll)
        self.tray = QSystemTrayIcon(icon(), self)
        self.tray.setToolTip("PoE2 Navigator · " + PREVIEW_ID)
        self.menu = QMenu()
        self.menu.aboutToShow.connect(self.populate)
        self.tray.setContextMenu(self.menu)
        self.tray.activated.connect(self.activate)
        self.init_profiles()

    def t(self, bg, en):
        return bg if self.lang == "bg" else en

    def start(self):
        self.tray.show()
        self.populate()
        QApplication.instance().installNativeEventFilter(self.hotkeys)
        self.hotkeys.start()
        self.panel.show()
        if self.j.get("consent") != "yes":
            msg = self.t("F6 чете един кадър за локално OCR от центъра на PoE 2 или от целия прозорец при избран прочит на журнала. "
                         "По желание чете само събития за зона от Client.txt. Няма качване или запазване на кадри. "
                         "F6–F9 се резервират глобално до изход. Да включа ли четенето на лога?",
                         "F6 reads one central crop for local OCR, or the full game client for an explicit journal scan. "
                         "Optional Client.txt monitoring extracts area events. No frames saved or uploaded. "
                         "F6–F9 are reserved globally until exit. Enable log monitoring?")
            answer = QMessageBox.question(None, "PoE2 Navigator", msg + "\n\n" + NOTICE)
            self.j.put("log_enabled", int(answer == QMessageBox.StandardButton.Yes))
            self.j.put("consent", "yes")
        self.load_log()
        missing = [f"F{v}" for k, v in win.KEYS.items() if k not in self.hotkeys.registered]
        if missing:
            QMessageBox.warning(None, "Navigator", self.t("Заети клавиши: ", "Unavailable keys: ") + ", ".join(missing))
        self.tray.showMessage("PoE2 Navigator", self.t("Десен бутон върху иконата за куестове и прогрес.",
                                                      "Right-click the tray icon for quests and progress."))

    def load_log(self):
        self.target = None
        self.timer.stop()
        self.deferred_act = None
        self.tail = None
        self.zone = ""
        self.clear()
        if self.j.get("log_enabled") == "1":
            self.tail = ZoneTail(self.j.get("log", str(DEFAULT_LOG)))
            self.poll()
            self.timer.start(2500)

    def poll(self):
        if self.tail is not None and not self.closed and self.polling is None:
            self.polling = self.tail
            QThreadPool.globalInstance().start(ReadZone(self.tail, self.channel))

    def apply_zone(self, tail, zone):
        if self.polling is not tail:
            return
        self.polling = None
        if self.closed:
            return
        if self.tail is not tail:
            self.poll()
            return
        changed = self.zone != zone
        if changed:
            self.zone = zone
            self.target = None
            self.clear()
        if changed or self.deferred_act == self.j.profile_id:
            self.follow_act()

    def follow_act(self):
        self.deferred_act = None
        if (self.j.quest["act"] != 1 or not self.j.auto_act
                or not (self.zone in ACT2 or (self.zone or "").startswith("G2_"))):
            return
        if self.reviewing or self.busy or self.journal_scan:
            self.deferred_act = self.j.profile_id
            return
        self.j.select(self.j.act_index(2))
        self.target = None
        self.preview = self.boss = False
        self.clear()

    def set_act(self, act):
        self.deferred_act = None
        self.j.auto_act = act is None
        if act is None:
            self.follow_act()
        elif self.j.quest["act"] != act:
            self.choose(self.j.act_index(act))

    def display_title(self):
        if not self.preview and not self.j.pending():
            if self.j.only_active and self.j.act_ids - self.j.done:
                return self.t("Няма активни в този акт", "No active quests in this act")
            return self.t("Няма задачи за показване", "No matching quests")
        quest = self.j.quest
        return ("✓ " if quest["id"] in self.j.done else "") + quest["title"]

    def guide_area(self):
        quest = self.j.quest
        if not self.boss and self.zone in quest.get("guidance", {}):
            return self.zone
        return quest["area"]

    def description(self, *, boss=None):
        q = self.j.quest
        if boss is None:
            boss = self.boss
        if boss:
            b = q["boss"]
            return (b["name"] + "\n" + b[self.lang]) if b else self.t("Няма отделна бележка за бос.", "No boss note for this entry.")
        if q["id"] == "altars" and self.zone == "Freythorn":
            if self.count == 3:
                return self.t("Влез в The Cultists’ Conquest. Активирай последния олтар, победи краля и използвай Gembloom Skull. После говори с Finn.",
                              "Enter The Cultists’ Conquest. Start the last altar, defeat the King, use the Gembloom Skull, then speak to Finn.")
            return self.t("Потърси Ritual Altar до checkpoint. След всяка победа отбележи броя от иконата до часовника.",
                          "Find a Ritual Altar by a checkpoint. Set your cleared count from the tray after each ritual.")
        manual = q.get("manual_targets", {})
        if self.target in manual:
            return manual[self.target][self.lang]
        return q.get("guidance", {}).get(self.zone, q)[self.lang]

    def available_targets(self):
        if self.j.quest.get("manual_targets"):
            return list(self.j.quest["manual_targets"])
        labels = self.j.targets(self.zone)
        if self.j.quest["id"] == "altars" and self.zone == "Freythorn":
            labels = labels[1:] if self.count == 3 else ["Ritual Altar"]
        return labels

    def targets(self):
        labels = self.available_targets()
        if self.target in labels:
            return [self.target]
        return [] if self.j.quest.get("manual_targets") else labels

    def select_target(self, label):
        self.target = label
        self.clear()

    def status(self):
        if self.journal_scan and not self.message:
            return self.t("F6 · прочети целия прозорец", "F6 · scan full game window")
        if not self.message and not self.j.pending() and not self.preview:
            return self.t("Няма задачи · виж журнала", "No matches · check journal")
        if not self.message and not self.targets():
            if self.j.quest.get("manual_targets"):
                return self.t("Избери „Цел за F6“ от менюто", "Choose F6 target in tray")
            return self.t("Няма цел за F6 · виж журнала", "No F6 target · check journal")
        if self.angle is not None:
            return self.message
        return {"busy": self.t("Разчитам надписите…", "Reading labels…"),
                "focus": self.t("Активирай PoE 2 и натисни F6", "Focus PoE 2 and press F6"),
                "expired": self.t("Посоката изтече · F6 за нова", "Bearing expired · F6 to refresh"),
                "none": self.t("Не виждам търсения надпис", "No target label found"),
                "centre": self.t("Целта е близо до центъра", "Target near map centre"),
                "ambiguous": self.t("Няколко цели · виж менюто F6", "Multiple matches · see F6 menu"),
                "timeout": self.t("OCR се забави · опитай пак", "OCR timed out · retry"),
                "error": self.t("Грешка при OCR • виж README", "OCR failed · see README"),
                "capture": self.t("Провери режима на прозореца", "Check game window mode"),
                "": self.t("Tab · центрирай картата → F6", "Tab · centre map → F6")}[self.message]

    def expire_bearing(self):
        if self.angle is not None:
            self.angle = None
            self.message = "expired"
            self.panel.update()

    def clear(self):
        self.generation += 1
        self.expiry.stop()
        self.angle, self.message = None, ""
        self.panel.update()

    def choose(self, idx, *, preview=False):
        self.preview = preview
        self.target = None
        self.j.select(idx)
        self.boss = False
        self.clear()
        self.panel.show()

    def activate(self, reason):
        if reason == QSystemTrayIcon.ActivationReason.Trigger:
            self.handle(9)

    def handle(self, n):
        if self.reviewing or self.closed:
            return
        if n == 9:
            visible = self.panel.isVisible() or self.restore_panel
            self.restore_panel = False
            self.clear()
            self.panel.setVisible(not visible)
        elif n == 7:
            self.choose(self.j.next_index())
        elif n == 8:
            self.boss = not self.boss
            if not self.restore_panel:
                self.panel.show()
            self.panel.update()
        elif n == 6 and not self.busy and self.panel.isVisible():
            if not self.journal_scan and not self.j.pending() and not self.preview:
                return
            self.clear()
            if not self.journal_scan and not self.targets():
                return
            hwnd = win.game_window()
            if not hwnd:
                self.message = "focus"
                return
            self.busy = True
            self.scan_window = hwnd
            self.restore_panel = True
            self.panel.hide()
            ticket = self.generation
            journal, self.journal_scan = self.journal_scan, False
            QTimer.singleShot(90, lambda: self.capture(hwnd, ticket, journal))

    def capture(self, hwnd, ticket, journal=False):
        restore, self.restore_panel = self.restore_panel, False
        if ticket != self.generation or self.closed:
            self.busy = False
            if not self.closed and restore:
                self.panel.show()
            return
        try:
            if win.game_window() != hwnd:
                self.message = "focus"
                self.busy = False
                return
            frame = win.snapshot(hwnd, journal=True) if journal else win.snapshot(hwnd)
            self.screen = win.monitor_name(hwnd)
            self.panel.place()
            self.message = "busy"
            targets = list(dict.fromkeys(q["title"] for q in self.j.items)) if journal else self.targets()
            QThreadPool.globalInstance().start(Scan(frame, targets, ticket, self.channel, journal))
        except Exception:
            self.message = "capture"
            self.busy = False
        finally:
            self.panel.show()
            self.panel.update()

    def finish(self, ticket, result):
        self.busy = False
        if ticket != self.generation or self.closed:
            return
        if self.scan_window and win.game_window() != self.scan_window:
            self.message = "focus"
        elif isinstance(result, set):
            self.review(result)
            return
        elif isinstance(result, tuple):
            self.message, self.angle = result
        else:
            self.message = result or "none"
        if self.angle is not None:
            self.expiry.start(7500)
        self.panel.update()

    def set_log(self):
        path, _ = QFileDialog.getOpenFileName(None, "Client.txt", "", "Client.txt (Client.txt)",
                                               options=QFileDialog.Option.DontUseNativeDialog)
        if path and Path(path).name.casefold() == "client.txt":
            self.j.put("log", path)
            self.j.put("log_enabled", 1)
            self.load_log()

    def toggle_log(self):
        self.j.put("log_enabled", int(self.tail is None))
        self.load_log()

    def language(self):
        self.lang = "en" if self.lang == "bg" else "bg"
        self.j.put("lang", self.lang)
        self.panel.update()

    def set_count(self, value):
        self.target = None
        self.count = value
        self.j.put("altars", value)
        self.clear()

    def switch_side(self):
        corner = self.hud.corner.replace("right", "left") if self.hud.corner.endswith("right") else self.hud.corner.replace("left", "right")
        self.set_hud(replace(self.hud, corner=corner))

    def set_hud(self, settings):
        self.hud = settings
        self.j.put("hud", settings.dump())
        self.panel.place()
        self.panel.update()

    def hud_settings(self):
        with self.modal():
            dialog = HudDialog(self.hud, self.t)
            if dialog.exec():
                self.set_hud(dialog.settings())

    def toggle_compact(self):
        self.set_hud(replace(self.hud, compact=not self.hud.compact))

    def undo_progress(self):
        if self.j.undo_progress():
            self.boss = self.preview = self.journal_scan = False
            self.target = None
            self.count = int(self.j.get("altars", "0"))
            self.clear()

    def profile(self):
        data = json.loads((ROOT / "data/ranger.json").read_text(encoding="utf-8"))
        pairs = [skill + " · " + " + ".join(gems) for skill, gems in data["supports"].items()]
        QMessageBox.information(None, data["name"], data[self.lang] + "\n\n" + "\n".join(pairs) + "\n\n" + NOTICE)

    def help_f6(self):
        body = self.t(
            "Няма стрелка? Активирай играта, центрирай Tab картата и провери дали английският надпис "
            "се вижда в централната част. Натисни F6 веднъж. При зает клавиш затвори конфликтното приложение и рестартирай Navigator.\n\n"
            "Грешна посока? Провери зоната, куеста и броя олтари. Избери конкретен надпис от „Цел за F6“. "
            "При повторен надпис или цел до центъра компасът остава неутрален. Стрелката сочи надпис, не маршрут.",
            "No arrow? Focus the game, centre the Tab map and check that the English label is in the central area. "
            "Press F6 once. If the hotkey is taken, close the conflicting app and restart Navigator.\n\n"
            "Wrong direction? Check the zone, quest and altar count. Choose a label under F6 target. "
            "Duplicate matches and targets near the centre leave the compass neutral. The arrow points to text, not a route.")
        labels = self.targets() if self.preview or self.j.pending() else []
        zone = self.zone or self.t("неизвестна", "unknown")
        details = [self.display_title(), self.t("Зона · ", "Area · ") + zone,
                   self.t("Цел · ", "Target · ") + (" / ".join(labels) or "—"), self.status()]
        QMessageBox.information(None, "Navigator · F6", "\n".join(details) + "\n\n" + body)

    def questions(self):
        from .questions import Questions
        if self.busy or self.reviewing:
            return
        with self.modal():
            Questions(self).exec()

    def arm_journal(self):
        self.clear()
        self.journal_scan = not self.journal_scan
        self.panel.show()

    def review(self, found=None, *, incoming=None):
        self.clear()
        t, j = self.t, self.j
        dialog = QDialog()
        dialog.setWindowTitle(t("Журнал · Акт ", "Journal · Act ") + str(j.quest["act"]))
        dialog.resize(535, 570)
        layout = QVBoxLayout(dialog)
        draft = incoming["progress"] if incoming else None
        done = set(draft["done"]) if draft else j.done
        active = set(draft["active"]) if draft else j.active
        changed = ((done ^ j.done) | (active ^ j.active)) & j.act_ids
        if incoming:
            notice = QLabel(t("Архив", "Backup") + " · " + incoming["name"] + "\n" +
                            t("Текущ герой", "Current character") + " · " + j.profile_name + "\n" +
                            t("Променени задачи", "Changed quests") + f" · {len(changed)}")
            notice.setTextFormat(Qt.TextFormat.PlainText)
            notice.setWordWrap(True)
            layout.addWidget(notice)
        if found is not None:
            current = {q["title"] for q in j.act_items}
            other = {q["title"] for q in j.items if q["act"] != j.quest["act"]}
            foreign = found - current
            shared = found & current & other
            found = found & current
            layout.addWidget(QLabel(t("В този акт", "In this act") + f" · {len(found)}"))
            for titles, heading in (
                (foreign, t("Друг акт · провери избора от меню „Акт“", "Other act · check the Act menu")),
                (shared, t("Срещат се в няколко акта · провери ръчно", "Shared across acts · verify manually")),
            ):
                if titles:
                    warning = QLabel(heading + " · " + ", ".join(sorted(titles)))
                    warning.setWordWrap(True)
                    layout.addWidget(warning)
        info = QLabel(t("Избери статуса на задачите. Звездата показва видим надпис. Само ти определяш кои задачи са завършени.",
                        "Set quest status manually. A star means the title was visible. Only you decide which quests are complete."))
        if incoming:
            info.setText(t("Провери разликите най-горе. Записът заменя статусите и филтъра за F7. Билдът и олтарите се запазват.",
                           "Review changes at the top. Save replaces quest statuses and the F7 filter. Build and altar count stay unchanged."))
        info.setWordWrap(True)
        layout.addWidget(info)
        rows = sorted(j.act_items, key=lambda q: q["id"] not in changed if incoming else q["title"] not in (found or set()))
        headers = [t("Задача", "Quest"), t("Нов статус", "New status") if incoming else t("Статус", "Status")]
        if incoming:
            dialog.resize(680, 600)
            headers.append(t("Сега", "Current"))
        table = QTableWidget(len(rows), len(headers))
        table.setHorizontalHeaderLabels(headers)
        table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        table.setColumnWidth(0, 300)
        if incoming:
            table.setColumnWidth(1, 150)
        table.horizontalHeader().setStretchLastSection(True)
        layout.addWidget(table)
        controls = {}
        for i, q in enumerate(rows):
            key, title = q["id"], q["title"]
            table.setItem(i, 0, QTableWidgetItem(("★ " if found and title in found else "") + title))
            box = QComboBox()
            box.addItems([t("Неуточнена", "Unknown"), t("Активна", "Active"), t("Завършена", "Done")])
            if incoming:
                old = box.itemText(2 if key in j.done else int(key in j.active))
                table.setItem(i, 2, QTableWidgetItem(old))
            box.setCurrentIndex(2 if key in done else int(key in active))
            table.setCellWidget(i, 1, box)
            controls[key] = box
        only = QCheckBox(t("F7 и Предишен · само активните", "F7 and Previous · active only"))
        only.setChecked(draft["only_active"] if draft else j.only_active)
        if found is not None:
            matched = {q["id"] for q in rows if q["title"] in found}
            use_visible = QPushButton(t("Само разпознатите като активни", "Use only recognized titles as active"))
            use_visible.setAutoDefault(False)
            safe = {q["id"] for q in rows if q["title"] in found - shared}
            append_visible = QPushButton(t("Добави разпознатите без замяна", "Add matches without replacing"))
            append_visible.setAutoDefault(False)
            append_visible.setEnabled(bool(safe - j.done))
            layout.addWidget(append_visible)

            def add_matches():
                for key in safe:
                    if controls[key].currentIndex() == 0:
                        controls[key].setCurrentIndex(1)

            append_visible.clicked.connect(add_matches)
            use_visible.setEnabled(bool(matched - j.done) and not (foreign or shared))
            layout.addWidget(use_visible)
            explain = QLabel(t(
                "Бутонът запазва завършените. Останалите активни извън списъка стават неуточнени. Провери редовете преди запис.",
                "Done entries stay done. Other active entries outside the matches become unknown. Review the rows before saving."))
            if foreign or shared:
                explain.setText(t("Замяната е изключена. Добавянето включва само еднозначните заглавия от този акт. Останалите провери ръчно.",
                                  "Replacement disabled. Add only includes unique titles from this act. Check the rest manually."))
            elif not matched:
                explain.setText(t("Няма съвпадения. Покажи английския списък със задачи и опитай отново.",
                                  "No matches. Show the English quest list and retry."))
            elif not matched - j.done:
                explain.setText(t("Всички разпознати задачи са завършени. Провери статуса им ръчно.",
                                  "All matches are marked done. Check their status manually."))
            explain.setWordWrap(True)
            layout.addWidget(explain)

            def stage_visible():
                if not any(controls[key].currentIndex() != 2 for key in matched):
                    return
                for key, box in controls.items():
                    if box.currentIndex() != 2:
                        box.setCurrentIndex(int(key in matched))
                only.setChecked(True)

            use_visible.clicked.connect(stage_visible)
        layout.addWidget(only)
        follow = QComboBox()
        follow.setObjectName("followQuest")
        follow.setAccessibleName(t("Покажи след запис", "Show after saving"))

        def refresh_follow():
            selected = follow.currentData()
            follow.clear()
            follow.addItem(t("Без промяна на целта, ако е налична", "Keep current target if available"))
            for item in rows:
                if controls[item["id"]].currentIndex() == 1:
                    follow.addItem(item["title"], item["id"])
            follow.setCurrentIndex(max(0, follow.findData(selected)))
            follow.setEnabled(follow.count() > 1)

        for box in controls.values():
            box.currentIndexChanged.connect(refresh_follow)
        refresh_follow()
        layout.addWidget(QLabel(t("Покажи след запис · активна задача", "Show after saving · active quest")))
        layout.addWidget(follow)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Save | QDialogButtonBox.StandardButton.Cancel)
        buttons.button(QDialogButtonBox.StandardButton.Save).setText(t("Запази", "Save"))
        buttons.button(QDialogButtonBox.StandardButton.Cancel).setText(t("Отказ", "Cancel"))
        buttons.accepted.connect(dialog.accept)
        buttons.rejected.connect(dialog.reject)
        layout.addWidget(buttons)
        visible = self.panel.isVisible()
        self.reviewing = True
        self.panel.hide()
        try:
            if dialog.exec() and not self.closed:
                active = {k for k, box in controls.items() if box.currentIndex() == 1}
                done = {k for k, box in controls.items() if box.currentIndex() == 2}
                previous = j.index
                j.save_progress(done | (j.done - controls.keys()), active | (j.active - controls.keys()),
                                only.isChecked(), follow=follow.currentData())
                if previous != j.index:
                    self.target = None
                    self.boss = False
                if j.quest["id"] not in j.pending():
                    self.choose(j.next_index())
                self.preview = False
        finally:
            self.reviewing = False
            if not self.closed:
                self.panel.setVisible(visible)
                self.panel.update()

    def populate(self):
        t, menu = self.t, self.menu
        menu.clear()
        def add(m, text, callback):
            action = m.addAction(text)
            action.triggered.connect(lambda checked=False: callback())
            return action
        add(menu, t("Покажи / скрий", "Show / hide") + "    F9", lambda: self.handle(9))
        add(menu, t("Журнал · редактирай прогреса", "Journal · edit progress"), self.review)
        undo = menu.addAction(t("Отмени последната промяна на прогреса", "Undo last progress change"))
        undo.setEnabled(self.j.profiles.can_undo(self.j.profile_id))
        undo.triggered.connect(self.undo_progress)
        profiles = menu.addMenu(t("Герои и профили", "Characters and profiles"))
        self.profile_menu(profiles)
        add(menu, t("Отмени прочита на журнала", "Cancel journal scan") if self.journal_scan else
            t("Следващ F6 · журнал (цял прозорец)", "Next F6 · journal (full window)"), self.arm_journal)
        targets = menu.addMenu(t("Цел за F6", "F6 target"))
        has_selection = self.preview or bool(self.j.pending())
        targets.setEnabled(has_selection and bool(self.available_targets()))
        for item in [None, *self.available_targets()]:
            if self.j.quest.get("manual_targets"):
                title = item or t("Начална стъпка · без стрелка", "Initial step · no arrow")
                if item == "Checkpoint":
                    title += t(" · само ориентир", " · landmark only")
            else:
                title = item or t("Всички надписи", "All labels")
            add(targets, ("✓ " if item == self.target else "") + title, lambda item=item: self.select_target(item))
        add(menu, t("Помощ за F6", "F6 help"), self.help_f6)
        qa = menu.addAction(t("Въпроси и отговори…", "Questions and answers…"))
        qa.setEnabled(not self.busy and not self.reviewing)
        qa.triggered.connect(self.questions)
        acts = menu.addMenu(t("Акт", "Act"))
        auto = self.j.auto_act
        add(acts, ("✓ " if auto else "") + t("Автоматично към Акт 2", "Auto-advance to Act 2"),
            lambda: self.set_act(None))
        for act in sorted({q["act"] for q in self.j.items}):
            current = self.j.quest["act"] == act
            mark = ("› " if auto else "✓ ") if current else ""
            add(acts, mark + t("Акт ", "Act ") + str(act), lambda act=act: self.set_act(act))
        groups = {}
        for i, q in enumerate(self.j.items):
            if q["act"] != self.j.quest["act"]:
                continue
            key = q["kind"]
            if key not in groups:
                name = {"quest":t("Куестове", "Quests"), "bonus":t("Бонуси", "Bonuses"),
                        "event":t("Допълнителни", "Extras"), "shadow":"Shadow"}[key]
                groups[key] = menu.addMenu(name)
            mark = "✓ " if q["id"] in self.j.done else ""
            add(groups[key], ("› " if i == self.j.index else "") + mark + q["title"], lambda i=i: self.choose(i, preview=True))
        add(menu, t("Предишен", "Previous"), lambda: self.choose(self.j.next_index(-1)))
        add(menu, t("Следващ", "Next") + "    F7", lambda: self.handle(7))
        done = self.j.quest["id"] in self.j.done
        add(menu, t("Отмени завършване", "Mark incomplete") if done else t("Отбележи като завършен", "Mark complete"),
            self.toggle_complete).setEnabled(has_selection)
        counts = menu.addMenu(t("Олтари във Freythorn", "Freythorn altars"))
        counts.menuAction().setVisible(self.j.quest["act"] == 1)
        for i in range(4):
            add(counts, ("✓ " if self.count == i else "") + str(i) + "/3", lambda i=i: self.set_count(i))
        add(menu, t("Бележка за боса", "Boss note") + "    F8", lambda: self.handle(8))
        add(menu, t("Ranger · справка", "Ranger reference") + " · Lightning Arrow", self.profile)
        menu.addSeparator()
        add(menu, t("Настройки на HUD…", "HUD settings…"), self.hud_settings)
        add(menu, ("✓ " if self.hud.compact else "") + t("Компактен HUD", "Compact HUD"), self.toggle_compact)
        add(menu, t("Премести ляво / дясно", "Move left / right"), self.switch_side)
        add(menu, "English" if self.lang == "bg" else "Български", self.language)
        add(menu, t("Избери Client.txt…", "Select Client.txt…"), self.set_log)
        add(menu, t("Спри лога", "Disable log") if self.tail else t("Включи лога", "Enable log"), self.toggle_log)
        add(menu, t("Рестартирай Navigator", "Restart Navigator"), self.restart).setEnabled(self.can_restart())
        add(menu, t("Изход", "Quit"), QApplication.quit)

    def can_restart(self):
        return not (self.closed or self.busy or self.reviewing or self.import_busy or self.restart_requested
                    or QApplication.activeModalWidget())

    def restart(self):
        if self.can_restart():
            self.restart_requested = True
            QApplication.quit()

    def toggle_complete(self):
        if not self.preview and not self.j.pending():
            return
        self.j.toggle()
        self.choose(self.j.index if self.j.quest["id"] in self.j.pending() else self.j.next_index())

    def close(self):
        self.closed = True
        self.clear()
        self.panel.hide()
        self.timer.stop()
        self.hotkeys.close()
        QApplication.instance().removeNativeEventFilter(self.hotkeys)
        self.tray.hide()
        QThreadPool.globalInstance().waitForDone()
        self.j.close()
