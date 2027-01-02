"""Interactive, independent overlay. Never sends input to the game."""
from PySide6.QtCore import QPoint, Qt
from PySide6.QtGui import QKeySequence, QShortcut
from PySide6.QtWidgets import (QComboBox, QHBoxLayout, QLabel, QListWidget,
    QListWidgetItem, QPushButton, QScrollArea, QTabWidget, QVBoxLayout, QWidget, QApplication)

from .site_link import open_site

STYLE = """
QWidget#navigatorAddon { background:#101012; border:1px solid #502b31; border-radius:12px; }
QWidget { color:#eee8e9; font-family:'Segoe UI'; font-size:14px; }
QLabel#brand { color:#ff5964; font-size:12px; font-weight:700; letter-spacing:2px; }
QLabel#heading { color:#ff737d; font-size:22px; font-weight:700; }
QLabel#muted { color:#b5a9ac; }
QPushButton, QComboBox { background:#21191c; color:#f5e9eb; border:1px solid #57333a;
    border-radius:6px; padding:8px 12px; }
QPushButton:hover, QComboBox:hover { background:#382027; border-color:#ff5964; }
QPushButton#primary { background:#74242f; color:#fff1f2; border-color:#d94a56; }
QPushButton:disabled { color:#817477; background:#191618; border-color:#302529; }
QScrollArea { background:#151315; border:1px solid #40292e; border-radius:6px; }
QScrollArea > QWidget > QWidget { background:#151315; color:#eee8e9; }
QScrollBar:vertical { background:#171315; width:10px; margin:0; }
QScrollBar::handle:vertical { background:#5b333c; min-height:24px; border-radius:4px; }
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height:0; }
QTabWidget::pane { border:1px solid #40292e; background:#141214; border-radius:5px; }
QTabBar::tab { background:#1b1618; color:#c5b6b9; padding:9px 16px; }
QTabBar::tab:selected { background:#362027; color:#ff737d; border-bottom:2px solid #ff5964; }
QListWidget { background:#151315; color:#e7dfe0; border:1px solid #40292e; border-radius:6px; }
QListWidget::item { padding:7px; }
QListWidget::item:selected { background:#48242c; color:#ffb5bb; }
"""


def plain(text, name=""):
    label = QLabel(text)
    label.setTextFormat(Qt.TextFormat.PlainText)
    label.setWordWrap(True)
    if name:
        label.setObjectName(name)
    return label


class DragBar(QWidget):
    def __init__(self, parent):
        super().__init__(parent)
        self.offset = None

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.offset = event.globalPosition().toPoint() - self.window().pos()
            event.accept()

    def mouseMoveEvent(self, event):
        if self.offset is not None and event.buttons() & Qt.MouseButton.LeftButton:
            self.window().move(event.globalPosition().toPoint() - self.offset)
            event.accept()

    def mouseReleaseEvent(self, event):
        self.offset = None


