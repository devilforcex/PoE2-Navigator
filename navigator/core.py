import json
from pathlib import Path
import re
import sqlite3

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_LOG = Path(r"D:\SteamLibrary\steamapps\common\Path of Exile 2\logs\Client.txt")
ZONES = {
    "G1_town": "Clearfell Encampment", "G1_1": "The Riverbank", "G1_2": "Clearfell",
    "G1_3": "Mud Burrow", "G1_4": "The Grelwood", "G1_5": "The Red Vale",
    "G1_6": "The Grim Tangle", "G1_7": "Cemetery of the Eternals",
    "G1_11": "Hunting Grounds", "G1_12": "Freythorn", "G1_13_1": "Ogham Farmlands",
    "G1_13_2": "Ogham Village", "G1_14": "The Manor Ramparts", "G1_15": "Ogham Manor"
}
# Whitelist log event prefixes so chat cannot direct the overlay.
EVENT = re.compile(r'^(?:.*?\[(?:INFO|DEBUG) Client \d+\] )?(?:Generating level \d+ area "([\w]+)"|(?:\:\s*)?You have entered ([^.\r\n]{1,80})\.)')
KNOWN = set(ZONES.values()) | {"Tomb of the Consort", "Mausoleum of the Praetor", "Lost Catacombs", "Root Hollow"}


def zone_line(line):
    m = EVENT.match(line.strip())
    if not m:
        return None
    code, name = m.groups()
    if name:
        return name if name in KNOWN else "?"
    return ZONES.get(code, code if re.fullmatch(r"G1_[a-zA-Z0-9_]{1,20}", code) else "?")


class ZoneTail:
    def __init__(self, path):
        self.path = Path(path)
        self.offset = 0
        self.identity = None
        self.zone = ""

    def poll(self):
        try:
            st = self.path.stat()
            if st.st_ino != self.identity or st.st_size < self.offset:
                self.identity, self.offset, self.zone = st.st_ino, 0, ""
            if st.st_size == self.offset:
                return self.zone
            with self.path.open("rb") as f:
                f.seek(max(self.offset, st.st_size - 2_000_000))
                data = f.read(2_000_000)
                end = data.rfind(b"\n") + 1
                self.offset = f.tell() - len(data) + end
            for line in reversed(data[:end].decode("utf-8", "ignore").splitlines()):
                value = zone_line(line)
                if value:
                    self.zone = value
                    break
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
        self.index = self.ids.index(self.get("selected", "altars")) if self.get("selected", "altars") in self.ids else 0
        self.done = {row[0] for row in self.db.execute("SELECT id FROM done")} & set(self.ids)
        self.active = set(json.loads(self.get("active", "[]"))) & set(self.ids) - self.done
        self.only_active = self.get("only_active") == "1"
        if self.quest["id"] not in self.pending():
            self.select(self.next_index())

    def pending(self):
        return self.active if self.only_active else set(self.ids) - self.done

    def next_index(self, step=1):
        pending = self.pending()
        for offset in range(1, len(self.ids)+1):
            idx = (self.index + step*offset) % len(self.ids)
            if self.ids[idx] in pending:
                return idx
        return self.index

    def save_progress(self, done, active, only_active):
        if done & active or not (done | active) <= set(self.ids):
            raise ValueError("Invalid quest states")
        with self.db:
            self.db.executemany("DELETE FROM done WHERE id=?", [(key,) for key in self.done - done])
            self.db.executemany("INSERT INTO done VALUES(?)", [(key,) for key in done - self.done])
            self.db.executemany("INSERT OR REPLACE INTO prefs VALUES(?,?)", [
                ("active", json.dumps(sorted(active))), ("only_active", str(int(only_active)))])
        self.done, self.active, self.only_active = done, active, only_active

    @property
    def quest(self):
        return self.items[self.index]

    def get(self, key, fallback=""):
        row = self.db.execute("SELECT value FROM prefs WHERE key=?", (key,)).fetchone()
        return row[0] if row else fallback

    def put(self, key, value):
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
