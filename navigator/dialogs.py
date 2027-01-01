"""Desktop-only settings and explicit import dialogs."""
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QCheckBox, QComboBox, QDialog, QDialogButtonBox,
                               QDoubleSpinBox, QFileDialog, QFormLayout, QLabel,
                               QMessageBox, QPlainTextEdit, QPushButton, QSpinBox,
                               QVBoxLayout)
from .builds import MAX_INPUT
from .hud import HudSettings


class TreeDialog(QDialog):
    def __init__(self, t):
        super().__init__()
        from .passive_links import PATCHES, review
        self.setWindowTitle(t("Пасивни дървета", "Passive trees"))
        self.resize(620, 550)
        layout = QVBoxLayout(self)
        layout.addWidget(QLabel(t("Официални линкове от pathofexile2.com · локален преглед без запис",
                                  "Official pathofexile2.com links · local preview without saving")))
        inputs = []
        output = QPlainTextEdit()
        output.setReadOnly(True)
        for title in (t("Текущо дърво", "Current tree"), t("Целево дърво по избор", "Optional target tree")):
            layout.addWidget(QLabel(title))
            edit = QPlainTextEdit()
            edit.setAccessibleName(title)
            edit.setMaximumHeight(65)
            edit.textChanged.connect(output.clear)
            layout.addWidget(edit)
            inputs.append(edit)

        patch = QComboBox()
        patch.addItem(t("Само сравнение · неизвестна версия", "Compare only · unknown patch"))
        for version in PATCHES:
            patch.addItem(t("И двете дървета са от ", "Both trees use ") + version.replace("_", "."), version)
        patch.currentIndexChanged.connect(lambda _: output.clear())
        layout.addWidget(patch)

        def display():
            try:
                body = review(*(edit.toPlainText() for edit in inputs), t, patch.currentData())
            except ValueError:
                body = t("Провери линковете. Поддържа се само формат 7 за PoE2.",
                         "Check the links. Only PoE2 format 7 is supported.")
            output.setPlainText(body)

        button = QPushButton(t("Преглед и сравнение", "Preview and compare"))
        button.clicked.connect(display)
        layout.addWidget(button)
        layout.addWidget(output)


class CompareDialog(QDialog):
    def __init__(self, t, stats=None):
        self.stats = stats
        super().__init__()
        from PySide6.QtWidgets import QHBoxLayout, QTableWidget, QAbstractItemView
        self.t = t
        self.setWindowTitle(t("Сравни предмети", "Compare items"))
        self.resize(740, 580)
        layout = QVBoxLayout(self)
        layout.addWidget(QLabel(t("Постави английските описания ръчно. Текстът не се записва.",
                                  "Paste English item descriptions manually. Text is not saved.")))
        pair = QHBoxLayout()
        layout.addLayout(pair)
        self.inputs = []
        titles = [t("Текущ предмет", "Current item"), t("Нов предмет", "Candidate item")]
        for title in titles:
            column = QVBoxLayout()
            pair.addLayout(column)
            column.addWidget(QLabel(title))
            edit = QPlainTextEdit()
            edit.setAccessibleName(title)
            column.addWidget(edit)
            self.inputs.append(edit)
        button = QPushButton(t("Сравни", "Compare"))
        button.clicked.connect(self.calculate)
        layout.addWidget(button)
        self.table = QTableWidget(0, 4)
        self.table.setHorizontalHeaderLabels([t("Показател", "Stat"), *titles, t("Разлика", "Change")])
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.verticalHeader().hide()
        layout.addWidget(self.table)
        self.summary = QLabel()
        self.summary.setWordWrap(True)
        self.summary.setTextFormat(Qt.TextFormat.PlainText)
        layout.addWidget(self.summary)
        for edit in self.inputs:
            edit.textChanged.connect(self.reset_results)
        close = QPushButton(t("Затвори", "Close"))
        close.setAutoDefault(False)
        close.clicked.connect(self.reject)
        layout.addWidget(close)

    def reset_results(self):
        self.summary.clear()
        self.table.setRowCount(0)

    def calculate(self):
        from PySide6.QtWidgets import QTableWidgetItem
        from .items import compare
        summary, rows = compare(*(edit.toPlainText() for edit in self.inputs), self.t, self.stats)
        self.summary.setText(summary)
        self.table.setRowCount(len(rows))
        for i, row in enumerate(rows):
            for j, value in enumerate(row):
                self.table.setItem(i, j, QTableWidgetItem(value))
        self.table.resizeColumnsToContents()


