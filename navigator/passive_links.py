"""Local decoder for the official PoE2 passive tree URL format, version 7."""
import base64
from dataclasses import dataclass
import re
import struct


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


def review(current, target, t):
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
