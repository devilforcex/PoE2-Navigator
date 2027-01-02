#!/usr/bin/env python3
"""Regenerate the optional art *references* from a pinned RePoE snapshot.
No artwork is downloaded or bundled. Run explicitly, not during a site build.
"""
import json
from concurrent.futures import ThreadPoolExecutor
import re
import unicodedata
import urllib.parse
import urllib.request
from pathlib import Path

REV = "b8b897d8ec79b2a53ba95b995ae28841c6d99ac4"
BASE_FILES = ["Amulet.json","Belt.json","Body Armour.json","Boots.json","Bow.json","Buckler.json","Claw.json","CrestShield.json","Crossbow.json","Dagger.json","Flail.json","Focus.json","Gloves.json","Helmet.json","Jewel.json","LifeFlask.json","ManaFlask.json","One Hand Axe.json","One Hand Mace.json","One Hand Sword.json","Quiver.json","Ring.json","Sceptre.json","Spear.json","Staff.json","Talisman.json","Targe.json","TowerShield.json","TrapTool.json","Two Hand Axe.json","Two Hand Mace.json","Two Hand Sword.json","UtilityFlask.json","Wand.json","Warstaff.json"]
ROOT = "https://raw.githubusercontent.com/repoe-fork/poe2/" + REV + "/data/"

def read(name):
    with urllib.request.urlopen(ROOT + urllib.parse.quote(name, safe="/"), timeout=60) as response:
        return json.load(response)

def key(name):
    return " ".join(unicodedata.normalize("NFKC", name).strip().lower().split())

def path(value):
    if not isinstance(value, str) or not re.fullmatch(r"Art/(?:2DItems|2DArt)/[A-Za-z0-9_ /.'()-]+\.dds", value, re.I):
        return None
    if ".." in value or "//" in value:
        return None
    return value.replace("/4k/", "/")[:-4] + ".webp"

def collect(rows, extract):
    result, ambiguous = {}, set()
    for row in rows:
        name, image, extra = extract(row)
        image = path(image)
        if not name or not image:
            continue
        name = key(name)
        value = [image, extra] if extra is not None else image
        if name in ambiguous:
            continue
        if name in result and result[name] != value:
            del result[name]
            ambiguous.add(name)
        else:
            result[name] = value
    return result

def format_catalog(result):
    def compact(value):
        return json.dumps(value, ensure_ascii=False, separators=(",", ":"), sort_keys=True)
    lines = ["{"]
    keys = sorted(result)
    for i, name in enumerate(keys):
        value = result[name]
        comma = "," if i < len(keys) - 1 else ""
        if isinstance(value, dict):
            lines.append("  " + compact(name) + ": {")
            entries = sorted(value)
            for j, entry in enumerate(entries):
                end = "," if j < len(entries) - 1 else ""
                lines.append("    " + compact(entry) + ": " + compact(value[entry]) + end)
            lines.append("  }" + comma)
        else:
            lines.append("  " + compact(name) + ": " + compact(value) + comma)
    return "\n".join(lines + ["}", ""])

def main():
    with ThreadPoolExecutor(max_workers=5) as pool:
        groups = list(pool.map(lambda name: read("base_items/" + name), BASE_FILES))
    bases = [row for group in groups for row in group.values()
             if row.get("release_state") == "released"]
    uniques = [row for row in read("uniques.json").values() if not row.get("is_alternate_art")]
    gems = [row for row in read("skill_gems.json").values()
            if (row.get("base_item") or {}).get("release_state") == "released"]
    result = {
        "version": 1,
        "source": "https://github.com/repoe-fork/poe2/tree/" + REV,
        "bases": collect(bases, lambda r: (r.get("name"), (r.get("visual_identity") or {}).get("dds_file"), None)),
        "uniques": collect(uniques, lambda r: (r.get("name"), (r.get("visual_identity") or {}).get("dds_file"), None)),
        "gems": collect(gems, lambda r: ((r.get("base_item") or {}).get("display_name"), r.get("icon_dds_file"), r.get("color"))),
    }
    output = Path(__file__).resolve().parents[1] / "web" / "art-catalog.json"
    output.write_text(format_catalog(result), encoding="utf-8")
    print("Wrote", output)

if __name__ == "__main__":
    main()
