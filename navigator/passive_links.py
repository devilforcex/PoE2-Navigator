"""Local decoder for the official PoE2 passive tree URL format, version 7."""
import base64
import json
from dataclasses import dataclass
import re
import struct

from .core import ROOT

PATCHES = ("0_5", "1_0")


@dataclass(frozen=True)
class Tree:
    character: int
    ascendancy: int
    nodes: dict[int, tuple[int | None, int | None]]


def decode(url):
    match = re.fullmatch(r"https://(?:www\.)?pathofexile2\.com/game/passive-skill-tree/"
                         r"([a-zA-Z0-9_-]{11,16384}={0,2})", url.strip())
    if not match:
        raise ValueError
    token = match[1]
    data = base64.b64decode(token + "=" * (-len(token) % 4), altchars=b"-_", validate=True)
    canonical = base64.urlsafe_b64encode(data).decode("ascii")
    if token not in (canonical, canonical.rstrip("=")):
        raise ValueError
    offset = 0

    def take(fmt):
        nonlocal offset
        try:
            values = struct.unpack_from(">" + fmt, data, offset)
        except struct.error as exc:
            raise ValueError from exc
        offset += struct.calcsize(">" + fmt)
        return values

    version, character, ascendancy, count = take("IBBH")
    if version != 7:
        raise ValueError
    nodes = {}
    for _ in range(count):
        node, flags = take("HH")
        if flags & ~3 or node in nodes:
            raise ValueError
        weapon = take("B")[0] if flags & 1 else None
        override = take("H")[0] if flags & 2 else None
        nodes[node] = (weapon, override)
    if offset != len(data):
        raise ValueError
    return Tree(character, ascendancy, nodes)


def describe(tree, node, t):
    weapon, override = tree.nodes[node]
    text = f"#{node}"
    if weapon is not None:
        text += t(" · комплект ", " · set ") + str(weapon)
    if override is not None:
        text += t(" · замяна ", " · override ") + f"#{override}"
    return text


def next_steps(a, b, patch, t):
    if patch not in PATCHES or a.character != 2 or b.character != 2 or a.ascendancy != b.ascendancy:
        return
    reference = json.loads((ROOT / "data/ranger.json").read_text(encoding="utf8"))
    for route in (reference["precision"], *reference["routes"]):
        path = [route["anchor"], *(node for node, _ in route["steps"])]
        if any(node not in b.nodes for node in path):
            continue
        if any(tree.nodes[node] != (None, None) for tree in (a, b) for node in path if node in tree.nodes):
            continue
        taken = sum(node in a.nodes for node in path)
        if not 0 < taken < len(path) or not all(node in a.nodes for node in path[:taken]):
            continue
        node, bonus = route["steps"][taken - 1]
        yield (t(route["bg"], route["en"]) + " · " + route["name"] +
               f"\n#{path[taken - 1]} → #{node} · {bonus}")


def review(current, target, t, patch=None):
    a = decode(current)
    lines = [t("Клас", "Class") + f" #{a.character} · Ascendancy #{a.ascendancy}",
             t("Възли", "Nodes") + f" · {len(a.nodes)}"]
    if not target.strip():
        return "\n".join(lines + [describe(a, key, t) for key in a.nodes])
    b = decode(target)
    if a.character != b.character:
        return t("Различни класове. Избери две дървета за един клас.",
                 "Different classes. Choose two trees for the same class.")
    if a.ascendancy != b.ascendancy:
        lines.append(t("Различна специализация", "Different ascendancy") + f" → #{b.ascendancy}")
    shared = a.nodes.keys() & b.nodes.keys()
    changed = sorted(k for k in shared if a.nodes[k] != b.nodes[k])
    lines.append(t("Съвпадат", "Identical") + f" · {len(shared) - len(changed)}")
    if patch in PATCHES:
        options = list(next_steps(a, b, patch, t))
        if options:
            lines.append(t("\nПровери следващия възел в играта", "\nCheck the next node in game"))
            lines.extend(options)
        else:
            lines.append(t("Няма потвърдена следваща стъпка за Ranger.",
                           "No verified next Ranger step."))
    for source, other, title in ((b, a, t("Само в целевото", "Target only")),
                                 (a, b, t("Само в текущото", "Current only"))):
        keys = sorted(source.nodes.keys() - other.nodes.keys())
        lines.append(f"\n{title} · {len(keys)}")
        lines.extend(describe(source, key, t) for key in keys)
    lines.append(t("\nПроменени", "\nChanged") + f" · {len(changed)}")
    lines.extend(describe(a, key, t) + " → " + describe(b, key, t) for key in changed)
    lines.append(t("\nСравнението е по идентификатори. Провери версията и връзките в играта.",
                   "\nCompared by ID. Verify the patch and connections in game."))
    return "\n".join(lines)
