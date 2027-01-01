import hashlib
import json
import os
from pathlib import Path
import re
import sqlite3
from .profiles import ProfileStore

ROOT = Path(__file__).resolve().parents[1]


def preview_id(root=ROOT):
    """Identify local application files independently of Git and user data."""
    digest = hashlib.sha256()
    for pattern in ("main.py", "navigator/*.py", "navigator/ocr.ps1", "data/*.json"):
        for path in sorted(root.glob(pattern)):
            digest.update(path.relative_to(root).as_posix().encode() + b"\0")
            digest.update(path.read_bytes().replace(b"\r\n", b"\n") + b"\0")
    return "0.1.1-preview.2 · " + digest.hexdigest()[:10]


PREVIEW_ID = preview_id()
DEFAULT_LOG = Path(r"D:\SteamLibrary\steamapps\common\Path of Exile 2\logs\Client.txt")
ZONES = {
    "G1_town": "Clearfell Encampment", "G1_1": "The Riverbank", "G1_2": "Clearfell",
    "G1_3": "Mud Burrow", "G1_4": "The Grelwood", "G1_5": "The Red Vale",
    "G1_6": "The Grim Tangle", "G1_7": "Cemetery of the Eternals",
    "G1_11": "Hunting Grounds", "G1_12": "Freythorn", "G1_13_1": "Ogham Farmlands",
    "G1_13_2": "Ogham Village", "G1_14": "The Manor Ramparts", "G1_15": "Ogham Manor"
}
# Whitelist log event prefixes so chat cannot direct the overlay.
EVENT = re.compile(r'^(?:[^\[\r\n]{0,160}\[(?:INFO|DEBUG) Client \d+\] )?(?:Generating level \d+ area "([\w]+)"|(?:\:\s*)?You have entered ([^.\r\n]{1,80})\.)')
KNOWN = set(ZONES.values()) | {"Tomb of the Consort", "Mausoleum of the Praetor", "Lost Catacombs", "Root Hollow"}


ACT2_CODES = {
    "G2_town": "The Ardura Caravan", "G2_1": "Vastiri Outskirts", "G2_2": "Traitor's Passage",
    "G2_3": "The Halani Gates", "G2_3a": "The Halani Gates", "G2_3s": "The Halani Gates",
    "G2_4_1": "Keth", "G2_4_2": "The Lost City", "G2_4_3": "Buried Shrines",
    "G2_5_1": "Mastodon Badlands", "G2_5_2": "The Bone Pits", "G2_6": "Valley of the Titans",
    "G2_7": "The Titan Grotto", "G2_8": "Deshar", "G2_8a": "Deshar",
    "G2_9_1": "Path of Mourning", "G2_9_2": "The Spires of Deshar",
    "G2_10_1": "Mawdun Quarry", "G2_10_2": "Mawdun Mine",
    "G2_12": "Dreadnought", "G2_13": "Trial of the Sekhemas",
}
ZONES.update(ACT2_CODES)
ACT2 = set(ACT2_CODES.values()) | {"The Dreadnought", "Dreadnought Vanguard", "Lightless Passage"}
KNOWN.update(ACT2)


def zone_line(line):
    m = EVENT.match(line.strip())
    if not m:
        return None
    code, name = m.groups()
    if name:
        return name if name in KNOWN else "?"
    return ZONES.get(code, code if re.fullmatch(r"G[12]_[a-zA-Z0-9_]{1,20}", code) else "?")


def latest_zone(data, start, end):
    """Search backwards for candidate event lines, validating each complete prefix."""
    markers = (b"Generating level ", b"You have entered ")
    positions = [data.rfind(marker, start, end) for marker in markers]
    while (pos := max(positions)) >= start:
        left = max(start, data.rfind(b"\n", start, pos) + 1)
        right = data.find(b"\n", pos, end)
        if right >= 0:
            value = zone_line(data[left:right].decode("utf-8", "replace"))
            if value:
                return value
        for i, marker in enumerate(markers):
            if positions[i] >= left:
                positions[i] = data.rfind(marker, start, left)
    return None


class ZoneTail:
    def __init__(self, path):
        self.path = Path(path)
        self.offset = 0
        self.identity = None
        self.zone = ""

    def poll(self):
        try:
            with self.path.open("rb") as f:
                st = os.fstat(f.fileno())
                if st.st_ino != self.identity or st.st_size < self.offset:
                    self.identity, self.offset, self.zone = st.st_ino, 0, ""
                if st.st_size == self.offset:
                    return self.zone
                start = max(self.offset, st.st_size - 2_000_000)
                skipped = start > self.offset
                f.seek(start)
                data = f.read(2_000_000)
                end = data.rfind(b"\n") + 1
                if skipped:
                    self.zone = ""
                    # The first fragment may start in the middle of chat.
                    first = data.find(b"\n") + 1
                else:
                    first = 0
                if end:
                    self.offset = start + end
            self.zone = latest_zone(data, first, end) or self.zone
        except OSError:
            self.identity, self.offset, self.zone = None, 0, ""
        return self.zone