class AddonPanel(QWidget):
    """Opened only by an explicit hotkey or tray action."""
    def __init__(self, controller):
        super().__init__(None, Qt.WindowType.Tool | Qt.WindowType.FramelessWindowHint |
                         Qt.WindowType.WindowStaysOnTopHint)
        self.c = controller
        self.setObjectName("navigatorAddon")
        self.setWindowTitle("PoE2 Navigator")
        self.setStyleSheet(STYLE)
        self.resize(690, 480)
        self.setMinimumSize(420, 330)
        self.placed = False
        t = controller.t
        root = QVBoxLayout(self)
        root.setContentsMargins(18, 14, 18, 18)
        root.setSpacing(12)
        bar = DragBar(self)
        row = QHBoxLayout(bar)
        row.setContentsMargins(0, 0, 0, 0)
        row.addWidget(plain("DRUSA / NAVIGATOR", "brand"))
        row.addStretch()
        close = QPushButton(t("Затвори · Esc", "Close · Esc"))
        close.clicked.connect(self.hide)
        row.addWidget(close)
        root.addWidget(bar)
        self.heading = plain("", "heading")
        root.addWidget(self.heading)
        self.tabs = QTabWidget()
        root.addWidget(self.tabs, 1)
        journal = QWidget()
        columns = QHBoxLayout(journal)
        left = QVBoxLayout()
        columns.addLayout(left, 2)
        self.act = QComboBox()
        for n in sorted({q["act"] for q in controller.j.items}):
            self.act.addItem(t("Акт ", "Act ") + str(n), n)
        left.addWidget(self.act)
        self.quests = QListWidget()
        self.quests.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.quests.setTextElideMode(Qt.TextElideMode.ElideRight)
        left.addWidget(self.quests, 1)
        right = QVBoxLayout()
        columns.addLayout(right, 3)
        self.title = plain("", "heading")
        self.area = plain("", "muted")
        self.body = plain("")
        self.body.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop)
        right.addWidget(self.title)
        right.addWidget(self.area)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.viewport().setStyleSheet('background:#151315;')
        self.body.setStyleSheet('background:#151315; color:#eee8e9; padding:8px;')
        scroll.setWidget(self.body)
        right.addWidget(scroll, 1)
        self.complete = QPushButton()
        self.complete.setObjectName("primary")
        self.complete.clicked.connect(self.mark)
        right.addWidget(self.complete)
        undo = QPushButton(t("Отмени промяната", "Undo progress change"))
        undo.clicked.connect(lambda: (controller.undo_progress(), self.refresh()))
        right.addWidget(undo)
        self.tabs.addTab(journal, t("Журнал", "Journal"))
        hero = QWidget()
        hero_layout = QVBoxLayout(hero)
        self.hero_name = plain("", "heading")
        hero_layout.addWidget(self.hero_name)
        hero_layout.addWidget(plain(t("Локални профили и PoB2 файлове. Промени се пазят само след потвърждение.",
                                       "Local profiles and PoB2 files. Changes are saved only after confirmation."), "muted"))
        self.add_action(hero_layout, t("Данни за героя", "Character details"), controller.character_details)
        self.add_action(hero_layout, t("Нов профил…", "New profile…"), controller.new_profile)
        self.add_action(hero_layout, t("Импорт на профил…", "Import profile…"), controller.import_profile)
        self.add_action(hero_layout, t("Експорт на профил…", "Export profile…"), controller.export_profile)
        self.add_action(hero_layout, t("Облачни профили…", "Cloud profiles…"), controller.cloud_profiles)
        hero_layout.addStretch()
        self.tabs.addTab(hero, t("Герой", "Character"))
        site = QWidget()
        site_layout = QVBoxLayout(site)
        site_layout.addWidget(plain("drusabot.pro", "heading"))
        site_layout.addWidget(plain(t("Сайтът и приложението използват един и същ формат за профили. "
                                      "Преносът е ръчен и не свързва Steam или PoE акаунт.",
                                      "The website and app share a profile format. Transfer is manual and does not link Steam or PoE accounts."), "muted"))
        self.add_action(site_layout, t("Отвори сайта", "Open website"), lambda: open_site(controller))
        self.add_action(site_layout, t("Отвори текущия профил на сайта…", "Open current profile on website…"),
                        lambda: open_site(controller, with_profile=True), primary=True)
        site_layout.addStretch()
        self.tabs.addTab(site, t("Сайт", "Website"))
        self.act.currentIndexChanged.connect(self.change_act)
        self.quests.currentItemChanged.connect(self.select_quest)
        self.escape = QShortcut(QKeySequence("Esc"), self)
        self.escape.setContext(Qt.ShortcutContext.WidgetWithChildrenShortcut)
        self.escape.activated.connect(self.hide)

    def add_action(self, layout, title, action, primary=False):
        button = QPushButton(title)
        if primary:
            button.setObjectName("primary")
        button.clicked.connect(lambda checked=False: self.run_action(action))
        layout.addWidget(button)

    def run_action(self, action):
        self.hide()
        action()

    def show_panel(self):
        self.refresh()
        if not self.placed:
            screen = next((s for s in QApplication.screens() if s.name() == self.c.screen), None)
            if screen is None:
                screen = QApplication.primaryScreen()
            if screen:
                area = screen.availableGeometry()
                self.resize(min(self.width(), area.width()), min(self.height(), area.height()))
                self.move(area.center() - self.rect().center())
            self.placed = True
        self.show()
        self.raise_()
        self.activateWindow()

    def refresh(self):
        c, t = self.c, self.c.t
        self.heading.setText(t("Навигатор", "Navigator") + " · " + c.j.profile_name)
        self.hero_name.setText(c.j.profile_name)
        self.act.blockSignals(True)
        self.act.setCurrentIndex(self.act.findData(c.j.quest["act"]))
        self.act.blockSignals(False)
        self.quests.blockSignals(True)
        self.quests.clear()
        for i, q in enumerate(c.j.items):
            if q["act"] != c.j.quest["act"]:
                continue
            mark = "✓ " if q["id"] in c.j.done else "• " if q["id"] in c.j.active else "  "
            item = QListWidgetItem(mark + q["title"])
            item.setData(Qt.ItemDataRole.UserRole, i)
            self.quests.addItem(item)
            if i == c.j.index:
                self.quests.setCurrentItem(item)
        self.quests.blockSignals(False)
        self.update_detail()

    def update_detail(self):
        c, t = self.c, self.c.t
        self.title.setText(c.display_title())
        self.area.setText(c.guide_area())
        self.body.setText(c.description())
        self.complete.setText(t("Отмени завършването", "Mark incomplete") if c.j.quest["id"] in c.j.done
                              else t("Отбележи завършен", "Mark complete"))
        self.complete.setEnabled(bool(c.preview or c.j.pending()))

    def change_act(self, index):
        act = self.act.itemData(index)
        if act and act != self.c.j.quest["act"]:
            self.c.set_act(act)
            self.refresh()

    def select_quest(self, item, previous):
        if item is not None:
            self.c.choose(item.data(Qt.ItemDataRole.UserRole), preview=True)
            self.update_detail()
            self.raise_()

    def mark(self):
        self.c.toggle_complete()
        self.refresh()
        self.raise_()
