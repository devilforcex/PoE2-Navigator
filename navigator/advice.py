"""Local reference checks for the selected PoB2 skill set."""
import json

from .core import ROOT

TREE_VERSIONS = {"0_4", "0_5", "1_0"}
RUNES = {"FireResist": "Lesser Desert Rune", "ColdResist": "Lesser Glacial Rune",
         "LightningResist": "Lesser Storm Rune"}


def weak_elements(stats):
    if not RUNES.keys() <= stats.keys():
        return []
    lowest = min(stats[key] for key in RUNES)
    weak = [key for key in RUNES if stats[key] == lowest]
    return weak if len(weak) < len(RUNES) else []


def socket_review(view, t):
    lines, available = [], []
    for label in dict(view["equipment"]):
        runes = view["sockets"].get(label)
        if runes is None:
            continue
        if not runes:
            lines.append(label + t(" · неясни сокети", " · socket occupancy unknown"))
            continue
        free = runes.count("None")
        used = [name for name in runes if name != "None"]
        lines.append(f"{label} · {free}/{len(runes)} " + t("свободни", "free") +
                     (" · " + ", ".join(used) if used else ""))
        if free and label in {"Helmet", "Body Armour", "Gloves", "Boots"}:
            available.append(label)
    weak = weak_elements(view["stats"])
    if available and weak:
        choices = " / ".join(RUNES[key] for key in weak)
        slots = ", ".join(available)
        lines.append(t(f"За {slots} провери {choices} в празен сокет. Потвърди бонуса и изискванията в играта.",
                       f"For {slots} consider {choices} in an empty socket. Confirm the bonus and requirements in game."))
    return lines


def stat_review(view, t):
    stats = view["stats"]
    if not stats:
        return []
    lines = [t("PoB2 · запазени стойности от билда", "PoB2 · saved build values")]
    for key, value in stats.items():
        unit = "%" if key.endswith("Resist") or key == "HitChance" else ""
        lines.append(f"{key} · {value:g}{unit}")
    weak = weak_elements(stats)
    if weak:
        lowest = stats[weak[0]]
        names = " / ".join(weak)
        lines.append(t(f"Най-ниска стихийна устойчивост · {names} ({lowest:g}%). "
                       "При смяна на броня сравни този бонус и провери свободните сокети.",
                       f"Lowest elemental resistance · {names} ({lowest:g}%). "
                       "Compare this bonus on replacement armour and check open sockets."))
    return lines


def precision_path(tree, t):
    if not tree or tree["version"] not in TREE_VERSIONS:
        return t("Липсва проверена версия на дървото за Precision Salvo.",
                 "No verified tree version for Precision Salvo.")
    if tree["specialised"]:
        return t("Провери пътя до Precision Salvo за всеки оръжеен комплект в PoB2.",
                 "Check the path to Precision Salvo separately for each weapon set in PoB2.")
    # Verified against the versioned PoB2 tree links listed in PROJECT_MEMORY.md.
    path = (63888, 9275, 5704, 62166, 19337)
    taken = [node in tree["nodes"] for node in path]
    count = sum(taken)
    if not count or taken != sorted(taken, reverse=True):
        return t("Няма потвърден последователен път до Precision Salvo.",
                 "No continuous route to Precision Salvo confirmed.")
    if count == len(path):
        return t("Precision Salvo е взет в избраното дърво.",
                 "Precision Salvo is allocated in the selected tree.")
    if count == len(path)-1:
        next_node = "Precision Salvo · +8% Projectile Speed, +6% Attack Speed, +12% Accuracy Rating"
    else:
        next_node = "Accuracy and Attack Speed · +2% Attack Speed, +5% Accuracy Rating"
    left = len(path)-count
    return t(f"Към Precision Salvo остават {left} възела. Провери следващия",
             f"Nodes left to Precision Salvo · {left}. Check next") + f" · {next_node} (#{path[count]})"


def route_options(tree, routes, t):
    if not tree or tree["version"] not in TREE_VERSIONS or tree["specialised"]:
        return
    nodes = tree["nodes"]
    for route in routes:
        steps = route["steps"]
        if route["anchor"] not in nodes:
            continue
        taken = sum(node in nodes for node, _ in steps)
        if taken == len(steps) or any(node not in nodes for node, _ in steps[:taken]):
            continue
        node, bonus = steps[taken]
        goal = t(route["bg"], route["en"])
        left = len(steps) - taken
        yield (f"{goal} · {route['name']} · " +
               t(f"остават {left}. Провери", f"{left} left. Check") +
               f" #{node} · {bonus}")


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
    notes.append(precision_path(view["tree"], t))
    reference = json.loads((ROOT / "data/ranger.json").read_text(encoding="utf-8"))
    notes.extend(route_options(view["tree"], reference["routes"], t))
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
