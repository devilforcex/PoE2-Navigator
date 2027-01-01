"""Compare explicit English item text without inferring character totals."""
import re
from dataclasses import dataclass
from decimal import Decimal

from .advice import weak_elements

DAMAGE = {"Physical Damage", "Elemental Damage", "Chaos Damage",
          "Fire Damage", "Cold Damage", "Lightning Damage"}
HEADERS = DAMAGE | {"Item Class", "Sockets", "Armour", "Evasion Rating", "Energy Shield",
                    "Attacks per Second", "Critical Hit Chance", "Critical Strike Chance"}


@dataclass
class Item:
    kind: str
    stats: dict[str, Decimal]
    sockets: str
    requirements: dict[str, int]


def parse_item(text):
    if not text.strip() or len(text) > 32768:
        raise ValueError
    stats = {}
    kind = sockets = ""
    requirements = {}
    in_requirements = False
    damage = Decimal(0)
    complete = True
    seen = set()
    for raw in text.splitlines():
        line = re.sub(r" \((augmented|implicit|rune|crafted|enchant)\)$", "", raw.strip())
        if line.startswith("Requires: "):
            for part in line[10:].split(","):
                match = re.fullmatch(r"(?:Level (\d{1,5})|(\d{1,5}) (Str|Dex|Int))", part.strip())
                if match:
                    attr = match[3] or "Level"
                    if attr in requirements:
                        raise ValueError
                    requirements[attr] = int(match[1] or match[2])
            continue
        if line == "Requirements:":
            in_requirements = True
            continue
        if in_requirements:
            if line.startswith("---"):
                in_requirements = False
                continue
            req = re.fullmatch(r"(Level|Str|Dex|Int|Strength|Dexterity|Intelligence): (\d{1,5})", line)
            if req:
                attr = req[1] if req[1] == "Level" else req[1][:3]
                if attr in requirements:
                    raise ValueError
                requirements[attr] = int(req[2])
                continue
        key, sep, value = line.partition(":")
        value = value.strip()
        if sep and key.endswith(" Damage") and key not in DAMAGE:
            complete = False
        if sep and key in HEADERS:
            if key in seen:
                raise ValueError
            seen.add(key)
            if key == "Item Class":
                kind = value
            elif key == "Sockets":
                sockets = value
            elif key.endswith(" Damage"):
                for part in value.split(","):
                    pair = re.fullmatch(r"(\d{1,8})\s*[-–]\s*(\d{1,8})(?: \(augmented\))?", part.strip())
                    if not pair or int(pair[1]) > int(pair[2]):
                        complete = False
                        break
                    damage += (Decimal(pair[1]) + Decimal(pair[2])) / 2
            elif re.fullmatch(r"\d{1,8}(?:\.\d{1,4})?%?", value):
                stats[key] = Decimal(value.rstrip("%"))
            continue
        flat = re.fullmatch(r"([+-]\d{1,6}) to (maximum Life|maximum Mana|Accuracy Rating|Strength|Dexterity|Intelligence)", line)
        resist = re.fullmatch(r"([+-]\d{1,4})% to (Fire|Cold|Lightning|Chaos|all Elemental)(?: and (Fire|Cold|Lightning|Chaos))? Resistances?", line)
        if flat:
            stats[flat[2]] = stats.get(flat[2], 0) + Decimal(flat[1])
        elif resist:
            elements = ("Fire", "Cold", "Lightning") if resist[2] == "all Elemental" else (resist[2], resist[3])
            for element in filter(None, elements):
                label = element + " Resistance %"
                stats[label] = stats.get(label, 0) + Decimal(resist[1])
    if "Elemental Damage" in seen and seen.intersection({"Cold Damage", "Lightning Damage", "Fire Damage"}):
        complete = False
    if complete and damage and stats.get("Attacks per Second", 0) > 0:
        stats["Weapon DPS"] = damage * stats["Attacks per Second"]
    if not stats and not sockets:
        raise ValueError
    return Item(kind, stats, sockets, requirements)


def character_notes(current, candidate, stats, t):
    for key in weak_elements(stats):
        label = key.removesuffix("Resist") + " Resistance %"
        x, y = current.stats.get(label), candidate.stats.get(label)
        if x is not None and x > 0 and y is None:
            yield t(f"PoB2 · Провери {label} преди смяна. Новият предмет няма разпознат бонус за тази слаба защита.",
                    f"PoB2 · Check {label} before switching. No bonus detected on the candidate for this weak resistance.")
        if x is None or y is None or x == y:
            continue
        change = f"{y-x:+g}"
        yield t(f"PoB2 · {label} е сред най-ниските ({stats[key]:g}%). Промяна от предмета {change} пункта.",
                f"PoB2 · {label} is among the lowest ({stats[key]:g}%). Item change {change} points.")
    for key, needed in candidate.requirements.items():
        if key in stats and stats[key] < needed:
            yield t(f"PoB2 · {key} {stats[key]:g} от нужни {needed}. Провери преди смяна.",
                    f"PoB2 · {key} {stats[key]:g} of {needed} required. Check before switching.")


def compare(left, right, t, stats=None):
    try:
        a, b = parse_item(left), parse_item(right)
    except ValueError:
        return t("Постави по един предмет с английски показатели във всяко поле.",
                 "Paste one item with English stats in each field."), []
    if a.kind and b.kind and a.kind.casefold() != b.kind.casefold():
        return t("Избери два предмета от един клас.", "Choose two items of the same class."), []
    rows = []
    stats = stats or {}
    notes = list(character_notes(a, b, stats, t))
    shortfall = any(key in stats and stats[key] < needed for key, needed in b.requirements.items())
    if not a.kind or not b.kind:
        notes.append(t("Провери дали предметите са от един клас.", "Check that the item classes match."))
    for label in sorted(a.stats.keys() | b.stats.keys()):
        x, y = a.stats.get(label), b.stats.get(label)
        delta = "—"
        if x is not None and y is not None:
            diff = y - x
            delta = f"{diff:+.2f}"
            if label == "Weapon DPS" and diff and a.kind and b.kind and not shortfall:
                item = t("новия", "candidate") if diff > 0 else t("текущия", "current")
                notes.append(t(f"За по-високи базови щети в секунда избери {item} предмет.",
                               f"For higher base weapon DPS choose the {item} item."))
            if diff < 0 and ("Resistance" in label or label == "maximum Life"):
                notes.append(t(f"Провери загубата на {label} преди смяна.",
                               f"Check the loss of {label} before switching."))
        rows.append((label, str(x) if x is not None else "—", str(y) if y is not None else "—", delta))
    for key in sorted(a.requirements.keys() | b.requirements.keys()):
        rows.append((t("Изискване ", "Required ") + key, str(a.requirements.get(key, "—")),
                     str(b.requirements.get(key, "—")), "—"))
    if a.sockets or b.sockets:
        rows.append((t("Сокети", "Sockets"), a.sockets or "—", b.sockets or "—", "—"))
    notes.append(t("Черта означава липсващи или несравними данни. DPS използва показаните диапазони и скоростта на оръжието. Провери изискванията, руните и ефектите на уменията отделно.",
                   "A dash means missing or incomparable data. DPS uses listed damage ranges and attack rate. Check requirements, runes and skill effects separately."))
    return " ".join(notes), rows