class HudDialog(QDialog):
    def __init__(self, settings, tr, parent=None):
        super().__init__(parent)
        self.setWindowTitle(tr("Настройки на HUD", "HUD settings"))
        layout = QVBoxLayout(self)
        form = QFormLayout()
        layout.addLayout(form)
        self.corner = QComboBox()
        for key, label in (
            ("top-right", tr("Горе вдясно", "Top right")),
            ("top-left", tr("Горе вляво", "Top left")),
            ("bottom-right", tr("Долу вдясно", "Bottom right")),
            ("bottom-left", tr("Долу вляво", "Bottom left")),
        ):
            self.corner.addItem(label, key)
        self.corner.setCurrentIndex(self.corner.findData(settings.corner))
        form.addRow(tr("Позиция", "Position"), self.corner)
        self.scale = QDoubleSpinBox()
        self.scale.setRange(.8, 1.5)
        self.scale.setSingleStep(.1)
        self.scale.setDecimals(1)
        self.scale.setValue(settings.scale)
        form.addRow(tr("Размер", "Scale"), self.scale)
        self.opacity = QSpinBox()
        self.opacity.setRange(55, 100)
        self.opacity.setSuffix("%")
        self.opacity.setValue(settings.opacity)
        form.addRow(tr("Плътност", "Opacity"), self.opacity)
        self.compact = QCheckBox(tr("Компактен изглед", "Compact view"))
        self.targets = QCheckBox(tr("Показвай цели", "Show targets"))
        self.shortcuts = QCheckBox(tr("Показвай клавишите", "Show shortcuts"))
        for box, value in ((self.compact, settings.compact), (self.targets, settings.targets),
                           (self.shortcuts, settings.shortcuts)):
            box.setChecked(value)
            layout.addWidget(box)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Save | QDialogButtonBox.StandardButton.Cancel)
        buttons.button(QDialogButtonBox.StandardButton.Save).setText(tr("Запази", "Save"))
        buttons.button(QDialogButtonBox.StandardButton.Cancel).setText(tr("Отказ", "Cancel"))
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def settings(self):
        return HudSettings(self.corner.currentData(), self.scale.value(), self.opacity.value(),
                           self.compact.isChecked(), self.targets.isChecked(), self.shortcuts.isChecked())


class BuildDialog(QDialog):
    def __init__(self, tr, parent=None):
        super().__init__(parent)
        self.translate = tr
        self.setWindowTitle(tr("Импорт на PoB2 билд", "Import PoB2 build"))
        self.resize(550, 330)
        layout = QVBoxLayout(self)
        hint = QLabel(tr(
            "Постави PoB2 код, XML или публичен share линк от Maxroll, pobb.in, pob.codes или PoE2DB. "
            "За Mobalytics и poe.ninja копирай кода от сайта.",
            "Paste a PoB2 code, XML or public share link from Maxroll, pobb.in, pob.codes or PoE2DB. "
            "For Mobalytics and poe.ninja, copy the code from the site."))
        hint.setWordWrap(True)
        layout.addWidget(hint)
        self.text = QPlainTextEdit()
        self.text.setPlaceholderText(tr("Код, XML или HTTPS линк…", "Code, XML or HTTPS link…"))
        layout.addWidget(self.text)
        file_button = QPushButton(tr("Отвори файл…", "Open file…"))
        file_button.clicked.connect(self.open_file)
        layout.addWidget(file_button)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        buttons.button(QDialogButtonBox.StandardButton.Ok).setText(tr("Преглед", "Preview"))
        buttons.button(QDialogButtonBox.StandardButton.Cancel).setText(tr("Отказ", "Cancel"))
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def open_file(self):
        path, _ = QFileDialog.getOpenFileName(self, self.translate("Отвори PoB файл", "Open PoB file"),
                                              "", "PoB XML / code (*.xml *.txt)")
        if not path:
            return
        try:
            with Path(path).open("rb") as f:
                data = f.read(MAX_INPUT + 1)
            if len(data) > MAX_INPUT:
                raise ValueError("File too large")
            self.text.setPlainText(data.decode("utf-8-sig"))
        except (OSError, UnicodeError, ValueError):
            QMessageBox.warning(self, "PoB2", self.translate("Файлът не може да се прочете.", "Could not read the file."))

    def value(self):
        return self.text.toPlainText().strip()


class CharacterDialog(QDialog):
    def __init__(self, title, body, tr, parent=None):
        super().__init__(parent)
        self.setWindowTitle(title)
        self.resize(540, 480)
        layout = QVBoxLayout(self)
        text = QPlainTextEdit()
        text.setReadOnly(True)
        text.setPlainText(body)
        layout.addWidget(text)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        buttons.button(QDialogButtonBox.StandardButton.Close).setText(tr("Затвори", "Close"))
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)
