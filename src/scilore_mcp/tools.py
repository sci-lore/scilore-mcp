"""MCP tools: small, typed, token-friendly. Reads are annotated read-only; writes are journaled under the agent."""

from __future__ import annotations

from typing import Any

from mcp.types import ToolAnnotations
from scilore import NotFound, add_paper, bibtex
from scilore.models import HAS_SOURCE, LINK_TYPES, TYPE_FIELDS

from .app import agent_name, lib, mcp
from .views import brief, check_fields, fields_doc

READ = ToolAnnotations(readOnlyHint=True, openWorldHint=False)
WRITE = ToolAnnotations(readOnlyHint=False, destructiveHint=False, idempotentHint=False, openWorldHint=False)
WRITE_NET = ToolAnnotations(readOnlyHint=False, destructiveHint=False, openWorldHint=True)
DESTRUCTIVE = ToolAnnotations(readOnlyHint=False, destructiveHint=True, openWorldHint=False)


def _err(e: Exception) -> dict:
    return {"error": f"{e.__class__.__name__}: {e}"}


# ============================== read ==============================

@mcp.tool(annotations=READ)
def library_overview() -> dict:
    """Start here. Library name, counts per type (total / inbox / proposed), projects with their status,
    upcoming deadlines (next 60 days), and the standard fields of every entity type."""
    library = lib()
    return {
        "library": library.settings.name,
        "you_are": agent_name(),
        "counts": library.stats(),
        "projects": [brief(p) for p in library.list("project", limit=200)],
        "upcoming": library.upcoming(60)[:10],
        "entity_fields": {t: [f["key"] for f in fs] for t, fs in TYPE_FIELDS.items()},
        "link_types": LINK_TYPES,
    }


@mcp.tool(annotations=READ)
def entity_fields(type: str) -> list[dict]:
    """Standard fields of one entity type (key, label, kind, allowed options) — use them in `data`."""
    return TYPE_FIELDS.get(type, [])


@mcp.tool(annotations=READ)
def search(query: str, types: list[str] | None = None, limit: int = 15) -> list[dict]:
    """Search titles, authors, abstracts, tags and notes. Optional `types` filter, e.g. ["paper", "idea"]."""
    return [brief(e) for e in lib().search(query, limit=min(limit, 50), types=types)]


@mcp.tool(annotations=READ)
def get(ref: str, include_note: bool = True) -> dict:
    """Full entity by key / id / `doi:...` / `arxiv:...`, with all fields, links and (optionally) its note."""
    library = lib()
    try:
        e = library.get(ref)
    except NotFound as ex:
        return _err(ex)
    out: dict[str, Any] = {**e, "links": library.links(e["id"])}
    if include_note:
        out["note"] = library.read_note(e["id"])
    return out


@mcp.tool(annotations=READ)
def list_entities(type: str | None = None, tag: str | None = None, read_status: str | None = None,
                  proposed_only: bool = False, limit: int = 50) -> list[dict]:
    """List entities, newest first; filter by type, tag, paper read status, or agent-proposed state."""
    rows = lib().list(type, tag=tag, read_status=read_status, review="proposed" if proposed_only else None,
                      limit=min(limit, 500))
    return [brief(e) for e in rows]


@mcp.tool(annotations=READ)
def list_inbox(limit: int = 50) -> list[dict]:
    """Items waiting for the user: new finds not yet filed, and everything agents proposed."""
    return [brief(e) for e in lib().list(inbox=True, limit=min(limit, 500))]


@mcp.tool(annotations=READ)
def list_project(project: str, include_notes: bool = False) -> dict:
    """A project with its fields, note and everything filed into it (`in_project`) or linked to it."""
    library = lib()
    try:
        p = library.get(project)
    except NotFound as ex:
        return _err(ex)
    filed = library.list(project=p["id"], limit=1000)
    filed_ids = {e["id"] for e in filed}
    links = library.links(p["id"])
    linked = [l for l in links["incoming"] + links["outgoing"] if l["entity"]["id"] not in filed_ids]
    items = []
    for e in filed:
        item = brief(e)
        if include_notes:
            item["note"] = library.read_note(e["id"])
        items.append(item)
    return {"project": {**brief(p), **p["data"]}, "note": library.read_note(p["id"]), "items": items,
            "linked": [{"type": l["type"], **l["entity"]} for l in linked]}


