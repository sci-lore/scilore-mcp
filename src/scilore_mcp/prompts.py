"""MCP prompts: ready-made workflows the user can pick in their client (e.g. the "/" menu in Claude)."""

from __future__ import annotations

from .app import mcp


@mcp.prompt(name="ingest_research", title="File research results into SciLore")
def ingest_research(project: str, topic: str = "") -> str:
    """After a deep-research session: add the papers found, file them into a project, connect and annotate."""
    return f"""Take the papers, datasets, benchmarks and repositories we found{f' about "{topic}"' if topic else ''}
in this conversation and file them into my SciLore library, project `{project}`.

1. Call `library_overview`; if the project `{project}` does not exist, propose creating it and wait.
2. `search` for each item first. Add papers in ONE `add_papers` call with project="{project}" and a
   `source` like "deep research <today>{f': {topic}' if topic else ''}".
3. Create missing datasets / benchmarks / code repos with `create_entity` (fill their standard fields)
   and connect them: `introduces`, `uses`, `implements`, and `add_benchmark_result` only for numbers
   that appear in the papers.
4. Append a short note to each new paper (2–4 bullets: contribution, method, why it matters for
   `{project}`), using [[key]] links.
5. If you noticed research ideas, create them as `idea` entities linked to the project.
6. Finish with a table of what you added and remind me that everything is *proposed* and waits in my
   Inbox; tell me the batch id in case I want to undo."""


@mcp.prompt(name="weekly_review", title="Weekly research review")
def weekly_review() -> str:
    """Inbox triage, reading progress, deadlines and stalled projects."""
    return """Run my weekly SciLore review:

1. `library_overview` and `upcoming_deadlines(days=45)` — list deadlines, the closest first, flag those under
   14 days and placeholder dates I still need to confirm.
2. `list_inbox` — group items; for each, suggest a project (by `find_related`) or say it can be dropped.
   Do not file or delete anything yourself; give me a checklist.
3. Papers with read_status "reading" — remind me which are open.
4. Projects whose status is active/writing — one line each: what moved, what is next (from their notes).
5. Ideas at stage "promising" — suggest one concrete next step each.
Keep it under one screen."""


@mcp.prompt(name="related_work", title="Draft a related-work section")
def related_work(project: str, max_words: str = "600") -> str:
    """Draft related work from the papers filed in a project, with \\cite{citekey}."""
    return f"""Read the resource `scilore://project/{project}/dossier` (or call `list_project("{project}",
include_notes=true)`). Draft a related-work section of at most {max_words} words for this project:
group papers by theme, say how each relates to our goal, cite with \\cite{{citekey}} using the exact keys,
and do not cite anything that is not in the library. Afterwards list papers that look missing (search
suggestions), and give the BibTeX via `export_bibtex(project="{project}")`."""


@mcp.prompt(name="paper_card", title="Summarise a paper into its note")
def paper_card(paper: str) -> str:
    """Read one paper's metadata and write a structured note."""
    return f"""Use `get("{paper}")` and, if available, the abstract and TL;DR. Append to its note (mode=append):
## Summary (3 bullets) · ## Method · ## Results (with benchmark numbers → also `add_benchmark_result`)
· ## Relevance to my projects (use `find_related`) · ## Questions. Use [[key]] links to existing entities."""
