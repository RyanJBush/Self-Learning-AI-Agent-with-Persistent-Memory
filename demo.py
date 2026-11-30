"""Each displayed step calls the public CLI in a new interpreter."""
import tempfile
from pathlib import Path
from evaluation.run import invoke


def main():
    facts = {"done": "Atlas parser landed.", "next": "Replay the fixture.", "note": "Two checks passed."}
    with tempfile.TemporaryDirectory(dir=".", prefix=".demo-") as tmp:
        db = Path(tmp) / "demo.sqlite3"

        def command(op, profile, **args):
            result = invoke(db, op, profile, **args)
            if result["exit"]:
                raise RuntimeError(result)
            return result["out"]

        def show(label, profile, sources, expected):
            out = command("respond", profile, **facts)
            if out["trace"]["sources"] != sources or out["text"] != expected:
                raise RuntimeError(f"{label} did not match the expected response")
            print(f"\n{label} [{profile}, fresh process]\n{out['text']}\nSources: {sources}")

        def write(op, profile, key, value=None):
            out = command(op, profile, key=key, **({"value": value} if value else {}))
            print(f"{op} {profile} {key} {value or ''} -> {out['status']}")
            return out.get("source_id")

        iris_detail = write("remember", "iris", "detail", "brief")
        moss_layout = write("remember", "moss", "layout", "prose")
        moss_detail = write("remember", "moss", "detail", "standard")
        moss = {"layout": moss_layout, "detail": moss_detail}
        paragraph = "Done: Atlas parser landed. Next: Replay the fixture."
        full = paragraph + " Note: Two checks passed."
        bullets = "- Done: Atlas parser landed.\n- Next: Replay the fixture."
        first = write("remember", "iris", "layout", "bullets")
        show("Saved preference recalled", "iris", {"layout": first, "detail": iris_detail}, bullets)
        show("Independent profile", "moss", moss, full)
        replacement = write("correct", "iris", "layout", "prose")
        show("Correction recalled", "iris", {"layout": replacement, "detail": iris_detail}, paragraph)
        show("Other profile after correction", "moss", moss, full)
        write("forget", "iris", "layout")
        if command("inspect", "iris", key="layout") != {"status": "absent", "record": None}:
            raise RuntimeError("forgotten preference remains active")
        show("Default restored", "iris", {"layout": None, "detail": iris_detail}, paragraph)
        show("Other profile after forget", "moss", moss, full)
        print("\nPASS")


if __name__ == "__main__":
    main()
