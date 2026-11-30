"""One active revision per local profile and preference key."""
import re
import sqlite3
from contextlib import closing
from pathlib import Path
from uuid import uuid4

OPTIONS = {"layout": ("prose", "bullets"), "detail": ("standard", "brief")}
DEFAULTS = {key: values[0] for key, values in OPTIONS.items()}

SCHEMA = """
CREATE TABLE IF NOT EXISTS preference (
    profile TEXT NOT NULL,
    key TEXT NOT NULL,
    value TEXT NOT NULL,
    source_id TEXT NOT NULL UNIQUE,
    PRIMARY KEY (profile, key),
    CHECK ((key = 'layout' AND value IN ('prose', 'bullets'))
        OR (key = 'detail' AND value IN ('standard', 'brief')))
)
"""


class Rejected(ValueError):
    """A predictable domain error whose message is safe to return."""


def database_path(db):
    if not str(db).strip() or str(db) == ":memory:":
        raise Rejected("invalid")
    return Path(db).resolve()


def validate_scope(profile, keys):
    if not re.fullmatch(r"[a-z][a-z0-9_-]{0,31}", profile):
        raise Rejected("invalid")
    if not keys or any(key not in OPTIONS for key in keys):
        raise Rejected("invalid")


def lookup(db, profile, keys):
    """Collect keys in one read snapshot, without creating a missing store."""
    validate_scope(profile, keys)
    path = database_path(db)
    if not path.exists():
        return {}
    slots = ",".join("?" for _ in keys)
    with closing(sqlite3.connect(path.as_uri() + "?mode=ro", uri=True)) as con:
        con.execute("BEGIN")
        # A concurrent first write, or a rolled-back first correction, may leave
        # a valid empty database. Inspect the schema in the same snapshot.
        if not con.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='preference'").fetchone():
            return {}
        rows = con.execute(
            f"SELECT key, value, source_id FROM preference WHERE profile=? AND key IN ({slots})",
            (profile, *keys),
        )
        result = {}
        for key, value, source in rows:
            if value not in OPTIONS[key] or not re.fullmatch("[0-9a-f]{32}", source):
                raise Rejected("invalid_store")
            result[key] = {"value": value, "source_id": source}
        return result


def change(db, op, profile, key, value=None):
    validate_scope(profile, (key,))
    if op not in ("remember", "correct", "forget"):
        raise Rejected("invalid")
    if (op == "forget" and value is not None) or (op != "forget" and value not in OPTIONS[key]):
        raise Rejected("invalid")
    with closing(sqlite3.connect(database_path(db), timeout=10)) as con, con:
        con.execute("PRAGMA secure_delete=ON")
        # Serialize the decision and write, including first-use schema creation.
        con.execute("BEGIN IMMEDIATE")
        con.execute(SCHEMA)
        where = (profile, key)
        old = con.execute(
            "SELECT value, source_id FROM preference WHERE profile=? AND key=?", where
        ).fetchone()
        if op == "forget":
            if old:
                con.execute("DELETE FROM preference WHERE profile=? AND key=?", where)
            return {"status": "forgotten" if old else "absent"}
        if old and old[0] == value:
            return {"status": "unchanged", "source_id": old[1]}
        if op == "remember" and old:
            raise Rejected("conflict")
        if op == "correct" and not old:
            raise Rejected("missing")
        source = uuid4().hex
        if old:
            con.execute("UPDATE preference SET value=?, source_id=? WHERE profile=? AND key=?",
                        (value, source, *where))
        else:
            con.execute("INSERT INTO preference(profile,key,value,source_id) VALUES (?,?,?,?)",
                        (*where, value, source))
        return {"status": "corrected" if old else "saved", "source_id": source}
