"""Versioned, local character profiles and portable progress backups."""
import json
import re
import sqlite3
import uuid

from .builds import MAX_INPUT, parse_build
from .sources import share_link

FORMAT = "poe2-navigator-profile"
VERSION = 1
MAX_BACKUP = 16 * 1024 * 1024


def profile_name(value):
    if not isinstance(value, str):
        raise ValueError("Invalid profile name.")
    value = value.strip()
    if not 1 <= len(value) <= 64 or re.search(r"[\x00-\x1f\x7f]", value):
        raise ValueError("Profile names must contain 1–64 printable characters.")
    return value


def empty_progress(ids):
    return {"selected": "altars" if "altars" in ids else next(iter(sorted(ids))),
            "done": [], "active": [], "only_active": False, "altars": 0}


def validate_progress(data, ids):
    if not isinstance(data, dict):
        raise ValueError("Invalid progress.")
    selected = data.get("selected")
    if not isinstance(selected, str) or selected not in ids:
        raise ValueError("The selected quest is not in this catalogue.")
    groups = []
    for key in ("done", "active"):
        values = data.get(key)
        if not isinstance(values, list) or any(not isinstance(v, str) or v not in ids for v in values):
            raise ValueError("The backup contains unknown quest IDs.")
        groups.append(set(values))
    done, active = groups
    count = data.get("altars")
    if done & active or type(count) is not int or not 0 <= count <= 3 or type(data.get("only_active")) is not bool:
        raise ValueError("Invalid progress states or altar count.")
    return {"selected": selected, "done": sorted(done), "active": sorted(active),
            "only_active": data["only_active"], "altars": count}


def profile_document(profile, ids):
    progress = validate_progress(profile["progress"], ids)
    build = None
    if profile["xml"]:
        build = {"xml": parse_build(profile["xml"]).xml, "source": profile["source"]}
    return {"format": FORMAT, "version": VERSION, "name": profile_name(profile["name"]),
            "progress": progress, "build": build}


def read_document(text, ids):
    if not isinstance(text, str) or len(text.encode("utf-8")) > MAX_BACKUP:
        raise ValueError("Profile backup is too large.")
    try:
        doc = json.loads(text)
    except (ValueError, RecursionError) as exc:
        raise ValueError("Invalid profile JSON.") from exc
    if not isinstance(doc, dict) or doc.get("format") != FORMAT or doc.get("version") != VERSION:
        raise ValueError("Unsupported profile format or version.")
    name = profile_name(doc.get("name"))
    progress = validate_progress(doc.get("progress"), ids)
    xml, source = "", ""
    build = doc.get("build")
    if build is not None:
        if not isinstance(build, dict):
            raise ValueError("Invalid build in profile.")
        xml = parse_build(build.get("xml")).xml
        if build.get("source"):
            source = share_link(build["source"]).page
    return {"name": name, "progress": progress, "xml": xml, "source": source}


