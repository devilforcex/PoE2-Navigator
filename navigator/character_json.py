"""Read-only local preview of a GGG Get Character response."""
import json


def mapping(value):
    if not isinstance(value, dict):
        raise ValueError
    return value


def array(obj, key, limit=128, *, optional=False):
    items = obj.get(key)
    if optional and items is None:
        return []
    if not isinstance(items, list) or len(items) > limit:
        raise ValueError
    return items


def label(value):
    if not isinstance(value, str) or not value.strip() or len(value) > 512 or not value.isprintable():
        raise ValueError
    return value.strip()


def nodes(obj, key):
    values = array(obj, key, 4096)
    if any(type(n) is not int or not 0 <= n < 2**32 for n in values):
        raise ValueError
    return ", ".join(map(str, values)) or "—"


def preview(path, t):
    limit = 4 * 1024 * 1024
    with path.open("rb") as stream:
        data = stream.read(limit + 1)
    if len(data) > limit:
        raise ValueError
    doc = mapping(json.loads(data.decode("utf-8-sig")))
    if "character" in doc and doc["character"] is None:
        return t("Отговорът не съдържа герой.", "No character returned.")
    char = mapping(doc.get("character"))
    level = char.get("level")
    if type(level) is not int or not 1 <= level <= 100:
        raise ValueError
    lines = [label(char.get("class")) + t(" · Ниво ", " · Level ") + str(level),
             t("Локален преглед. Липсващите данни са неизвестни.",
               "Local preview. Missing fields are unknown.")]
    for key, title in (("equipment", t("Екипировка", "Equipment")), ("skills", t("Умения", "Skills"))):
        if char.get(key) is None:
            continue
        lines.extend(("", title))
        for item in array(char, key):
            name = label(mapping(item).get("typeLine"))
            if item.get("inventoryId") is not None:
                name = label(item["inventoryId"]) + " · " + name
            lines.append(name)
            for field, heading in (("sockets", t("Сокети", "Sockets")), ("gemSockets", t("Гем сокети", "Gem sockets"))):
                if item.get(field) is not None:
                    slots = array(item, field, 32)
                    if field == "gemSockets" and any(slot != "W" for slot in slots):
                        raise ValueError
                    if field == "sockets" and any(not isinstance(slot, dict) for slot in slots):
                        raise ValueError
                    lines.append(f"  {heading} · {len(slots)}")
            for child in array(item, "socketedItems", 32, optional=True):
                lines.append("  ↳ " + label(mapping(child).get("typeLine")))
            for mod in array(item, "runeMods", 32, optional=True):
                lines.append(t("  Руна · ", "  Rune · ") + label(mod))
    if char.get("passives") is not None:
        tree = mapping(char["passives"])
        lines.extend(("", t("Пасивни възли", "Passive nodes")))
        if "hashes" in tree:
            lines.append(nodes(tree, "hashes"))
        sets = mapping(tree.get("specialisations", {}))
        for key in ("set1", "set2", "set3"):
            if key in sets:
                lines.append(key + " · " + nodes(sets, key))
        for stat in array(tree, "quest_stats", optional=True):
            lines.append(t("Бонус от задача · ", "Quest bonus · ") + label(stat))
    result = "\n".join(lines)
    if len(result) > 131072:
        raise ValueError
    return result
