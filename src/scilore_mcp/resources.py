"""MCP resources: read-only documents a client can attach to a conversation."""

from __future__ import annotations

import json

from scilore import NotFound

from .app import lib, mcp
from .views import brief, markdown


@mcp.resource("scilore://overview", name="overview", title="Library overview", mime_type="application/json",
              description="Counts, projects, inbox and upcoming deadlines.")
def overview() -> str:
    library = lib()
    return json.dumps({
        "library": library.settings.name,
        "counts": library.stats(),
        "projects": [brief(p) for p in library.list("project", limit=200)],
        "inbox": [brief(e) for e in library.list(inbox=True, limit=100)],
        "upcoming": library.upcoming(90),
    }, ensure_ascii=False, indent=2)


@mcp.resource("scilore://entity/{key}", name="entity", title="Entity dossier", mime_type="text/markdown",
              description="One paper / project / idea / … as Markdown: fields, links and note.")
def entity(key: str) -> str:
    library = lib()
    try:
        e = library.get(key)
    except NotFound:
        return f"Not found: {key}\n"
    return markdown(e, library.links(e["id"]), library.read_note(e["id"]))


@mcp.resource("scilore://project/{key}/dossier", name="project_dossier", title="Project dossier",
              mime_type="text/markdown",
              description="A project with every filed item and its note — context for writing related work.")
def project_dossier(key: str) -> str:
    library = lib()
    try:
        p = library.get(key)
    except NotFound:
        return f"Not found: {key}\n"
    parts = [markdown(p, library.links(p["id"]), library.read_note(p["id"]))]
    for e in library.list(project=p["id"], limit=1000):
        parts.append(markdown(e, library.links(e["id"]), library.read_note(e["id"])).replace("\n# ", "\n## ", 1)
                     .replace("# ", "## ", 1))
    return "\n---\n\n".join(parts)
