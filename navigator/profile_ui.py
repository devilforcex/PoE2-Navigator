"""Profile actions for the tray. All changes create or update local data only."""
from contextlib import contextmanager
import json
import os
from pathlib import Path
import tempfile

from PySide6.QtCore import QObject, QRunnable, Qt, QThreadPool, Signal
from PySide6.QtWidgets import QDialog, QFileDialog, QInputDialog, QMessageBox
from .builds import build_changes, parse_build
from .core import ROOT
from .advice import ranger_review, socket_review, stat_review
from .dialogs import BuildDialog, CharacterDialog
from .profiles import MAX_BACKUP, profile_document, read_document
from .sources import fetch_build, share_link


def atomic_text(path, text):
    """Replace only the destination explicitly selected in the save dialog."""
    tmp = None
    try:
        with tempfile.NamedTemporaryFile("w", encoding="utf-8", dir=Path(path).parent, delete=False) as f:
            tmp = f.name
            f.write(text)
            f.flush()
        os.replace(tmp, path)
        tmp = None
    finally:
        if tmp:
            try:
                os.unlink(tmp)
            except FileNotFoundError:
                pass


class ImportSignals(QObject):
    ready = Signal(object, object)


class FetchBuild(QRunnable):
    def __init__(self, link, signals):
        super().__init__()
        self.link, self.signals = link, signals

    def run(self):
        try:
            self.signals.ready.emit(fetch_build(self.link), None)
        except ValueError as exc:
            self.signals.ready.emit(None, str(exc))
        except Exception:
            self.signals.ready.emit(None, "The public build could not be read.")


