"""Local reference checks for the selected PoB2 skill set."""
import json

from .core import ROOT


def ranger_review(build, view, t):
    if build.character_class.casefold() != "ranger":
        return []
    groups = view["skills"]
    if not any("Lightning Arrow" in group for group in groups):
        return []
    notes = [t("Lightning Arrow · проверка по справочния билд",
               "Lightning Arrow · reference build check")]
    if view["truncated"]:
        notes.append(t("Показани са само първите 20 групи. Провери целия комплект в PoB2.",
                       "Only the first 20 groups are shown. Review the full set in PoB2."))
        return notes
    reference = json.loads((ROOT / "data/ranger.json").read_text(encoding="utf-8"))
    if build.level is None:
        notes.append(t("Нивото липсва. Провери изискванията на гемовете.",
                       "Level unknown. Check gem requirements."))
    elif build.level <= 15:
        notes.append(t("До ниво 15 · провери първо нивото и поддръжките на Lightning Arrow.",
                       "Through level 15 · check Lightning Arrow level and supports first."))
    else:
        notes.append(t("След ниво 15 · за босове провери Lightning Rod и сравни лъка си.",
                       "After level 15 · check Lightning Rod for bosses and compare your bow."))
    for skill, supports in reference["supports"].items():
        matches = [group for group in groups if skill in group]
        if not matches and skill == "Lightning Rod":
            notes.append(t("Lightning Rod не се вижда в комплекта. Провери дали можеш да го добавиш за босове.",
                           "Lightning Rod is absent from this set. Check whether you can add it for bosses."))
        for group in matches:
            missing = [support for support in supports if support not in group]
            if missing:
                notes.append(skill + " · " + t("сравни с ", "compare with ") + " / ".join(missing))
    notes.append(t("Провери свободните сокети и изискванията преди смяна. Сравнението е по имена.",
                   "Check free sockets and requirements before switching. This comparison uses names only."))
    return notes
