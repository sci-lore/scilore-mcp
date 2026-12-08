"""Compact, token-friendly views of entities for agents."""

from __future__ import annotations

from typing import Any

from scilore.models import TYPE_FIELDS

SUMMARY_FIELDS = {
    "paper": ("year", "venue"),
    "project": ("status", "kind", "goal", "deadline"),
    "idea": ("stage", "effort", "impact"),
    "venue": ("kind", "deadline", "event_start"),
    "dataset": ("languages", "size"),
    "benchmark": ("metrics",),
    "code": ("url", "language"),
    "person": ("role", "affiliation"),
}


def brief(e: dict) -> dict[str, Any]:
    d = e["data"]
    out: dict[str, Any] = {"key": e["key"], "type": e["type"], "title": e["title"]}
    if e["type"] == "paper":
        authors = d.get("authors") or []
        out["authors"] = ", ".join(authors[:3]) + (" et al." if len(authors) > 3 else "")
        out["read_status"] = e.get("read_status")
    for k in SUMMARY_FIELDS.get(e["type"], ()):
        out[k] = d.get(k)
    if e["tags"]:
        out["tags"] = e["tags"]
    if e["review"] == "proposed":
        out["proposed"] = True
    if e["inbox"]:
        out["inbox"] = True
    return {k: v for k, v in out.items() if v not in (None, "", [])}


def check_fields(type: str, data: dict | None) -> list[str]:
    """Warnings for unknown keys, invalid select options and malformed dates (data is still saved)."""
    from datetime import date

    schema = {f["key"]: f for f in TYPE_FIELDS.get(type, [])}
    warnings = []
    for k, v in (data or {}).items():
        f = schema.get(k)
        if f is None:
            warnings.append(f"'{k}' is not a standard {type} field (standard: {', '.join(schema)})")
        elif f["kind"] == "select" and v is not None and v not in f["options"]:
            warnings.append(f"{k}={v!r} not in {f['options']}")
        elif f["kind"] == "date" and v:
            try:
                date.fromisoformat(str(v))
            except ValueError:
                warnings.append(f"{k}={v!r} is not an ISO date (YYYY-MM-DD)")
        elif f["kind"] == "list" and v is not None and not isinstance(v, list):
            warnings.append(f"{k} should be a list")
    return warnings


def fields_doc() -> str:
    lines = []
    for t, fs in TYPE_FIELDS.items():
        parts = []
        for f in fs:
            extra = f"={'|'.join(f['options'])}" if f["options"] else f":{f['kind']}"
            parts.append(f"{f['key']}{extra}")
        lines.append(f"  {t}: {', '.join(parts)}")
    return "\n".join(lines)


def markdown(e: dict, links: dict, note: str) -> str:
    """Human/agent-readable dossier of one entity."""
    d = e["data"]
    proposed = " · **proposed**" if e["review"] == "proposed" else ""
    out = [f"# {e['title']}", "", f"`{e['type']}` · key `{e['key']}`{proposed}"]
    if d.get("authors"):
        out.append("Authors: " + ", ".join(d["authors"]))
    for f in TYPE_FIELDS.get(e["type"], []):
        v = d.get(f["key"])
        if v not in (None, "", []) and f["key"] not in ("authors", "abstract"):
            out.append(f"- {f['label']}: {', '.join(map(str, v)) if isinstance(v, list) else v}")
    if e["identifiers"]:
        out.append("- IDs: " + ", ".join(f"{k}:{v}" for k, v in e["identifiers"].items()))
    if e.get("read_status"):
        out.append(f"- Read status: {e['read_status']}")
    if e.get("source"):
        out.append(f"- Source: {e['source']}")
    if e["tags"]:
        out.append("- Tags: " + " ".join("#" + t for t in e["tags"]))
    if d.get("tldr"):
        out += ["", f"**TL;DR** {d['tldr']}"]
    if d.get("abstract"):
        out += ["", "## Abstract", d["abstract"]]
    rows = [(l, "→") for l in links["outgoing"]] + [(l, "←") for l in links["incoming"]]
    if rows:
        out += ["", "## Links"]
        for l, arrow in rows:
            data = f" ({', '.join(f'{k}={v}' for k, v in l['data'].items())})" if l["data"] else ""
            out.append(f"- {arrow} {l['type']} [[{l['entity']['key']}]] {l['entity']['title']}{data}")
    if note.strip():
        out += ["", "## Note", note.strip()]
    return "\n".join(out) + "\n"
