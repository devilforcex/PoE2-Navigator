"""Read-only, local answers based on the state at dialog open."""
import re

from PySide6.QtWidgets import QDialog, QDialogButtonBox, QLineEdit, QPlainTextEdit, QVBoxLayout

from .windows import KEYS


def answers(c):
    t, q = c.t, c.j.quest
    title = q["title"]
    zone = c.zone or t("неизвестна", "unknown")
    labels = " / ".join(c.targets()) or t("няма надписи", "no labels")
    state = (t("завършен", "done") if q["id"] in c.j.done else
             t("активен", "active") if q["id"] in c.j.active else t("неизвестен", "unknown"))
    yield (t("Как да продължа с ", "How do I progress in ") + title + "?",
           f"{title} · {state}\n" + t("Зона от лога", "Logged area") + f" · {zone}\n" +
           t("Зона по задачата", "Quest area") + f" · {q['area']}\n" + c.description(boss=False))
    yield (t("Как да победя боса?", "How do I beat the boss?"), c.description(boss=True))
    missing = ", ".join(f"F{v}" for k, v in KEYS.items() if k not in c.hotkeys.registered)
    if missing:
        yield (t("Кои клавиши не работят?", "Which hotkeys are unavailable?"),
               missing + " · " + t("Освободи клавишите в другите приложения и рестартирай Navigator.",
                                   "Release these shortcuts in other apps and restart Navigator."))
    if c.journal_scan:
        hint = t("Следващият F6 ще прочете целия прозорец. Скрий личните данни или отмени прочита от менюто.",
                 "The next F6 scans the entire window. Hide private content or cancel the journal scan in the menu.")
    elif not c.j.pending() and not c.preview:
        hint = t("Провери филтъра за активни задачи в журнала.", "Check the active-only filter in the journal.")
    else:
        hints = {
            "focus": t("Върни се в играта преди F6.", "Return to the game before pressing F6."),
            "capture": t("Пробвай прозоречен режим.", "Try windowed mode."),
            "timeout": t("Изчакай и повтори сканирането веднъж.", "Wait and retry the scan once."),
            "error": t("Провери английския OCR пакет на Windows.", "Check the Windows English OCR pack."),
            "centre": t("Целта е твърде близо до центъра за надеждна посока.",
                        "The target is too close to the centre for a reliable bearing."),
            "ambiguous": t("Избери един надпис от „Цел за F6“. При дубликати няма стрелка.",
                           "Choose one F6 target. Duplicate matches suppress the arrow."),
        }
        hint = c.status() + "\n" + hints.get(c.message, t(
            "Центрирай Tab картата. Потърси видим английски надпис в централната част.",
            "Centre the Tab map. Look for a visible English label in the central area."))
    yield (t("Защо F6 не показва стрелка?", "Why is there no F6 arrow?"),
           hint + "\n" + t("Надписи за картата", "Map labels") + " · " + labels)
    yield (t("Защо F6 сочи грешна посока?", "Why is the F6 direction wrong?"),
           t("Сравни зоната и куеста. Центрирай картата и провери „Цел за F6“. Стрелката сочи надпис и не отчита препятствия.",
             "Compare the area and quest. Centre the map and check F6 target. The bearing ignores obstacles.") +
           f"\n{zone} · {title} · {labels}\nFreythorn · {c.count}/3")
    yield (t("Защо F7 показва стари куестове?", "Why does F7 show old quests?"),
           t("Провери профила. В журнала отбележи завършените и активните задачи. Включи „Само активни“, за да пропуснеш и неизвестните. Можеш да отмениш последната промяна.",
             "Check your profile. Mark done and active quests in the journal. Enable active only to skip unknown entries too. You can undo the last change."))
    yield (t("Как да обновя журнала с F6?", "How do I refresh the journal with F6?"),
           t("Избери „Следващ F6 · журнал“, отвори английския списък и скрий личните данни. F6 чете целия прозорец веднъж. Ако виждаш всички активни задачи, избери „Само разпознатите като активни“. Провери за пропуски преди запис.",
             "Choose Next F6 · journal, open the English list and hide private content. F6 reads the full window once. If all active tasks are visible, choose Use only recognized titles as active. Check for omissions before saving."))
    for item in c.j.act_items:
        if item["id"] != q["id"]:
            yield item["title"], item["area"] + "\n" + item[c.lang]


class Questions(QDialog):
    def __init__(self, c):
        super().__init__()
        self.setWindowTitle(c.t("Въпроси и отговори", "Questions and answers"))
        self.resize(600, 510)
        layout = QVBoxLayout(self)
        self.search = QLineEdit()
        self.search.setPlaceholderText(c.t("Търси куест, зона или проблем…", "Search quests, areas or issues…"))
        self.output = QPlainTextEdit()
        self.output.setReadOnly(True)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        buttons.rejected.connect(self.reject)
        buttons.button(QDialogButtonBox.StandardButton.Close).setText(c.t("Затвори", "Close"))
        for widget in (self.search, self.output, buttons):
            layout.addWidget(widget)
        self.entries = [f"{question}\n{body}" for question, body in answers(c)]
        self.empty = c.t("Няма съвпадения. Пробвай с по-малко думи.", "No matches. Try fewer words.")
        self.search.textChanged.connect(self.filter_entries)
        self.filter_entries("")

    def filter_entries(self, query):
        terms = re.findall(r"\w+", query.casefold())
        matches = [entry for entry in self.entries if all(term in entry.casefold() for term in terms)]
        self.output.setPlainText("\n\n".join(matches) or self.empty)
