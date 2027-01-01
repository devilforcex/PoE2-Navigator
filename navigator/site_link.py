"""Explicit browser handoff; no account access or server-side profile storage."""
import base64
import json
import webbrowser

SITE = "https://drusabot.pro/"
MAX_HANDOFF = 24 * 1024


def profile_url(document):
    raw = json.dumps(document, ensure_ascii=False, separators=(",", ":"), allow_nan=False).encode("utf-8")
    if len(raw) > MAX_HANDOFF:
        raise ValueError("Profile is too large for a browser handoff.")
    encoded = base64.urlsafe_b64encode(raw).decode("ascii").rstrip("=")
    return SITE + "#navigator-profile=" + encoded


def open_site(controller, *, with_profile=False):
    """Call only from an explicit user action. The URL fragment is not sent to HTTP servers."""
    c = controller
    with c.modal():
        url = SITE
        if with_profile:
            from PySide6.QtWidgets import QMessageBox
            from .profiles import profile_document
            try:
                doc = profile_document(c.j.profiles.get(c.j.profile_id), set(c.j.ids))
                url = profile_url(doc)
            except ValueError:
                c.message_box("Navigator", c.t(
                    "Профилът не може да се предаде с линк. Използвай експорт на профил и импорт на сайта.",
                    "The profile cannot be handed off by link. Export it as a file and import it on the website."), True)
                return
            answer = QMessageBox.question(None, "Navigator", c.t(
                "Да отворя ли drusabot.pro с текущия профил? Адресът съдържа име, прогрес и билд. "
                "Браузърът и разширенията му могат да виждат адреса.",
                "Open drusabot.pro with the current profile? The URL contains the name, progress and build. "
                "The browser and its extensions may see the URL."),
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No, QMessageBox.StandardButton.No)
            if answer != QMessageBox.StandardButton.Yes:
                return
        try:
            opened = webbrowser.open(url, new=2)
        except (OSError, webbrowser.Error):
            opened = False
        if not opened:
            c.message_box("Navigator", c.t("Браузърът не се отвори. Използвай експорт на профила.",
                                           "The browser did not open. Use profile export instead."), True)
