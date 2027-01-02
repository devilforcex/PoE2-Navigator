"""Compact, non-activating controls beside the passive HUD.

All actions are Navigator UI actions only. In particular there is deliberately
no button that reads the game screen: F6 remains the explicit manual scan.
"""
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication, QHBoxLayout, QPushButton, QWidget

from .hud_controls_state import labels, toolbar_position


STYLE = """
QWidget#navigatorHudControls { background:#151216; border:1px solid #66303a; border-radius:9px; }
QPushButton { background:#261a20; color:#f4e7e9; border:1px solid #57303a;
              border-radius:5px; padding:5px 9px; font:600 12px 'Segoe UI'; }
QPushButton:hover, QPushButton:pressed { background:#48232c; border-color:#ff5964; }
QPushButton:checked { color:#ff858d; border-color:#b94755; }
QPushButton#hudCollapse { color:#ff858d; padding:5px 8px; }
"""


class HudControls(QWidget):
    """A small separate window; the main painted HUD remains click-through."""
    def __init__(self, controller):
        super().__init__(None, Qt.WindowType.Tool | Qt.WindowType.FramelessWindowHint |
                         Qt.WindowType.WindowStaysOnTopHint | Qt.WindowType.WindowDoesNotAcceptFocus)
        self.c = controller
        self.collapsed = False
        self.setObjectName("navigatorHudControls")
        self.setWindowTitle("PoE2 Navigator controls")
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.setStyleSheet(STYLE)
        row = QHBoxLayout(self)
        row.setContentsMargins(5, 5, 5, 5)
        row.setSpacing(4)
        self.journal = self.button(row, lambda: self.open_tab(0))
        self.character = self.button(row, lambda: self.open_tab(1))
        self.next = self.button(row, self.next_quest)
        self.boss = self.button(row, self.toggle_boss)
        self.hud = self.button(row, self.toggle_hud)
        self.collapse = self.button(row, self.toggle_collapse)
        self.collapse.setObjectName("hudCollapse")
        self.actions = (self.journal, self.character, self.next, self.boss, self.hud)
        self.refresh()

    @staticmethod
    def button(row, action):
        button = QPushButton()
        button.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        button.setAutoDefault(False)
        button.setDefault(False)
        button.clicked.connect(lambda checked=False: action())
        row.addWidget(button)
        return button

    def available(self):
        return not (self.c.closed or self.c.reviewing or self.c.busy or self.c.import_busy)

    def open_tab(self, index):
        if not self.available():
            return
        if self.c.addon is None or not self.c.addon.isVisible():
            self.c.toggle_addon()
        if self.c.addon is not None and self.c.addon.isVisible():
            self.c.addon.tabs.setCurrentIndex(index)

    def next_quest(self):
        if self.available() and not (self.c.addon and self.c.addon.isVisible()):
            self.c.handle(7)

    def toggle_boss(self):
        if self.available() and not (self.c.addon and self.c.addon.isVisible()):
            self.c.handle(8)
            self.refresh()

    def toggle_hud(self):
        if not self.available():
            return
        # Keep this control window visible so the HUD can be restored by click.
        self.c.panel.setVisible(not self.c.panel.isVisible())
        self.refresh()

    def toggle_collapse(self):
        self.collapsed = not self.collapsed
        self.refresh()

    def sync_hud(self, visible):
        self.hud.setChecked(visible)

    def refresh(self):
        t = labels(self.c.lang)
        for button, label in ((self.journal, t.journal), (self.character, t.character),
                              (self.next, t.next), (self.hud, t.hud)):
            button.setText(label)
            button.setAccessibleName(label)
            button.setVisible(not self.collapsed)
        self.journal.setToolTip(t.journal + " · F10")
        self.character.setToolTip(t.character + " · F10")
        self.next.setToolTip(t.next + " · F7")
        self.hud.setToolTip(t.hud + " · F9")
        self.boss.setText(t.boss)
        self.boss.setAccessibleName(t.boss)
        self.boss.setToolTip(t.boss + " · F8")
        self.boss.setCheckable(True)
        self.boss.setChecked(bool(getattr(self.c, "boss", False)))
        quest = getattr(getattr(self.c, "j", None), "quest", {})
        self.boss.setVisible(not self.collapsed and bool(quest.get("boss")))
        self.hud.setCheckable(True)
        self.sync_hud(self.c.panel.isVisible())
        self.collapse.setText("N ▸" if self.collapsed else "‹")
        self.collapse.setAccessibleName(t.expand if self.collapsed else t.collapse)
        self.collapse.setToolTip(t.expand if self.collapsed else t.collapse)
        self.adjustSize()
        self.place()

    def place(self):
        screen = next((s for s in QApplication.screens() if s.name() == self.c.screen),
                      QApplication.primaryScreen())
        if screen is None:
            return
        area = screen.availableGeometry()
        hud = self.c.panel.geometry()
        size = self.sizeHint().expandedTo(self.minimumSizeHint())
        width = min(max(1, size.width()), max(1, area.width()))
        height = min(max(1, size.height()), max(1, area.height()))
        self.resize(width, height)
        x, y = toolbar_position((area.x(), area.y(), area.width(), area.height()),
                                (hud.x(), hud.y(), hud.width(), hud.height()),
                                (width, height), self.c.hud.corner)
        self.move(x, y)