@mcp.tool(annotations=READ)
def find_related(ref: str, limit: int = 10) -> dict:
    """What is connected to an entity: direct links, entities sharing neighbours (2 hops), and textually
    similar entities. Use it to suggest links or to gather context before writing."""
    library = lib()
    try:
        e = library.get(ref)
    except NotFound as ex:
        return _err(ex)
    direct = library.links(e["id"])
    neigh = {l["entity"]["id"] for l in direct["outgoing"] + direct["incoming"]}
    shared: dict[str, int] = {}
    for nid in neigh:
        nl = library.links(nid)
        for l in nl["outgoing"] + nl["incoming"]:
            oid = l["entity"]["id"]
            if oid != e["id"] and oid not in neigh:
                shared[oid] = shared.get(oid, 0) + 1
    two_hop = [{**brief(library.get(i)), "shared_neighbours": n}
               for i, n in sorted(shared.items(), key=lambda x: -x[1])[:limit]]
    text = " ".join([e["title"], *e["tags"], str(e["data"].get("question", "")), str(e["data"].get("goal", ""))])
    similar = [brief(x) for x in library.search(text, limit=limit + 1 + len(neigh))
               if x["id"] != e["id"] and x["id"] not in neigh][:limit]
    return {
        "entity": brief(e),
        "linked": [{"link": l["type"], "direction": d, **l["entity"]}
                   for d, ls in (("out", direct["outgoing"]), ("in", direct["incoming"])) for l in ls],
        "two_hops": two_hop,
        "similar_text": similar,
    }


@mcp.tool(annotations=READ)
def upcoming_deadlines(days: int = 90) -> list[dict]:
    """Venue dates (abstract/paper deadlines, notification, camera-ready, event) and project deadlines in the
    next `days`, soonest first. `placeholder: true` marks dates the user has not confirmed."""
    return lib().upcoming(days)


@mcp.tool(annotations=READ)
def recent_changes(limit: int = 20, only_mine: bool = False) -> list[dict]:
    """The change journal, newest first. `batch` ids can be passed to `undo` (only for your own batches)."""
    return lib().changes(min(limit, 200), agent_name() if only_mine else None)


@mcp.tool(annotations=READ)
def export_bibtex(project: str | None = None, tag: str | None = None) -> str:
    """BibTeX for papers (all, of a project, or with a tag). Citekeys are stable — use them as \\cite{key}."""
    return bibtex.export(lib().list("paper", project=project, tag=tag, limit=100_000))


# ============================== write ==============================

@mcp.tool(annotations=WRITE_NET)
def add_papers(refs: list[str], project: str | None = None, source: str | None = None,
               tags: list[str] | None = None, fetch_pdf: bool = True) -> dict:
    """Add papers by arXiv ID/link, DOI or URL: metadata and open-access PDF are fetched, duplicates merged.
    Always set `source` (e.g. "deep research 2026-12-07: RAG distractors") so the user remembers why.
    All papers of one call form one batch; one `undo` reverts them."""
    library = lib()
    results = []
    with library.batch() as batch:
        for ref in refs[:50]:
            try:
                r = add_paper(library, ref, source=source, project=project, tags=tags, fetch_pdf=fetch_pdf)
                results.append({"ref": ref, "created": r.created, **brief(r.entity), "messages": r.messages})
            except (ValueError, LookupError) as ex:
                results.append({"ref": ref, **_err(ex)})
    return {"batch": batch, "results": results,
            "note": "Created items are proposed and wait in the user's Inbox for acceptance."}


@mcp.tool(annotations=WRITE, description=f"""Create a project, idea, venue, dataset, benchmark, code repo or person
(use add_papers for papers). Put type-specific values in `data`; standard fields per type:
{fields_doc()}
Dates are YYYY-MM-DD. Optionally link the new entity to `link_to` with `link_type` (e.g. idea → project
"related", project → venue "target_venue"). Unknown or invalid fields are saved but reported as warnings.""")
def create_entity(type: str, title: str, data: dict | None = None, note: str | None = None,
                  tags: list[str] | None = None, source: str | None = None, link_to: str | None = None,
                  link_type: str = "related") -> dict:
    if type == "paper":
        return {"error": "use add_papers for papers"}
    library = lib()
    warnings = check_fields(type, data)
    try:
        with library.batch() as batch:
            e = library.create(type, title, data=data, tags=tags, source=source if type in HAS_SOURCE else None)
            if note:
                library.write_note(e["id"], note)
            if link_to:
                library.link(e["id"], link_to, link_type)
        out = {"batch": batch, **brief(library.get(e["id"]))}
        if warnings:
            out["warnings"] = warnings
        return out
    except (ValueError, NotFound) as ex:
        return _err(ex)


