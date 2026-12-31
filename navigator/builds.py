"""Local, bounded PoE2 build import. No game access or build calculations."""
import base64
import binascii
from dataclasses import dataclass
import re
import xml.etree.ElementTree as ET
import zlib

MAX_XML = 8 * 1024 * 1024
MAX_INPUT = 12 * 1024 * 1024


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
        if items is not None:
            names = {}
            # PoB normally stores item definitions beside the item sets.
            for item in list(item_section.findall("Item")) + list(items.findall("Item")):
                lines = [line.strip() for line in (item.text or "").splitlines() if line.strip()]
                if lines and lines[0].startswith("Rarity:"):
                    lines = lines[1:]
                if lines and item.get("id"):
                    names[item.get("id")] = lines[0][:120]
            for slot in items.findall("Slot"):
                if slot.get("itemId") in names:
                    equipment.append((slot.get("name", "")[:60], names[slot.get("itemId")]))

        tree = root.find("Tree")
        specs = tree.findall("Spec") if tree is not None else []
        nodes = None
        try:
            index = int(tree.get("activeSpec", "0")) - 1 if tree is not None else -1
            if 0 <= index < len(specs) and specs[index].get("nodes") is not None:
                nodes = len([v for v in specs[index].get("nodes").split(",") if v.strip()])
        except ValueError:
            pass
        return {"skills": groups, "gem_levels": levels, "truncated": truncated,
                "equipment": equipment[:30], "tree_nodes": nodes}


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
