from .store import DEFAULTS, OPTIONS, Rejected, lookup, validate_scope


def respond(db, profile, memory, done, next_step, note):
    keys = tuple(OPTIONS)
    validate_scope(profile, keys)
    if memory not in ("on", "off"):
        raise Rejected("invalid")
    facts = (done, next_step, note)
    if any(not fact.strip() or len(fact) > 240 or not fact.isprintable() for fact in facts):
        raise Rejected("invalid")
    rows = lookup(db, profile, keys) if memory == "on" else {}
    values = {key: rows[key]["value"] if key in rows else DEFAULTS[key] for key in keys}
    sources = {key: rows[key]["source_id"] if key in rows else None for key in keys}
    lines = [f"Done: {done}", f"Next: {next_step}"]
    if values["detail"] == "standard":
        lines.append(f"Note: {note}")
    if values["layout"] == "bullets":
        text = "\n".join("- " + line for line in lines)
    else:
        text = " ".join(lines)
    return {"text": text, "trace": {"memory": memory, "sources": sources}}