class Journal:
    def __init__(self, file):
        self.db = sqlite3.connect(file)
        self.db.executescript("""
            CREATE TABLE IF NOT EXISTS quests(id TEXT PRIMARY KEY,act INTEGER,seq INTEGER,payload TEXT);
            CREATE TABLE IF NOT EXISTS prefs(key TEXT PRIMARY KEY,value TEXT);
            CREATE TABLE IF NOT EXISTS done(id TEXT PRIMARY KEY);
        """)
        quests = []
        for source in sorted((ROOT / "data").glob("act*.json")):
            quests.extend(json.loads(source.read_text(encoding="utf-8")))
        assert quests and len({q["id"] for q in quests}) == len(quests)
        with self.db:
            self.db.execute("DELETE FROM quests")
            self.db.executemany("INSERT INTO quests VALUES(?,?,?,?)", [
                (q["id"], q["act"], i, json.dumps(q)) for i, q in enumerate(quests)])
        self.items = [json.loads(x[0]) for x in self.db.execute("SELECT payload FROM quests ORDER BY act,seq")]
        self.ids = [q["id"] for q in self.items]
        self.profiles = ProfileStore(self.db, self.ids)
        self._load_profile(self.profiles.current())

    def _load_profile(self, key):
        profile = self.profiles.get(key)
        self.profile_id, self.profile_name, self._progress = key, profile["name"], profile["progress"]
        self.index = self.ids.index(self._progress["selected"])
        self.done = set(self._progress["done"])
        self.active = set(self._progress["active"])
        self.only_active = self._progress["only_active"]
        if self.quest["id"] not in self.pending():
            self.select(self.next_index())

    def switch_profile(self, key):
        self.profiles.select(key)
        self._load_profile(key)

    def create_profile(self, name, progress=None, xml="", source=""):
        key = self.profiles.create(name, progress, xml, source)
        self.switch_profile(key)
        return key

    @property
    def auto_act(self):
        return self.get(f"auto_act:{self.profile_id}", "1") == "1"

    @property
    def act_items(self):
        return [q for q in self.items if q["act"] == self.quest["act"]]

    @property
    def act_ids(self):
        return {q["id"] for q in self.act_items}

    @auto_act.setter
    def auto_act(self, enabled):
        self.put(f"auto_act:{self.profile_id}", int(enabled))

    def act_index(self, act):
        indices = [i for i, q in enumerate(self.items) if q["act"] == act]
        for i in indices:
            if self.ids[i] in self.active:
                return i
        return next((i for i in indices if self.ids[i] not in self.done), indices[0])

    def pending(self):
        return self.act_ids & self.active if self.only_active else self.act_ids - self.done

    def next_index(self, step=1):
        pending = self.pending()
        for offset in range(1, len(self.ids)+1):
            idx = (self.index + step*offset) % len(self.ids)
            if self.ids[idx] in pending:
                return idx
        return self.index

    def save_progress(self, done, active, only_active, *, follow=None):
        if done & active or not (done | active) <= set(self.ids):
            raise ValueError("Invalid quest states")
        progress = dict(self._progress, done=sorted(done), active=sorted(active), only_active=bool(only_active))
        if follow is not None:
            if follow not in active or follow not in self.act_ids:
                raise ValueError("Follow requires an active quest in this act")
            progress["selected"] = follow
        self.profiles.update(self.profile_id, progress, remember=True)
        if follow is not None:
            self.index = self.ids.index(follow)
        self._progress = progress
        self.done, self.active, self.only_active = done, active, only_active

    def undo_progress(self):
        if self.profiles.undo(self.profile_id):
            self._load_profile(self.profile_id)
            return True
        return False

    @property
    def quest(self):
        return self.items[self.index]

    def get(self, key, fallback=""):
        if key == "selected":
            return self._progress["selected"]
        if key == "active":
            return json.dumps(self._progress["active"])
        if key == "only_active":
            return str(int(self._progress["only_active"]))
        if key == "altars":
            return str(self._progress["altars"])
        row = self.db.execute("SELECT value FROM prefs WHERE key=?", (key,)).fetchone()
        return row[0] if row else fallback

    def put(self, key, value):
        if key in {"selected", "altars"}:
            progress = dict(self._progress)
            progress[key] = int(value) if key == "altars" else value
            self.profiles.update(self.profile_id, progress)
            self._progress = progress
            return
        with self.db:
            self.db.execute("INSERT OR REPLACE INTO prefs VALUES(?,?)", (key, str(value)))

    def select(self, index):
        self.index = index % len(self.items)
        self.put("selected", self.quest["id"])

    def toggle(self):
        key = self.quest["id"]
        self.save_progress(self.done ^ {key}, self.active - {key}, self.only_active)

    def targets(self, zone):
        table = self.quest["targets"]
        return table.get(zone, table["*"])

    def close(self):
        self.db.close()
