"""Read-only local preview of a GGG Get Character response."""
import json


def mapping(value):
    if not isinstance(value, dict):
        raise ValueError
    return value


def array(obj, key, limit=128):
    items = obj.get(key, [])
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
    char = mapping(doc.get("character"))
    level = char.get("level")
    if type(level) is not int or not 1 <= level <= 100:
        raise ValueError
    if not any(k in char for k in ("equipment", "passives", "skills")):
        raise ValueError
    lines = [label(char.get("class")) + t(" · Ниво ", " · Level ") + str(level),
             t("Локален преглед. Липсващите данни са неизвестни.",
               "Local preview. Missing fields are unknown.")]
    for key, title in (("equipment", t("Екипировка", "Equipment")), ("skills", t("Умения", "Skills"))):
        if key not in char:
            continue
        lines.extend(("", title))
        for item in array(char, key):
            name = label(mapping(item).get("typeLine"))
            if item.get("inventoryId"):
                name = label(item["inventoryId"]) + " · " + name
            lines.append(name)
            for field, heading in (("sockets", t("Сокети", "Sockets")), ("gemSockets", t("Гем сокети", "Gem sockets"))):
                if field in item:
                    lines.append(f"  {heading} · {len(array(item, field, 32))}")
            for child in array(item, "socketedItems", 32):
                lines.append("  ↳ " + label(mapping(child).get("typeLine")))
            for mod in array(item, "runeMods", 32):
                lines.append(t("  Руна · ", "  Rune · ") + label(mod))
    if "passives" in char:
        tree = mapping(char["passives"])
        lines.extend(("", t("Пасивни възли", "Passive nodes")))
        if "hashes" in tree:
            lines.append(nodes(tree, "hashes"))
        sets = mapping(tree.get("specialisations", {}))
        for key in ("set1", "set2", "set3"):
            if key in sets:
                lines.append(key + " · " + nodes(sets, key))
        for stat in array(tree, "quest_stats"):
            lines.append(t("Бонус от задача · ", "Quest bonus · ") + label(stat))
    result = "\n".join(lines)
    if len(result) > 131072:
        raise ValueError
    return result
