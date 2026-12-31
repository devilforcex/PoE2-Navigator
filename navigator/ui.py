import ctypes
import json
import subprocess
from pathlib import Path
from PySide6.QtCore import (QAbstractNativeEventFilter, QObject, QPointF, QRunnable,
                            Qt, QThreadPool, QTimer, Signal)
from PySide6.QtGui import QColor, QFont, QIcon, QPainter, QPen, QPixmap, QPolygonF
from PySide6.QtWidgets import QApplication, QFileDialog, QMenu, QMessageBox, QSystemTrayIcon, QWidget
from . import windows as win
from .core import DEFAULT_LOG, Journal, ROOT, ZoneTail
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


class Scan(QRunnable):
    def __init__(self, frame, targets, generation, channel):
        super().__init__()
        self.args = frame, targets
        self.generation, self.channel = generation, channel

    def run(self):
        try:
            result = analyse(*self.args)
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
        width = min(378, area.width()-24)
        self.resize(width, 355)
        self.move(area.right()-width-18 if self.c.right else area.left()+18, area.top()+40)
        self.update()

    def paintEvent(self, event):
        c, w = self.c, self.width()
        q, t = c.j.quest, c.t
        with QPainter(self) as p:
            p.setRenderHint(QPainter.RenderHint.Antialiasing)
            p.setPen(QPen(QColor("#97703c"), 1))
            p.setBrush(QColor(13, 14, 17, 231))
            p.drawRoundedRect(1, 1, w-2, self.height()-2, 14, 14)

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

            label(19, 12, w-96, 20, t("АКТ", "ACT") + f" {q['act']}    /    {len(c.j.done)} · {len(c.j.items)}", 12, GOLD, True)
            label(19, 37, w-40, 30, ("✓ " if q["id"] in c.j.done else "") + q["title"], 21, WHITE, True)
            label(19, 69, w-38, 21, c.guide_area(), 14, GOLD)
            label(19, 96, w-38, 90, c.description(), 14)
            if q["id"] == "altars" and not c.boss:
                for i in range(3):
                    p.fillRect(20+i*32, 194, 27, 4, QColor(GOLD if i < c.count else "#574a37"))
                label(124, 185, w-140, 21, t("Олтари", "Altars")+f"  {c.count}/3", 12, MUTED)
            p.fillRect(19, 212, w-38, 1, QColor("#5f4931"))
            compass(p, 43, 247, c.angle)
            label(80, 222, w-95, 23, c.status(), 14, GOLD, True)
            label(80, 248, w-95, 22, t("Лог · ", "Log · ") + (c.zone or t("без данни", "no data")), 13, MUTED)
            label(19, 275, w-38, 22, t("Цел · ", "Target · ") + " / ".join(c.targets()), 13)
            label(19, 314, w-34, 24, t("F6 Карта     F7 Следващ     F8 Бос     F9 Скрий",
                                       "F6 Map     F7 Next     F8 Boss     F9 Hide"), 13, MUTED)


