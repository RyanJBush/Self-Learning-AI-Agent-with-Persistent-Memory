"""One active revision per local profile and preference key."""
import re
import sqlite3
from contextlib import closing
from pathlib import Path
from uuid import uuid4

OPTIONS = {"layout": ("prose", "bullets"), "detail": ("standard", "brief")}
DEFAULTS = {key: values[0] for key, values in OPTIONS.items()}

def storage_scope(profile, project):
    if project is None:
        return "preference", ("profile",), (profile,)
    return "project_preference", ("profile", "project"), (profile, project)


def ensure_table(con, table, columns):
    # Identifiers come only from storage_scope; all user values use bindings.
    scope_fields = ", ".join(f"{name} TEXT NOT NULL" for name in columns)
    con.execute(f"""
CREATE TABLE IF NOT EXISTS {table} (
    {scope_fields},
    key TEXT NOT NULL,
    value TEXT NOT NULL,
    source_id TEXT NOT NULL UNIQUE,
    PRIMARY KEY ({", ".join(columns)}, key),
    CHECK ((key = 'layout' AND value IN ('prose', 'bullets'))
        OR (key = 'detail' AND value IN ('standard', 'brief')))
)
""")


class Rejected(ValueError):
    """A predictable domain error whose message is safe to return."""


def database_path(db):
    if not str(db).strip() or str(db) == ":memory:":
        raise Rejected("invalid")
    return Path(db).resolve()


def validate_scope(profile, keys, project=None):
    names = (profile,) if project is None else (profile, project)
    if any(not re.fullmatch(r"[a-z][a-z0-9_-]{0,31}", name) for name in names):
        raise Rejected("invalid")
    if not keys or any(key not in OPTIONS for key in keys):
        raise Rejected("invalid")


def lookup(db, profile, keys, project=None, *, inherit=False):
    """Collect keys in one read snapshot, without creating a missing store."""
    validate_scope(profile, keys, project)
    path = database_path(db)
    if not path.exists():
        return {}
    slots = ",".join("?" for _ in keys)
    with closing(sqlite3.connect(path.as_uri() + "?mode=ro", uri=True)) as con:
        con.execute("BEGIN")
        # A concurrent first write, or a rolled-back first correction, may leave
        # a valid empty database. Inspect the schema in the same snapshot.
        levels = [project]
        if inherit and project is not None:
            levels.insert(0, None)
        result = {}
        for level in levels:
            table, columns, params = storage_scope(profile, level)
            if not con.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (table,)).fetchone():
                continue
            where = " AND ".join(f"{c}=?" for c in columns)
            rows = con.execute(f"SELECT key,value,source_id FROM {table} WHERE {where} AND key IN ({slots})",
                               (*params, *keys))
            for key, value, source in rows:
                if value not in OPTIONS[key] or not re.fullmatch("[0-9a-f]{32}", source):
                    raise Rejected("invalid_store")
                result[key] = {"value": value, "source_id": source}
                if inherit:
                    result[key]["scope"] = "profile" if level is None else "project"
        return result


def change(db, op, profile, key, value=None, project=None):
    validate_scope(profile, (key,), project)
    if op not in ("remember", "correct", "forget"):
        raise Rejected("invalid")
    if (op == "forget" and value is not None) or (op != "forget" and value not in OPTIONS[key]):
        raise Rejected("invalid")
    with closing(sqlite3.connect(database_path(db), timeout=10)) as con, con:
        con.execute("PRAGMA secure_delete=ON")
        # Serialize the decision and write, including first-use schema creation.
        con.execute("BEGIN IMMEDIATE")
        table, scope_columns, params = storage_scope(profile, project)
        ensure_table(con, table, scope_columns)
        columns = (*scope_columns, "key")
        condition = " AND ".join(f"{c}=?" for c in columns)
        where = (*params, key)
        old = con.execute(
            f"SELECT value, source_id FROM {table} WHERE {condition}", where
        ).fetchone()
        if op == "forget":
            if old:
                con.execute(f"DELETE FROM {table} WHERE {condition}", where)
            return {"status": "forgotten" if old else "absent"}
        if old and old[0] == value:
            return {"status": "unchanged", "source_id": old[1]}
        if op == "remember" and old:
            raise Rejected("conflict")
        if op == "correct" and not old:
            raise Rejected("missing")
        source = uuid4().hex
        if old:
            con.execute(f"UPDATE {table} SET value=?, source_id=? WHERE {condition}",
                        (value, source, *where))
        else:
            names = (*columns, "value", "source_id")
            slots = ",".join("?" for _ in names)
            con.execute(f"INSERT INTO {table}({','.join(names)}) VALUES ({slots})",
                        (*where, value, source))
        return {"status": "corrected" if old else "saved", "source_id": source}
