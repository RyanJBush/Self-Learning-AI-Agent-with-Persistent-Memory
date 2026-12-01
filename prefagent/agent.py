from .store import DEFAULTS, OPTIONS, Rejected, lookup, validate_scope


def respond(db, profile, memory, done, next_step, note, project=None):
    keys = tuple(OPTIONS)
    validate_scope(profile, keys, project)
    if memory not in ("on", "off"):
        raise Rejected("invalid")
    facts = (done, next_step, note)
    if any(not fact.strip() or len(fact) > 240 or not fact.isprintable() for fact in facts):
        raise Rejected("invalid")
    rows = lookup(db, profile, keys, project, inherit=project is not None) if memory == "on" else {}
    values = {key: rows[key]["value"] if key in rows else DEFAULTS[key] for key in keys}
    sources = {key: rows[key]["source_id"] if key in rows else None for key in keys}
    lines = [f"Done: {done}", f"Next: {next_step}"]
    if values["detail"] == "standard":
        lines.append(f"Note: {note}")
    if values["layout"] == "bullets":
        text = "\n".join("- " + line for line in lines)
    else:
        text = " ".join(lines)
    trace = {"memory": memory, "sources": sources}
    if project is not None:
        trace["project"] = project
        trace["precedence"] = {key: rows[key]["scope"] if key in rows else "builtin" for key in keys}
    return {"text": text, "trace": trace}
