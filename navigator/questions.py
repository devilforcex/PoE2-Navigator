"""Read-only, local answers based on the state at dialog open."""
import re

from PySide6.QtWidgets import QDialog, QDialogButtonBox, QLineEdit, QPlainTextEdit, QVBoxLayout

from .windows import KEYS


def quest_state(c, item):
    key = item["id"]
    if key in c.j.done:
        return c.t("завършен", "done")
    if key in c.j.active:
        return c.t("активен", "active")
    return c.t("неизвестен", "unknown")


def answers(c):
    t, q = c.t, c.j.quest
    pending = c.j.pending()
    selected = c.preview or q["id"] in pending
    title = c.display_title()
    zone = c.zone or t("неизвестна", "unknown")
    targets = c.targets() if selected else []
    labels = " / ".join(targets) or t("няма надписи", "no labels")
    if selected:
        area = c.zone if c.zone in q.get("guidance", {}) else q["area"]
        heading = (t("Справка · ", "Reference · ") + title if c.preview else
                   t("Как да продължа с ", "How do I progress in ") + title + "?")
        yield (heading, f"{title} · {quest_state(c, q)}\n" + t("Зона от лога", "Logged area") +
               f" · {zone}\n" + t("Зона по задачата", "Quest area") + f" · {area}\n" +
               c.description(boss=False))
        yield (t("Как да победя боса?", "How do I beat the boss?"), c.description(boss=True))
    else:
        yield title, t("Отвори журнала за този акт или избери друг акт от менюто.",
                       "Open this act's journal or select another act in the tray.")
    act = q["act"]
    active = len(c.j.active & c.j.act_ids)
    done = len(c.j.done & c.j.act_ids)
    mode = t("само активни", "active only") if c.j.only_active else t("всички незавършени", "all unfinished")
    yield (t("Какво остава в Акт ", "What remains in Act ") + str(act) + "?",
           t(f"Активни {active} · Завършени {done}/{len(c.j.act_items)} · F7 показва {len(pending)} ({mode})",
             f"Active {active} · Done {done}/{len(c.j.act_items)} · F7 shows {len(pending)} ({mode})"))
    missing = ", ".join(f"F{v}" for k, v in KEYS.items() if k not in c.hotkeys.registered)
    if missing:
        yield (t("Кои клавиши не работят?", "Which hotkeys are unavailable?"),
               missing + " · " + t("Освободи клавишите в другите приложения и рестартирай Navigator.",
                                   "Release these shortcuts in other apps and restart Navigator."))
    if c.journal_scan:
        hint = t("Следващият F6 ще прочете целия прозорец. Скрий личните данни или отмени прочита от менюто.",
                 "The next F6 scans the entire window. Hide private content or cancel the journal scan in the menu.")
    elif not selected:
        hint = title + " · " + t("Провери акта и филтъра в журнала.", "Check the act and journal filter.")
    elif q.get("manual_targets") and not targets:
        hint = t("Hyenic Raiders е цел от журнала. За проверка избери „Цел за F6“ → Checkpoint, ако надписът се вижда. Това е само ориентир.",
                 "Hyenic Raiders is a tracker objective. To test a visible landmark, choose F6 target → Checkpoint. It does not locate the raiders.")
    elif not targets:
        hint = t("За тази задача няма потвърден надпис. Използвай журнала в играта.",
                 "No verified map label for this quest. Check the in-game journal.")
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
           f"\n{zone} · {title} · {labels}" +
           (f"\nFreythorn · {c.count}/3" if selected and q["id"] == "altars" else ""))
    yield (t("Защо F7 показва стари куестове?", "Why does F7 show old quests?"),
           t("Провери профила. В журнала отбележи завършените и активните задачи. Включи „Само активни“, за да пропуснеш и неизвестните. Можеш да отмениш последната промяна.",
             "Check your profile. Mark done and active quests in the journal. Enable active only to skip unknown entries too. You can undo the last change."))
    yield (t("Как да обновя журнала с F6?", "How do I refresh the journal with F6?"),
           t("Избери „Следващ F6 · журнал“, отвори английския списък и скрий личните данни. F6 чете целия прозорец веднъж. При частичен списък избери „Добави разпознатите без замяна“. Провери ръчно общите заглавия. Избери активна задача в „Покажи след запис“. Използвай „Само разпознатите като активни“ само при пълен списък.",
             "Choose Next F6 · journal, open the English list and hide private content. F6 reads the full window once. For a partial list choose Add matches without replacing. Check shared titles manually. Choose an active quest under Show after saving. Use only recognized titles as active requires a complete list."))


def references(c):
    pending = c.j.pending()
    for item in c.j.act_items:
        key = item["id"]
        if key == c.j.quest["id"] and (c.preview or key in pending):
            continue
        guidance = item.get("guidance", {}).get(c.zone)
        area = c.zone if guidance else item["area"]
        text = f"{item['title']} · {quest_state(c, item)}\n{area}\n{(guidance or item)[c.lang]}"
        yield key in pending, text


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
        self.hidden = []
        for visible, entry in references(c):
            (self.entries if visible else self.hidden).append(entry)
        self.empty = c.t("Няма съвпадения. Пробвай с по-малко думи.", "No matches. Try fewer words.")
        self.search.textChanged.connect(self.filter_entries)
        self.filter_entries("")

    def filter_entries(self, query):
        terms = re.findall(r"\w+", query.casefold())
        pool = self.entries + self.hidden if terms else self.entries
        matches = [entry for entry in pool if all(term in entry.casefold() for term in terms)]
        self.output.setPlainText("\n\n".join(matches) or self.empty)