class ProfileStore:
    def __init__(self, db: sqlite3.Connection, ids):
        self.db, self.ids = db, set(ids)
        db.execute("""CREATE TABLE IF NOT EXISTS profiles(
            id TEXT PRIMARY KEY, name TEXT NOT NULL, name_key TEXT NOT NULL UNIQUE,
            progress TEXT NOT NULL, build_xml TEXT NOT NULL DEFAULT '',
            source TEXT NOT NULL DEFAULT '')""")
        db.execute("""CREATE TABLE IF NOT EXISTS progress_undo(
            profile_id TEXT PRIMARY KEY, progress TEXT NOT NULL)""")
        db.execute("""CREATE TABLE IF NOT EXISTS build_undo(
            profile_id TEXT PRIMARY KEY, build_xml TEXT NOT NULL, source TEXT NOT NULL)""")
        # Migrate the original single-profile data once. Keep legacy tables intact.
        if not db.execute("SELECT 1 FROM profiles LIMIT 1").fetchone():
            prefs = dict(db.execute("SELECT key,value FROM prefs"))
            state = empty_progress(self.ids)
            state["selected"] = prefs.get("selected") if prefs.get("selected") in self.ids else state["selected"]
            state["done"] = sorted({row[0] for row in db.execute("SELECT id FROM done")} & self.ids)
            try:
                active = json.loads(prefs.get("active", "[]"))
                state["active"] = sorted((set(active) & self.ids) - set(state["done"]))
            except (ValueError, TypeError):
                pass
            state["only_active"] = prefs.get("only_active") == "1"
            try:
                state["altars"] = max(0, min(3, int(prefs.get("altars", "0"))))
            except ValueError:
                pass
            with db:
                db.execute("INSERT INTO profiles(id,name,name_key,progress) VALUES(?,?,?,?)",
                           ("default", "Default", "default", json.dumps(state)))
                db.execute("INSERT OR REPLACE INTO prefs VALUES('current_profile',?)", ("default",))

    def list(self):
        return list(self.db.execute("SELECT id,name FROM profiles ORDER BY name_key,id"))

    def current(self):
        row = self.db.execute("SELECT value FROM prefs WHERE key='current_profile'").fetchone()
        return row[0] if row and self.db.execute("SELECT 1 FROM profiles WHERE id=?", row).fetchone() else self.list()[0][0]

    def select(self, key):
        if not self.db.execute("SELECT 1 FROM profiles WHERE id=?", (key,)).fetchone():
            raise ValueError("Unknown profile.")
        with self.db:
            self.db.execute("INSERT OR REPLACE INTO prefs VALUES('current_profile',?)", (key,))

    def get(self, key):
        row = self.db.execute("SELECT name,progress,build_xml,source FROM profiles WHERE id=?", (key,)).fetchone()
        if not row:
            raise ValueError("Unknown profile.")
        return {"name": row[0], "progress": validate_progress(json.loads(row[1]), self.ids),
                "xml": row[2], "source": row[3]}

    def create(self, name, progress=None, xml="", source=""):
        name = profile_name(name)
        progress = validate_progress(progress if progress is not None else empty_progress(self.ids), self.ids)
        if xml:
            xml = parse_build(xml).xml
        if source:
            source = share_link(source).page
        key = uuid.uuid4().hex
        try:
            with self.db:
                self.db.execute("INSERT INTO profiles VALUES(?,?,?,?,?,?)",
                                (key, name, name.casefold(), json.dumps(progress), xml, source))
        except sqlite3.IntegrityError as exc:
            raise ValueError("A profile with this name already exists.") from exc
        return key

    def rename(self, key, name):
        name = profile_name(name)
        try:
            with self.db:
                self.db.execute("UPDATE profiles SET name=?,name_key=? WHERE id=?", (name, name.casefold(), key))
        except sqlite3.IntegrityError as exc:
            raise ValueError("A profile with this name already exists.") from exc

    def update(self, key, progress, remember=False):
        progress = validate_progress(progress, self.ids)
        with self.db:
            if remember:
                previous = self.db.execute("SELECT progress FROM profiles WHERE id=?", (key,)).fetchone()
                if previous:
                    old = json.loads(previous[0])
                    if any(old[k] != progress[k] for k in ("done", "active", "only_active", "selected")):
                        self.db.execute("INSERT OR REPLACE INTO progress_undo VALUES(?,?)", (key, previous[0]))
            self.db.execute("UPDATE profiles SET progress=? WHERE id=?", (json.dumps(progress), key))

    def can_undo(self, key):
        return bool(self.db.execute("SELECT 1 FROM progress_undo WHERE profile_id=?", (key,)).fetchone())

    def undo(self, key):
        row = self.db.execute("SELECT progress FROM progress_undo WHERE profile_id=?", (key,)).fetchone()
        if not row:
            return False
        previous = validate_progress(json.loads(row[0]), self.ids)
        previous["altars"] = self.get(key)["progress"]["altars"]
        with self.db:
            self.db.execute("UPDATE profiles SET progress=? WHERE id=?", (json.dumps(previous), key))
            self.db.execute("DELETE FROM progress_undo WHERE profile_id=?", (key,))
        return True

    def can_undo_build(self, key):
        return bool(self.db.execute("SELECT 1 FROM build_undo WHERE profile_id=?", (key,)).fetchone())

    def previous_build(self, key):
        return self.db.execute("SELECT build_xml,source FROM build_undo WHERE profile_id=?", (key,)).fetchone()

    def update_build(self, key, xml, source=""):
        xml = parse_build(xml).xml
        source = share_link(source).page if source else ""
        old = self.get(key)
        if (old["xml"], old["source"]) == (xml, source):
            return False
        with self.db:
            self.db.execute("INSERT OR REPLACE INTO build_undo VALUES(?,?,?)",
                            (key, old["xml"], old["source"]))
            self.db.execute("UPDATE profiles SET build_xml=?,source=? WHERE id=?", (xml, source, key))
        return True

    def undo_build(self, key):
        previous = self.previous_build(key)
        if previous is None:
            return False
        with self.db:
            self.db.execute("UPDATE profiles SET build_xml=?,source=? WHERE id=?", (*previous, key))
            self.db.execute("DELETE FROM build_undo WHERE profile_id=?", (key,))
        return True

    def delete(self, key):
        if len(self.list()) <= 1:
            raise ValueError("Keep at least one profile.")
        was_current = self.current() == key
        with self.db:
            self.db.execute("DELETE FROM profiles WHERE id=?", (key,))
            self.db.execute("DELETE FROM build_undo WHERE profile_id=?", (key,))
            self.db.execute("DELETE FROM progress_undo WHERE profile_id=?", (key,))
        if was_current:
            self.select(self.list()[0][0])
