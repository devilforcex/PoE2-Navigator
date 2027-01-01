"""Local, bounded PoE2 build import. No game access or build calculations."""
import base64
import binascii
from collections import Counter
from dataclasses import dataclass
import re
import xml.etree.ElementTree as ET
import zlib

MAX_XML = 8 * 1024 * 1024
MAX_INPUT = 12 * 1024 * 1024
PLAYER_STATS = ("Life", "Mana", "SpiritUnreserved", "EnergyShield", "Armour", "Evasion",
                "Str", "Dex", "Int", "HitChance", "FireResist", "ColdResist",
                "LightningResist", "ChaosResist")


def rune_slots(lines):
    """Only explicit S slots with one Rune entry each establish occupancy."""
    sockets = [line.partition(":")[2].split() for line in lines if line.startswith("Sockets:")]
    runes = [line.partition(":")[2].strip() for line in lines if line.startswith("Rune:")]
    if not sockets and not runes:
        return None
    if (len(sockets) != 1 or not 1 <= len(runes) <= 12 or sockets[0] != ["S"] * len(runes)
            or any(not name or len(name) > 120 for name in runes)):
        return ()
    return tuple(runes)


def player_stats(info):
    values = {}
    for row in info.iterfind("PlayerStat"):
        key, value = row.get("stat"), row.get("value", "")
        if key not in PLAYER_STATS:
            continue
        if not re.fullmatch(r"-?\d{1,10}(?:\.\d{1,12})?", value):
            values[key] = None
            continue
        number = float(value)
        if key in values and values[key] != number:
            values[key] = None
        else:
            values[key] = number
    return {k: values[k] for k in PLAYER_STATS if values.get(k) is not None}


def passive_snapshot(tree):
    if tree is None:
        return None
    specs = tree.findall("Spec")
    key = tree.get("activeSpec", "")
    if not re.fullmatch(r"[1-9]\d{0,4}", key) or int(key) > len(specs):
        return None
    spec = specs[int(key)-1]
    raw = spec.get("nodes")
    if raw is None or len(raw) > 65536:
        return None
    tokens = [s.strip() for s in raw.split(",")] if raw.strip() else []
    if any(not re.fullmatch(r"[0-9]{1,10}", s) for s in tokens):
        return None
    nodes = frozenset(map(int, tokens))
    if len(nodes) != len(tokens):
        return None
    return {"nodes": nodes, "version": spec.get("treeVersion", "")[:24],
            "specialised": any(child.tag.startswith("WeaponSet") for child in spec)}


@dataclass(frozen=True)
class Build:
    xml: str
    character_class: str
    ascendancy: str
    level: int | None

    def code(self):
        return base64.urlsafe_b64encode(zlib.compress(self.xml.encode("utf-8"))).decode("ascii").rstrip("=")

    def overview(self):
        """Read the selected sets as labels only; never calculate or infer stats."""
        root = ET.fromstring(self.xml)

        def selected(parent, tag, attr):
            if parent is None:
                return None
            children = parent.findall(tag)
            key = parent.get(attr)
            if not key:
                return children[0] if len(children) == 1 else None
            matches = [child for child in children if child.get("id") == key]
            return matches[0] if len(matches) == 1 else None

        skills = selected(root.find("Skills"), "SkillSet", "activeSkillSet")
        groups, levels = [], []
        truncated = False
        if skills is not None:
            for group in skills.findall("Skill"):
                if (group.get("enabled", "true").lower() in ("false", "0")
                        or group.get("removed", "").lower() in ("true", "1")):
                    continue
                gems = [g for g in group.findall("Gem")
                        if g.get("enabled", "true").lower() not in ("false", "0") and g.get("nameSpec", "").strip()]
                if not gems:
                    continue
                if len(groups) == 20:
                    truncated = True
                    break
                groups.append(tuple(g.get("nameSpec").strip()[:100] for g in gems))
                levels.append(tuple(g.get("level") if re.fullmatch(r"[1-9][0-9]?", g.get("level", "")) else None
                                    for g in gems))

        item_section = root.find("Items")
        items = selected(item_section, "ItemSet", "activeItemSet")
        equipment = []
        sockets = {}
        details = {}
        if items is not None:
            names = {}
            slot_data = {}
            modifiers = {}
            # PoB normally stores item definitions beside the item sets.
            for item in list(item_section.findall("Item")) + list(items.findall("Item")):
                lines = [line.strip() for line in (item.text or "").splitlines() if line.strip()]
                if lines and lines[0].startswith("Rarity:"):
                    lines = lines[1:]
                if lines and item.get("id"):
                    key = item.get("id")
                    modifiers[key] = None if key in names else item_lines(lines[1:])
                    slot_data[key] = () if key in names else rune_slots(lines)
                    names[key] = lines[0][:120]
            for slot in items.findall("Slot"):
                key, label = slot.get("itemId"), slot.get("name", "")[:60]
                if label and (len(details) < 30 or label in details):
                    if label in details or not key or len(slot.get("name", "")) > 60:
                        details[label] = None
                    elif key == "0" and key not in names:
                        details[label] = ("—", ())
                    elif modifiers.get(key) is not None:
                        details[label] = (names[key], modifiers[key])
                    else:
                        details[label] = None
                if key in names:
                    equipment.append((label, names[key]))
                    sockets[label] = () if label in sockets else slot_data[key]

        tree = passive_snapshot(root.find("Tree"))
        return {"skills": groups, "gem_levels": levels, "truncated": truncated,
                "equipment": equipment[:30], "sockets": sockets, "item_details": details,
                "tree_nodes": len(tree["nodes"]) if tree else None,
                "tree": tree, "stats": player_stats(root.find("Build"))}