class Controller(QObject):
    def __init__(self, db):
        super().__init__()
        self.j = Journal(db)
        self.lang = self.j.get("lang", "bg")
        self.tail = None
        self.zone = ""
        self.screen = self.j.get("screen")
        self.right = self.j.get("right") == "1"
        self.count = int(self.j.get("altars", "0"))
        self.boss = self.busy = False
        self.target = None
        self.scan_window = None
        self.closed = False
        self.restore_panel = False
        self.generation, self.angle, self.message = 0, None, ""
        self.panel = Panel(self)
        self.panel.place()
        self.hotkeys = Actions(self)
        self.channel = Results(self)
        self.channel.ready.connect(self.finish, Qt.ConnectionType.QueuedConnection)
        self.expiry = QTimer(self)
        self.expiry.setSingleShot(True)
        self.expiry.timeout.connect(self.clear)
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.poll)
        self.tray = QSystemTrayIcon(icon(), self)
        self.tray.setToolTip("PoE2 Navigator")
        self.menu = QMenu()
        self.menu.aboutToShow.connect(self.populate)
        self.tray.setContextMenu(self.menu)
        self.tray.activated.connect(self.activate)

    def t(self, bg, en):
        return bg if self.lang == "bg" else en

    def start(self):
        self.tray.show()
        self.populate()
        QApplication.instance().installNativeEventFilter(self.hotkeys)
        self.hotkeys.start()
        self.panel.show()
        if self.j.get("consent") != "yes":
            msg = self.t("F6 чете един кадър от центъра на активния прозорец на PoE 2 за локално OCR. "
                         "По желание чете само събития за зона от Client.txt. Няма качване или запазване на кадри. "
                         "F6–F9 се резервират глобално до изход. Да включа ли четенето на лога?",
                         "F6 reads one central crop of the active PoE 2 window for local OCR. "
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
        self.tail = None
        self.zone = ""
        self.clear()
        if self.j.get("log_enabled") == "1":
            self.tail = ZoneTail(self.j.get("log", str(DEFAULT_LOG)))
            self.poll()
            self.timer.start(2500)

    def poll(self):
        if self.tail:
            zone = self.tail.poll()
            if self.zone != zone:
                self.target = None
                self.zone = zone
                self.clear()

    def guide_area(self):
        quest = self.j.quest
        if not self.boss and self.zone in quest.get("guidance", {}):
            return self.zone
        return quest["area"]

    def description(self):
        q = self.j.quest
        if self.boss:
            b = q["boss"]
            return (b["name"] + "\n" + b[self.lang]) if b else self.t("Няма отделна бележка за бос.", "No boss note for this entry.")
        if q["id"] == "altars" and self.zone == "Freythorn":
            if self.count == 3:
                return self.t("Влез в The Cultists’ Conquest. Активирай последния олтар, победи краля и използвай Gembloom Skull. После говори с Finn.",
                              "Enter The Cultists’ Conquest. Start the last altar, defeat the King, use the Gembloom Skull, then speak to Finn.")
            return self.t("Потърси Ritual Altar до checkpoint. След всяка победа отбележи броя от иконата до часовника.",
                          "Find a Ritual Altar by a checkpoint. Set your cleared count from the tray after each ritual.")
        return q.get("guidance", {}).get(self.zone, q)[self.lang]

    def available_targets(self):
        labels = self.j.targets(self.zone)
        if self.j.quest["id"] == "altars" and self.zone == "Freythorn":
            labels = labels[1:] if self.count == 3 else ["Ritual Altar"]
        return labels

    def targets(self):
        labels = self.available_targets()
        return [self.target] if self.target in labels else labels

    def select_target(self, label):
        self.target = label
        self.clear()

    def status(self):
        if self.angle is not None:
            return self.message
        return {"busy": self.t("Разчитам надписите…", "Reading labels…"),
                "focus": self.t("Активирай PoE 2 и натисни F6", "Focus PoE 2 and press F6"),
                "none": self.t("Не виждам търсения надпис", "No target label found"),
                "centre": self.t("Целта е близо до центъра", "Target near map centre"),
                "ambiguous": self.t("Няколко цели · виж менюто F6", "Multiple matches · see F6 menu"),
                "timeout": self.t("OCR се забави · опитай пак", "OCR timed out · retry"),
                "error": self.t("Грешка при OCR • виж README", "OCR failed · see README"),
                "capture": self.t("Провери режима на прозореца", "Check game window mode"),
                "": self.t("Tab · центрирай картата → F6", "Tab · centre map → F6")}[self.message]

    def clear(self):
        self.generation += 1
        self.expiry.stop()
        self.angle, self.message = None, ""
        self.panel.update()

    def choose(self, idx):
        self.target = None
        self.j.select(idx)
        self.boss = False
        self.clear()
        self.panel.show()

    def activate(self, reason):
        if reason == QSystemTrayIcon.ActivationReason.Trigger:
            self.handle(9)

    def handle(self, n):
        if n == 9:
            visible = self.panel.isVisible() or self.restore_panel
            self.restore_panel = False
            self.clear()
            self.panel.setVisible(not visible)
        elif n == 7:
            self.choose(self.j.index+1)
        elif n == 8:
            self.boss = not self.boss
            self.panel.show()
            self.panel.update()
        elif n == 6 and not self.busy and self.panel.isVisible():
            self.clear()
            hwnd = win.game_window()
            if not hwnd:
                self.message = "focus"
                return
            self.busy = True
            self.scan_window = hwnd
            self.restore_panel = True
            self.panel.hide()
            ticket = self.generation
            QTimer.singleShot(90, lambda: self.capture(hwnd, ticket))

    def capture(self, hwnd, ticket):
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
            frame = win.snapshot(hwnd)
            self.screen = win.monitor_name(hwnd)
            self.panel.place()
            self.message = "busy"
            targets = self.targets()
            QThreadPool.globalInstance().start(Scan(frame, targets, ticket, self.channel))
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
        elif isinstance(result, tuple):
            self.message, self.angle = result
        else:
            self.message = result or "none"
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
        self.right = not self.right
        self.j.put("right", int(self.right))
        self.panel.place()

    def profile(self):
        data = json.loads((ROOT / "data/ranger.json").read_text(encoding="utf-8"))
        QMessageBox.information(None, data["name"], data[self.lang] + "\n\n" + "\n".join(data["supports"]) + "\n\n" + NOTICE)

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
        QMessageBox.information(None, "Navigator · F6", self.j.quest["title"] + "\n" +
                                " / ".join(self.targets()) + "\n\n" + body)

    def populate(self):
        t, menu = self.t, self.menu
        menu.clear()
        def add(m, text, callback):
            action = m.addAction(text)
            action.triggered.connect(lambda checked=False: callback())
        add(menu, t("Покажи / скрий", "Show / hide") + "    F9", lambda: self.handle(9))
        targets = menu.addMenu(t("Цел за F6", "F6 target"))
        for item in [None, *self.available_targets()]:
            title = item or t("Всички надписи", "All labels")
            add(targets, ("✓ " if item == self.target else "") + title, lambda item=item: self.select_target(item))
        add(menu, t("Помощ за F6", "F6 help"), self.help_f6)
        groups = {}
        for i, q in enumerate(self.j.items):
            key = q["kind"]
            if key not in groups:
                name = {"quest":t("Куестове", "Quests"), "bonus":t("Бонуси", "Bonuses"),
                        "event":t("Допълнителни", "Extras"), "shadow":"Shadow"}[key]
                groups[key] = menu.addMenu(name)
            mark = "✓ " if q["id"] in self.j.done else ""
            add(groups[key], ("› " if i == self.j.index else "") + mark + q["title"], lambda i=i: self.choose(i))
        add(menu, t("Предишен", "Previous"), lambda: self.choose(self.j.index-1))
        add(menu, t("Следващ", "Next") + "    F7", lambda: self.handle(7))
        done = self.j.quest["id"] in self.j.done
        add(menu, t("Отмени завършване", "Mark incomplete") if done else t("Отбележи като завършен", "Mark complete"),
            self.toggle_complete)
        counts = menu.addMenu(t("Олтари във Freythorn", "Freythorn altars"))
        for i in range(4):
            add(counts, ("✓ " if self.count == i else "") + str(i) + "/3", lambda i=i: self.set_count(i))
        add(menu, t("Бележка за боса", "Boss note") + "    F8", lambda: self.handle(8))
        add(menu, "Ranger · Lightning Arrow", self.profile)
        menu.addSeparator()
        add(menu, t("Премести ляво / дясно", "Move left / right"), self.switch_side)
        add(menu, "English" if self.lang == "bg" else "Български", self.language)
        add(menu, t("Избери Client.txt…", "Select Client.txt…"), self.set_log)
        add(menu, t("Спри лога", "Disable log") if self.tail else t("Включи лога", "Enable log"), self.toggle_log)
        add(menu, t("Изход", "Quit"), QApplication.quit)

    def toggle_complete(self):
        self.j.toggle()
        self.clear()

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
