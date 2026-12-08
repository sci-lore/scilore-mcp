"""The MCPServer instance and access to the library (shared by tools, resources and prompts)."""

from __future__ import annotations

import os

from mcp.server.mcpserver import MCPServer
from scilore import Library
from scilore.models import ENTITY_TYPES, LINK_TYPES, READ_STATUSES

from . import __version__

INSTRUCTIONS = f"""SciLore is the user's research knowledge base: papers, datasets, benchmarks, code repos, projects,
research ideas, venues (conferences/journals with deadlines) and people, connected by typed links, each with a
Markdown note.

How to work with it:
- Start with `library_overview` to see projects, counts and the fields each entity type has.
- Refer to entities by `key` (citekey like `vaswani2017attention` for papers, slug for others) or `id`.
- `search` before creating anything; `add_papers` de-duplicates by arXiv ID / DOI itself.
- Everything you create is marked `proposed` and waits in the user's Inbox until they accept it. Say so.
- Put things in context: file papers into projects (`link` type `in_project`), record benchmark numbers with
  `add_benchmark_result`, connect ideas with `inspired_by` / `related`, projects to venues with `target_venue`.
- In notes, reference entities as [[key]] — those become graph links. Prefer appending to notes over replacing.
- Mistakes: `recent_changes` then `undo` (you can only undo your own changes).
- Deleting needs explicit user confirmation.

Entity types: {", ".join(ENTITY_TYPES)}. Link types: {", ".join(LINK_TYPES)}.
Paper read statuses: {", ".join(READ_STATUSES)}.
"""

mcp = MCPServer("scilore", title="SciLore", instructions=INSTRUCTIONS, version=__version__)
_lib: Library | None = None


def agent_name() -> str:
    name = os.environ.get("SCILORE_AGENT", "agent:mcp")
    return name if name.startswith("agent") else f"agent:{name}"


def lib() -> Library:
    global _lib
    if _lib is None:
        _lib = Library.open(os.environ.get("SCILORE_LIBRARY"), actor=agent_name())
    return _lib