def item_lines(lines):
    """Keep bounded literal English item lines, including any conditions."""
    if len(lines) > 160 or any(len(line) > 300 for line in lines):
        return None
    return tuple(line for line in lines if line.startswith(("Rune:", "Sockets:")) or
                 (any(c.isdigit() for c in line) and not line.startswith(
                     ("Unique ID:", "Item Level:", "LevelReq:", "Variant:", "Selected Variant:"))))


def gear_changes(a, b, t):
    old, new = a["item_details"], b["item_details"]
    for slot in sorted(old.keys() | new.keys()):
        if slot not in old or slot not in new:
            yield slot + t(" · липсва в единия импорт", " · missing from one import")
            continue
        if old[slot] is None or new[slot] is None:
            yield slot + t(" · нееднозначни данни", " · ambiguous data")
            continue
        before, left = old[slot]
        after, right = new[slot]
        removed = list((Counter(left) - Counter(right)).elements())
        added = list((Counter(right) - Counter(left)).elements())
        if before == after and not (removed or added):
            continue
        yield f"{slot} · {before}" + (f" → {after}" if before != after else "")
        for marker, lines in (("−", removed), ("+", added)):
            for line in lines[:12]:
                yield f"  {marker} {line}"
            if len(lines) > 12:
                yield f"  … ({len(lines) - 12})"


def build_changes(previous, current, t):
    def identity(build):
        return " · ".join(filter(None, (build.character_class, build.ascendancy,
                                       f"Lv {build.level}" if build.level else ""))) or "—"

    result = [t("Нов билд", "New build") + " · " + identity(current)]
    if not previous:
        return result
    result.insert(0, t("Стар билд", "Previous build") + " · " + identity(previous))
    a, b = previous.overview(), current.overview()
    result.append(t("Сравнени са само наличните данни от двата импорта.",
                    "Only reported data from both imports is compared."))
    for key in sorted(a["stats"].keys() & b["stats"].keys()):
        x, y = a["stats"][key], b["stats"][key]
        if x != y:
            result.append(f"{key} · {x:g} → {y:g} ({y-x:+g})")
    left, right = a["tree"], b["tree"]
    if left and right and left["version"] and left["version"] == right["version"] and not (
            left["specialised"] or right["specialised"]):
        for heading, nodes in ((t("Добавени възли", "Added nodes"), right["nodes"] - left["nodes"]),
                               (t("Премахнати възли", "Removed nodes"), left["nodes"] - right["nodes"])):
            if nodes:
                result.append(f"{heading} ({len(nodes)}) · " + ", ".join(map(str, sorted(nodes))))
    else:
        result.append(t("Дърветата не могат да се сравнят надеждно.", "Trees cannot be compared reliably."))
    gear = list(gear_changes(a, b, t))
    if gear:
        result.append(t("Редове от предметите · − преди, + сега",
                        "Item text · − before, + now"))
        result.extend(gear)
    if not (a["truncated"] or b["truncated"]):
        def groups(view):
            return {" + ".join(name + (" " + level if level else "") for name, level in zip(names, levels))
                    for names, levels in zip(view["skills"], view["gem_levels"])}
        before, after = groups(a), groups(b)
        if before and after:
            result.extend("− " + group for group in sorted(before - after))
            result.extend("+ " + group for group in sorted(after - before))
    return result


def parse_build(value: str) -> Build:
    """Accept an unmodified PoB2 XML document or its compressed share code."""
    if not isinstance(value, str) or len(value) > MAX_INPUT:
        raise ValueError("Build input is too large.")
    value = value.strip().lstrip("\ufeff")
    if not value:
        raise ValueError("Paste a PoB2 code or XML first.")
    if value.startswith("<"):
        xml = value
    else:
        code = "".join(value.split())
        if not re.fullmatch(r"[A-Za-z0-9_+/-]+={0,2}", code):
            raise ValueError("Invalid PoB share code.")
        try:
            data = base64.b64decode(code + "=" * (-len(code) % 4), altchars=b"-_", validate=True)
            inflater = zlib.decompressobj()
            raw = inflater.decompress(data, MAX_XML + 1)
            if len(raw) > MAX_XML or inflater.unconsumed_tail or not inflater.eof or inflater.unused_data:
                raise ValueError("Incomplete, oversized or trailing compressed data.")
            xml = raw.decode("utf-8-sig")
        except (binascii.Error, zlib.error, UnicodeError) as exc:
            raise ValueError("Invalid or damaged PoB share code.") from exc
    if len(xml.encode("utf-8")) > MAX_XML or re.search(r"<!\s*(DOCTYPE|ENTITY)\b", xml, re.I):
        raise ValueError("Oversized XML or unsupported XML declarations.")
    try:
        root = ET.fromstring(xml)
    except ET.ParseError as exc:
        raise ValueError("Invalid PoB XML.") from exc
    if root.tag != "PathOfBuilding2":
        raise ValueError("This is not a Path of Building 2 build.")
    info = root.find("Build")
    if info is None:
        raise ValueError("The PoB2 build has no Build section.")
    def label(key):
        return info.get(key, "").strip()[:80]
    try:
        level = int(info.get("level", ""))
        if not 1 <= level <= 100:
            level = None
    except ValueError:
        level = None
    return Build(xml, label("className"), label("ascendClassName"), level)