@mcp.tool(annotations=WRITE)
def update_entity(ref: str, title: str | None = None, data: dict | None = None, tags: list[str] | None = None,
                  read_status: str | None = None) -> dict:
    """Change fields. `data` is merged into existing fields (a key set to null is removed); `tags` replaces
    the tag list. For papers `read_status` is one of to-read / reading / read / cited."""
    library = lib()
    fields = {k: v for k, v in dict(title=title, data=data, tags=tags, read_status=read_status).items() if v is not None}
    try:
        e = library.get(ref)
        warnings = check_fields(e["type"], {k: v for k, v in (data or {}).items() if v is not None})
        out = brief(library.update(e["id"], **fields))
        return {**out, "warnings": warnings} if warnings else out
    except (ValueError, NotFound) as ex:
        return _err(ex)


@mcp.tool(annotations=WRITE)
def link(from_ref: str, to_ref: str, type: str = "related", data: dict | None = None) -> dict:
    """Typed link between two entities. Common: (paper → project, "in_project"), (paper → dataset, "uses"),
    (paper → benchmark/dataset, "introduces"), (code → paper, "implements"), (idea → paper, "inspired_by"),
    (project → venue, "target_venue"), (paper → paper, "improves" / "refutes" / "cites")."""
    try:
        return lib().link(from_ref, to_ref, type, data)
    except (ValueError, NotFound) as ex:
        return _err(ex)


@mcp.tool(annotations=WRITE)
def add_benchmark_result(paper: str, benchmark: str, metric: str, value: float, setting: str | None = None,
                         model: str | None = None) -> dict:
    """Record a reported number: paper × benchmark (or dataset) × metric × value, e.g. nDCG@10 = 0.61.
    Only record numbers you actually read in the paper; mention the table in `setting`."""
    data: dict[str, Any] = {"metric": metric, "value": value}
    if setting:
        data["setting"] = setting
    if model:
        data["model"] = model
    try:
        return lib().link(paper, benchmark, "evaluated_on", data)
    except (ValueError, NotFound) as ex:
        return _err(ex)


@mcp.tool(annotations=WRITE)
def unlink(link_id: int) -> dict:
    """Remove a link by its id (ids are shown by `get`)."""
    return {"removed": lib().unlink(link_id)}


@mcp.tool(annotations=WRITE)
def update_note(ref: str, text: str, mode: str = "append") -> dict:
    """Write the entity's Markdown note. mode="append" (default) adds to the end; "replace" overwrites the user's
    text, so only use it when asked. Reference entities as [[key]]."""
    try:
        return lib().write_note(ref, text, append=(mode != "replace"))
    except NotFound as ex:
        return _err(ex)


@mcp.tool(annotations=WRITE)
def undo(batch: str | None = None) -> dict:
    """Revert one of YOUR batches (default: your latest). You cannot undo the user's own changes."""
    try:
        return {"reverted": len(lib().undo(batch, only_actor=agent_name()))}
    except PermissionError as ex:
        return _err(ex)


@mcp.tool(annotations=DESTRUCTIVE)
def delete_entity(ref: str, confirm: bool = False) -> dict:
    """Delete an entity. First call without `confirm` to preview; then ask the user explicitly; only then call
    again with confirm=true. (Still undoable from the user's journal.)"""
    library = lib()
    try:
        e = library.get(ref)
    except NotFound as ex:
        return _err(ex)
    if not confirm:
        links = library.links(e["id"])
        return {"would_delete": brief(e), "created_by": e["created_by"],
                "links": len(links["outgoing"]) + len(links["incoming"]),
                "next": "ask the user to confirm, then call delete_entity(ref, confirm=true)"}
    library.delete(e["id"])
    return {"deleted": brief(e)}
