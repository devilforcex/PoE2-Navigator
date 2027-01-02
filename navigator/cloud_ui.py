"""Manual, opt-in cloud operations. Local profiles are never overwritten on download."""
import json
import re
import uuid
import webbrowser

from PySide6.QtCore import QObject, QRunnable, QThreadPool, Qt, Signal
from PySide6.QtWidgets import (QDialog, QHBoxLayout, QLabel, QLineEdit, QListWidget,
    QListWidgetItem, QMessageBox, QPushButton, QVBoxLayout)

from .cloud_sync import (CloudError, CODE, TOKEN, forget_token, load_token, request, save_token)
from .profiles import profile_document, read_document
from .site_link import SITE


class Signals(QObject):
    finished = Signal(str, object, str)


class RequestTask(QRunnable):
    def __init__(self, signals, action, fields, token):
        super().__init__()
        self.signals, self.action, self.fields, self.token = signals, action, fields, token

    def run(self):
        try:
            self.signals.finished.emit(self.action, request(self.action, self.fields, self.token), "")
        except CloudError as exc:
            self.signals.finished.emit(self.action, None, str(exc))
        except Exception:
            self.signals.finished.emit(self.action, None, "Cloud service is unavailable.")


class CloudDialog(QDialog):
    def __init__(self, controller):
        super().__init__()
        self.c, self.t = controller, controller.t
        self.busy = False
        self.token = ""
        self.rows = []
        self.pending_id = None
        self.signals = Signals(self)
        self.signals.finished.connect(self.on_result, Qt.ConnectionType.QueuedConnection)
        self.setWindowTitle(self.t("Облачни профили", "Cloud profiles"))
        self.resize(540, 430)
        layout = QVBoxLayout(self)
        info = QLabel(self.t(
            "Свържи устройството през Steam на drusabot.pro. Кодът е еднократен и важи 10 минути. "
            "Профили се изпращат само при натискане на бутон.",
            "Pair this device through Steam on drusabot.pro. The one-time code expires in 10 minutes. "
            "Profiles are sent only when you choose an upload action."))
        info.setWordWrap(True)
        info.setTextFormat(Qt.TextFormat.PlainText)
        layout.addWidget(info)
        row = QHBoxLayout()
        self.website = QPushButton(self.t("Отвори сайта", "Open website"))
        self.website.clicked.connect(lambda: webbrowser.open(SITE, new=2))
        row.addWidget(self.website)
        self.pair = QPushButton(self.t("Свържи с код…", "Pair with code…"))
        self.pair.clicked.connect(self.pair_device)
        row.addWidget(self.pair)
        self.refresh = QPushButton(self.t("Опресни", "Refresh"))
        self.refresh.clicked.connect(lambda: self.run("list"))
        row.addWidget(self.refresh)
        layout.addLayout(row)
        self.list = QListWidget()
        layout.addWidget(self.list, 1)
        self.status = QLabel()
        self.status.setTextFormat(Qt.TextFormat.PlainText)
        self.status.setWordWrap(True)
        layout.addWidget(self.status)
        self.download = QPushButton(self.t("Зареди като нов локален профил", "Load as new local profile"))
        self.download.clicked.connect(self.get_profile)
        layout.addWidget(self.download)
        self.upload = QPushButton(self.t("Качи текущия като нов", "Upload current as new"))
        self.upload.clicked.connect(lambda: self.put_profile(False))
        layout.addWidget(self.upload)
        self.update_cloud = QPushButton(self.t("Обнови избрания облачен профил", "Update selected cloud profile"))
        self.update_cloud.clicked.connect(lambda: self.put_profile(True))
        layout.addWidget(self.update_cloud)
        bottom = QHBoxLayout()
        self.disconnect = QPushButton(self.t("Откачи устройството", "Disconnect device"))
        self.disconnect.clicked.connect(self.disconnect_device)
        bottom.addWidget(self.disconnect)
        bottom.addStretch()
        close = QPushButton(self.t("Затвори", "Close"))
        close.clicked.connect(self.reject)
        bottom.addWidget(close)
        layout.addLayout(bottom)
        self.list.currentRowChanged.connect(lambda _: self.update_buttons())
        try:
            self.token = load_token(controller.j)
        except CloudError:
            self.status.setText(self.t("Запазеният ключ не може да се прочете. Свържи отново.",
                                       "The saved credential cannot be read. Pair again."))
        self.update_buttons()
        if self.token:
            self.run("list")

    def update_buttons(self):
        selected = 0 <= self.list.currentRow() < len(self.rows)
        connected = bool(self.token) and not self.busy
        self.pair.setEnabled(not self.busy and not self.token)
        self.refresh.setEnabled(connected)
        self.download.setEnabled(connected and selected)
        self.upload.setEnabled(connected)
        self.update_cloud.setEnabled(connected and selected)
        self.disconnect.setEnabled(connected)
        self.website.setEnabled(not self.busy)

    def run(self, action, fields=None):
        if self.busy:
            return
        self.busy = True
        self.status.setText(self.t("Зареждане…", "Working…"))
        self.update_buttons()
        QThreadPool.globalInstance().start(RequestTask(self.signals, action, fields or {},
            "" if action == "pair_exchange" else self.token))

    def pair_device(self):
        from PySide6.QtWidgets import QInputDialog
        code, ok = QInputDialog.getText(self, self.t("Свържи устройство", "Pair device"),
            self.t("Постави еднократния код от сайта:", "Paste the one-time code from the website:"),
            QLineEdit.EchoMode.Password)
        if not ok:
            return
        code = re.sub(r"[\s-]", "", code).lower()
        if not CODE.fullmatch(code):
            self.status.setText(self.t("Невалиден код.", "Invalid pairing code."))
            return
        self.run("pair_exchange", {"code": code})

    def selected(self):
        i = self.list.currentRow()
        return self.rows[i] if 0 <= i < len(self.rows) else None

    def get_profile(self):
        row = self.selected()
        if row:
            self.run("get", {"id": row["id"]})

    def put_profile(self, update):
        row = self.selected() if update else None
        if update and not row:
            return
        name = self.c.j.profile_name
        target = row["name"] if row else self.t("нов облачен профил", "a new cloud profile")
        msg = self.t("Изпрати текущия профил „", "Upload current profile '") + name + self.t(
            "“, включително прогреса и PoB2 билда, към ", "', including progress and PoB2 build, to ") + target + "?"
        if QMessageBox.question(self, "Navigator", msg, QMessageBox.StandardButton.Yes |
            QMessageBox.StandardButton.No, QMessageBox.StandardButton.No) != QMessageBox.StandardButton.Yes:
            return
        try:
            doc = profile_document(self.c.j.profiles.get(self.c.j.profile_id), set(self.c.j.ids))
        except ValueError:
            self.status.setText(self.t("Невалиден локален профил.", "Invalid local profile."))
            return
        self.run("put", {"id": row["id"] if row else str(uuid.uuid4()),
                         "expectedVersion": row["version"] if row else 0, "document": doc})

    def disconnect_device(self):
        if QMessageBox.question(self, "Navigator", self.t(
            "Откачи ли това устройство от облачния профил?", "Revoke this device's cloud access?"),
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No) == QMessageBox.StandardButton.Yes:
            self.run("device_revoke")

    def on_result(self, action, result, error):
        self.busy = False
        self.update_buttons()
        if error:
            translations = {
                "The cloud profile changed. Refresh before updating.": "Облачният профил е променен. Опресни преди обновяване.",
                "Device access expired or was revoked. Pair again.": "Достъпът е изтекъл или отнет. Свържи отново.",
                "Could not reach the cloud service.": "Няма връзка с облака.",
                "Profile is too large for cloud sync. Use JSON export.": "Профилът е твърде голям. Използвай JSON експорт.",
            }
            self.status.setText(translations.get(error, self.t("Грешка при облачната операция.", "Cloud operation failed.")))
            return
        try:
            if action == "pair_exchange":
                token = result.get("deviceToken", "")
                save_token(self.c.j, token)
                self.token = token
                self.run("list")
                return
            if action == "device_revoke":
                forget_token(self.c.j)
                self.token, self.rows = "", []
                self.list.clear()
                self.status.setText(self.t("Устройството е откачено.", "Device disconnected."))
            elif action == "list":
                rows = result.get("profiles")
                if not isinstance(rows, list) or len(rows) > 100:
                    raise CloudError("Invalid cloud response.")
                for row in rows:
                    if (not isinstance(row, dict) or str(uuid.UUID(row["id"])) != row["id"]
                        or not isinstance(row.get("name"), str) or len(row["name"]) > 64
                        or type(row.get("version")) is not int or row["version"] < 1):
                        raise CloudError("Invalid cloud response.")
                self.rows = rows
                self.list.clear()
                for row in rows:
                    self.list.addItem(QListWidgetItem(row["name"] + " · v" + str(row["version"])))
                self.status.setText(self.t("Облачни профили: ", "Cloud profiles: ") + str(len(rows)))
            elif action == "get":
                doc = read_document(json.dumps(result["profile"]["document"], ensure_ascii=False), set(self.c.j.ids))
                name = self.c.ask_name(doc["name"])
                if name:
                    key = self.c.j.profiles.create(name, doc["progress"], doc["xml"], doc["source"])
                    self.c.change_profile(key)
                    self.status.setText(self.t("Създаден е нов локален профил.", "Created a new local profile."))
            elif action == "put":
                self.run("list")
                return
        except (CloudError, ValueError, TypeError, KeyError) as exc:
            self.status.setText(self.t("Неуспешна операция. Провери профила или свържи отново.",
                                       "Operation failed. Check the profile or pair again."))
        self.update_buttons()

    def reject(self):
        if not self.busy:
            super().reject()

    def closeEvent(self, event):
        if self.busy:
            event.ignore()
        else:
            super().closeEvent(event)
