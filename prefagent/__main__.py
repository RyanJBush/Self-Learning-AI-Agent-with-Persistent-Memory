import argparse
import json
import sqlite3

from .agent import respond
from .store import OPTIONS, Rejected, change, lookup


def main():
    parser = argparse.ArgumentParser(description="Learn explicitly approved project-update preferences.")
    parser.add_argument("--db", default="preferences.sqlite3", help="local SQLite file (parent must exist)")
    commands = parser.add_subparsers(dest="command", required=True)
    for name in ("remember", "inspect", "correct", "forget", "respond"):
        cmd = commands.add_parser(name)
        cmd.add_argument("--profile", required=True, help="lowercase local profile")
        cmd.add_argument("--project", help="optional project within this profile")
        if name == "respond":
            cmd.add_argument("--memory", choices=("on", "off"), default="on")
            for field in ("done", "next", "note"):
                cmd.add_argument("--" + field, required=True)
        else:
            cmd.add_argument("--key", required=True, help=" or ".join(OPTIONS))
            if name in ("remember", "correct"):
                cmd.add_argument("--value", required=True)
    args = parser.parse_args()
    try:
        if args.command == "respond":
            result = respond(args.db, args.profile, args.memory, args.done, args.next, args.note, args.project)
        elif args.command == "inspect":
            row = lookup(args.db, args.profile, (args.key,), args.project).get(args.key)
            result = {"status": "active" if row else "absent", "record": row}
        else:
            result = change(args.db, args.command, args.profile, args.key, getattr(args, "value", None), args.project)
    except Rejected as exc:
        print(json.dumps({"status": str(exc)}))
        return 2
    except (sqlite3.Error, OSError):
        print(json.dumps({"status": "storage_error"}))
        return 1
    print(json.dumps(result, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