class ProfileActions:
    def init_profiles(self):
        self.import_busy = False
        self.import_signals = ImportSignals(self)
        self.import_signals.ready.connect(self.build_loaded, Qt.ConnectionType.QueuedConnection)

    @contextmanager
    def modal(self):
        visible, reviewing = self.panel.isVisible(), self.reviewing
        controls = getattr(self, "hud_controls", None)
        controls_visible = controls is not None and controls.isVisible()
        self.reviewing = True
        self.panel.hide()
        if controls is not None:
            controls.hide()
        try:
            yield
        finally:
            self.reviewing = reviewing
            if not self.closed:
                self.panel.setVisible(visible)
                if controls is not None:
                    controls.setVisible(controls_visible)
                self.panel.update()

    def message_box(self, title, text, warning=False):
        box = QMessageBox()
        box.setWindowTitle(title)
        box.setTextFormat(Qt.TextFormat.PlainText)
        box.setIcon(QMessageBox.Icon.Warning if warning else QMessageBox.Icon.Information)
        box.setText(text)
        box.exec()

    def problem(self, error):
        message = str(error)
        translations = {
            "Build input is too large.": "Входният билд е твърде голям.",
            "Paste a PoB2 code or XML first.": "Първо постави PoB2 код или XML.",
            "Invalid PoB share code.": "Невалиден PoB код.",
            "Incomplete, oversized or trailing compressed data.": "Непълен или твърде голям PoB код.",
            "Invalid or damaged PoB share code.": "Невалиден или повреден PoB код.",
            "Oversized XML or unsupported XML declarations.": "XML е твърде голям или съдържа неподдържани декларации.",
            "Invalid PoB XML.": "Невалиден PoB XML.",
            "This is not a Path of Building 2 build.": "Това не е билд за Path of Building 2.",
            "The PoB2 build has no Build section.": "В PoB2 файла липсва секция Build.",
            "Use a complete HTTPS PoB share link.": "Използвай пълен HTTPS линк към PoB билд.",
            "This provider does not permit direct third-party build API access. Copy the PoB code from its page instead.":
                "Този сайт не разрешава директен достъп до вътрешния API. Копирай PoB кода от страницата.",
            "For a Maxroll guide, use its Open in PoB/share link, or copy the PoB code. Guide pages are not scraped.":
                "Отвори „Open in PoB“ в Maxroll и копирай share линка или PoB кода. Не извличаме страницата автоматично.",
            "Unsupported link. Use a PoB2 share link or paste the build code.":
                "Неподдържан линк. Използвай PoB2 share линк или постави кода.",
            "A profile with this name already exists.": "Вече има профил с това име.",
            "Keep at least one profile.": "Трябва да остане поне един профил.",
            "Invalid profile JSON.": "Невалиден JSON профил.",
            "Unsupported profile format or version.": "Неподдържан формат или версия на профила.",
            "The backup contains unknown quest IDs.": "Архивът съдържа непознати задачи.",
        }
        if self.lang == "bg":
            message = translations.get(message, message)
            if " returned HTTP " in message or message.startswith("Could not read the public "):
                message = self.t("Сайтът не върна достъпен билд. Опитай с копиран PoB код. ", "") + message
        self.message_box("PoE2 Navigator", message, True)

    def change_profile(self, key):
        if key == self.j.profile_id:
            return
        self.deferred_act = None
        self.j.switch_profile(key)
        self.count = int(self.j.get("altars", "0"))
        self.boss = self.preview = self.journal_scan = False
        self.target = None
        self.clear()
        self.panel.update()

    def ask_name(self, initial):
        name, ok = QInputDialog.getText(None, self.t("Име на герой", "Character name"),
                                        self.t("Име на локалния профил:", "Local profile name:"), text=initial)
        return name.strip() if ok and name.strip() else None

    def new_profile(self):
        with self.modal():
            name = self.ask_name("")
            if name:
                try:
                    key = self.j.profiles.create(name)
                    self.change_profile(key)
                except ValueError as exc:
                    self.problem(exc)

    def rename_profile(self):
        with self.modal():
            name = self.ask_name(self.j.profile_name)
            if name:
                try:
                    self.j.profiles.rename(self.j.profile_id, name)
                    self.j.profile_name = self.j.profiles.get(self.j.profile_id)["name"]
                    self.panel.update()
                except ValueError as exc:
                    self.problem(exc)

    def delete_profile(self):
        with self.modal():
            answer = QMessageBox.question(None, self.t("Изтриване на профил", "Delete profile"),
                self.t("Да изтрия ли текущия локален профил и прогреса му?",
                       "Delete the current local profile and its progress?"),
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No, QMessageBox.StandardButton.No)
            if answer == QMessageBox.StandardButton.Yes:
                try:
                    self.j.profiles.delete(self.j.profile_id)
                    self.change_profile(self.j.profiles.current())
                except ValueError as exc:
                    self.problem(exc)

    def import_profile(self, *, journal_only=False):
        if self.reviewing or self.busy or self.import_busy:
            return
        with self.modal():
            path, _ = QFileDialog.getOpenFileName(None, self.t("Импорт на профил", "Import profile"),
                "", "JSON (*.json)", options=QFileDialog.Option.DontUseNativeDialog)
            if not path:
                return
            try:
                with Path(path).open("rb") as f:
                    raw = f.read(MAX_BACKUP + 1)
                if len(raw) > MAX_BACKUP:
                    raise ValueError("Profile backup is too large.")
                doc = read_document(raw.decode("utf-8-sig"), set(self.j.ids))
                if not journal_only:
                    name = self.ask_name(doc["name"])
                    if name:
                        key = self.j.profiles.create(name, doc["progress"], doc["xml"], doc["source"])
                        self.change_profile(key)
            except (OSError, UnicodeError, ValueError, RecursionError) as exc:
                self.problem(exc)
                return
        if journal_only and not self.closed:
            self.review(incoming=doc)

    def export_profile(self):
        with self.modal():
            path, _ = QFileDialog.getSaveFileName(None, self.t("Експорт на профил", "Export profile"),
                "navigator-profile.json", "JSON (*.json)", options=QFileDialog.Option.DontUseNativeDialog)
            if path:
                try:
                    doc = profile_document(self.j.profiles.get(self.j.profile_id), set(self.j.ids))
                    atomic_text(path, json.dumps(doc, ensure_ascii=False, indent=2))
                except (OSError, ValueError) as exc:
                    self.problem(exc)

    def export_build(self):
        with self.modal():
            xml = self.j.profiles.get(self.j.profile_id)["xml"]
            if not xml:
                self.message_box("PoB2", self.t("Този профил няма внесен PoB2 билд.", "This profile has no imported PoB2 build."))
                return
            path, _ = QFileDialog.getSaveFileName(None, self.t("Експорт на PoB2 код", "Export PoB2 code"),
                "poe2-build.txt", "Text (*.txt)", options=QFileDialog.Option.DontUseNativeDialog)
            if path:
                try:
                    atomic_text(path, parse_build(xml).code() + "\n")
                except (OSError, ValueError) as exc:
                    self.problem(exc)

    def import_build(self):
        if self.import_busy:
            return
        with self.modal():
            dialog = BuildDialog(self.t)
            if not dialog.exec():
                return
            value = dialog.value()
            if not value:
                return
            try:
                if value.lower().startswith(("http://", "https://")):
                    link = share_link(value)
                    self.import_busy = True
                    QThreadPool.globalInstance().start(FetchBuild(link.page, self.import_signals))
                    self.tray.showMessage("PoE2 Navigator", self.t("Зареждам публичния билд…", "Loading public build…"))
                else:
                    self.accept_build(parse_build(value), "")
            except ValueError as exc:
                self.problem(exc)

    def build_loaded(self, result, error):
        self.import_busy = False
        if self.closed:
            return
        with self.modal():
            if error:
                self.problem(error)
            elif result:
                build, source = result
                self.accept_build(build, source.page)

    def accept_build(self, build, source):
        from PySide6.QtWidgets import QPushButton
        store, key = self.j.profiles, self.j.profile_id
        profile = store.get(key)
        old = parse_build(profile["xml"]) if profile["xml"] else None
        lines = [self.t("Текущ профил · ", "Current profile · ") + profile["name"],
                 self.t("Обновяването пази задачите и една предишна версия на билда.",
                        "Updating preserves quests and one previous build."), ""]
        lines.extend(build_changes(old, build, self.t))
        dialog = CharacterDialog("PoB2", "\n".join(lines), self.t)
        for result, label in ((1, self.t("Нов профил…", "New profile…")),
                              (2, self.t("Обнови текущия билд", "Update current build"))):
            button = QPushButton(label)
            button.setAutoDefault(False)
            button.clicked.connect(lambda checked=False, result=result: dialog.done(result))
            dialog.layout().insertWidget(result, button)
        choice = dialog.exec()
        if choice == 2:
            store.update_build(key, build.xml, source)
            return
        if choice != 1:
            return
        name = " ".join(x for x in (build.character_class or "PoE2", f"Lv {build.level}" if build.level else "") if x)
        name = self.ask_name(name[:64])
        if name:
            try:
                key = self.j.profiles.create(name, xml=build.xml, source=source)
                self.change_profile(key)
            except ValueError as exc:
                self.problem(exc)

    def restore_build(self):
        key = self.j.profile_id
        with self.modal():
            if QMessageBox.question(None, "PoB2", self.t(
                    "Да върна ли версията отпреди последното обновяване на билда?",
                    "Restore the state before the last build update?"),
                    QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                    QMessageBox.StandardButton.No) == QMessageBox.StandardButton.Yes:
                self.j.profiles.undo_build(key)

    def character_details(self):
        with self.modal():
            profile = self.j.profiles.get(self.j.profile_id)
            lines = [profile["name"]]
            if profile["xml"]:
                build = parse_build(profile["xml"])
                lines.extend(filter(None, (build.character_class, build.ascendancy,
                                           f"Level {build.level}" if build.level else "", profile["source"])))
                overview = build.overview()
                advice = ranger_review(build, overview, self.t)
                if advice:
                    lines.extend(("", *advice))
                stats = stat_review(overview, self.t)
                if stats:
                    lines.extend(("", *stats))
                lines.extend(("", self.t("Умения · избран комплект", "Skills · selected set")))
                for group, levels in zip(overview["skills"], overview["gem_levels"]):
                    lines.append(" + ".join(f"{name} ({level})" if level else name
                                            for name, level in zip(group, levels)))
                if not overview["skills"]:
                    lines.append(self.t("Няма разпознати умения.", "No skill labels found."))
                lines.extend(("", self.t("Екипировка · избран комплект", "Equipment · selected set")))
                lines.extend(f"{slot}: {name}" for slot, name in overview["equipment"])
                if not overview["equipment"]:
                    lines.append(self.t("Няма разпознати екипирани предмети.", "No equipped item labels found."))
                sockets = socket_review(overview, self.t)
                if sockets:
                    lines.extend(("", self.t("Сокети и руни", "Sockets and runes"), *sockets))
                if overview["tree_nodes"] is not None:
                    lines.extend(("", self.t("Записани възли в избраното дърво: ", "Nodes in selected tree: ")
                                  + str(overview["tree_nodes"])))
            else:
                lines.append(self.t("Няма внесен PoB2 билд.", "No PoB2 build imported."))
            lines.extend(("", self.t("Завършени задачи: ", "Completed quests: ") + str(len(self.j.done))))
            CharacterDialog(self.t("Герой", "Character"), "\n".join(lines), self.t).exec()

    def compare_trees(self):
        from .dialogs import TreeDialog
        if not (self.busy or self.reviewing or self.import_busy):
            with self.modal():
                TreeDialog(self.t).exec()

    def preview_character_json(self):
        from .character_json import preview
        if self.busy or self.reviewing or self.import_busy:
            return
        with self.modal():
            title = self.t("Герой от GGG API · локален JSON", "GGG API character · local JSON")
            path, _ = QFileDialog.getOpenFileName(None, title, str(ROOT), "JSON (*.json)",
                                                  options=QFileDialog.Option.DontUseNativeDialog)
            if not path:
                return
            try:
                body = preview(Path(path), self.t)
            except (OSError, ValueError, RecursionError):
                self.message_box(title, self.t("Избери отговор Get Character до 4 MiB.",
                                               "Select a Get Character response up to 4 MiB."))
                return
            CharacterDialog(title, body, self.t).exec()

    def compare_items(self):
        from .dialogs import CompareDialog
        if not self.busy and not self.reviewing:
            with self.modal():
                xml = self.j.profiles.get(self.j.profile_id)["xml"]
                stats = {}
                if xml:
                    build = parse_build(xml)
                    stats = dict(build.overview()["stats"])
                    if build.level:
                        stats["Level"] = int(build.level)
                CompareDialog(self.t, stats).exec()

    def cloud_profiles(self):
        if self.busy or self.reviewing or self.import_busy:
            return
        from .cloud_ui import CloudDialog
        with self.modal():
            CloudDialog(self).exec()

    def profile_menu(self, menu):
        from .site_link import open_site
        def action(parent, title, fn):
            item = parent.addAction(title)
            item.triggered.connect(lambda checked=False: fn())
            return item
        for key, name in self.j.profiles.list():
            action(menu, ("✓ " if key == self.j.profile_id else "") + name.replace("&", "&&"),
                   lambda key=key: self.change_profile(key))
        menu.addSeparator()
        action(menu, self.t("Данни за героя", "Character details"), self.character_details)
        action(menu, self.t("Сравни предмети…", "Compare items…"), self.compare_items).setEnabled(
            not self.busy and not self.reviewing)
        action(menu, self.t("Нов профил…", "New profile…"), self.new_profile)
        action(menu, self.t("Преименувай…", "Rename…"), self.rename_profile)
        delete = action(menu, self.t("Изтрий текущия…", "Delete current…"), self.delete_profile)
        delete.setEnabled(len(self.j.profiles.list()) > 1)
        menu.addSeparator()
        action(menu, self.t("Импорт на PoB2 код / линк…", "Import PoB2 code / link…"), self.import_build).setEnabled(not self.import_busy)
        can_import = not (self.busy or self.reviewing or self.import_busy)
        action(menu, self.t("Отмени обновяването на билда", "Undo build update"),
               self.restore_build).setEnabled(can_import and self.j.profiles.can_undo_build(self.j.profile_id))
        action(menu, self.t("Сравни пасивни дървета…", "Compare passive trees…"),
               self.compare_trees).setEnabled(can_import)
        action(menu, self.t("Герой от GGG API · локален JSON…", "GGG API character · local JSON…"),
               self.preview_character_json).setEnabled(can_import)
        action(menu, self.t("Импорт на профил…", "Import profile…"), self.import_profile).setEnabled(can_import)
        action(menu, self.t("Преглед на задачи от JSON…", "Review quests from JSON…"),
               lambda: self.import_profile(journal_only=True)).setEnabled(can_import)
        action(menu, self.t("Облачни профили…", "Cloud profiles…"), self.cloud_profiles).setEnabled(can_import)
        action(menu, self.t("Експорт на профил…", "Export profile…"), self.export_profile)
        action(menu, self.t("Отвори сайта…", "Open website…"), lambda: open_site(self))
        action(menu, self.t("Профил към сайта…", "Send profile to website…"), lambda: open_site(self, with_profile=True)).setEnabled(can_import)
        action(menu, self.t("Експорт на PoB2 код…", "Export PoB2 code…"), self.export_build)
