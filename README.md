# SciLore MCP server

[![PyPI](https://img.shields.io/pypi/v/scilore-mcp)](https://pypi.org/project/scilore-mcp/) [![Python](https://img.shields.io/pypi/pyversions/scilore-mcp)](https://pypi.org/project/scilore-mcp/) [![CI](https://github.com/sci-lore/scilore-mcp/actions/workflows/ci.yml/badge.svg)](https://github.com/sci-lore/scilore-mcp/actions/workflows/ci.yml)

Lets Claude (or any MCP client) work with your **SciLore** research library: add papers after deep research,
file them into projects, record benchmark numbers, write notes and ideas, track conference deadlines.

**Safety model.** Everything an agent creates is `proposed` and waits in your Inbox until you accept it
(web UI or `scilore accept`). Every call is journaled under the agent's name; the agent can undo only its
own batches; deletion needs an explicit confirmation round-trip.

## Tools (20)

| Group | Tools |
|---|---|
| Orientation | `library_overview` (start here), `entity_fields` |
| Read | `search`, `get`, `list_entities`, `list_inbox`, `list_project`, `find_related`, `upcoming_deadlines`, `recent_changes`, `export_bibtex` |
| Write | `add_papers` (arXiv / DOI / URL → metadata + PDF, dedup), `create_entity` (schema-checked fields), `update_entity`, `link`, `add_benchmark_result`, `unlink`, `update_note` |
| Safety | `undo` (own batches only), `delete_entity` (preview → confirm) |

Read tools carry `readOnlyHint`, `delete_entity` carries `destructiveHint`, so clients can auto-approve reads.

## Resources

* `scilore://overview` — counts, projects, Inbox, deadlines (JSON)
* `scilore://entity/{key}` — one entity as Markdown (fields, links, note)
* `scilore://project/{key}/dossier` — a project with every filed item and its note

## Prompts

* `ingest_research(project, topic)` — file deep-research results into a project
* `weekly_review()` — Inbox triage, reading, deadlines, stalled projects
* `related_work(project, max_words)` — draft related work with `\cite{citekey}`
* `paper_card(paper)` — structured summary appended to a paper's note

## Install & connect

```bash
pip install scilore-mcp                        # pulls in the scilore core; or run it without installing: uvx scilore-mcp
scilore-mcp --version
```

For development, install both from checkouts: `pip install -e ../scilore-core -e ".[dev]"`.

**Claude Code**

```bash
claude mcp add scilore -- uvx scilore-mcp --library ~/SciLore --agent claude
```

**Claude Desktop** (`claude_desktop_config.json`)

```json
{
  "mcpServers": {
    "scilore": {
      "command": "uvx",
      "args": ["scilore-mcp", "--library", "/Users/you/SciLore", "--agent", "claude"]
    }
  }
}
```

Options: `--library` (or `SCILORE_LIBRARY`), `--agent` (name in the journal, or `SCILORE_AGENT`),
`--transport stdio|streamable-http`.

To try it without touching your own library: `scilore demo ~/scilore-demo` and point `--library` there.

## Layout

```
src/scilore_mcp/
  app.py        MCPServer instance, instructions, library access
  tools.py      tools
  resources.py  resources
  prompts.py    prompts
  views.py      compact entity views, field validation, Markdown dossiers
  server.py     CLI entry point (scilore-mcp), __main__.py → python -m scilore_mcp
tests/          protocol-level tests (in-memory client) + stdio smoke test, offline demo library
```

## Develop

```bash
pip install -e ".[dev]"
pytest -q && ruff check src tests
```

All business rules live in `scilore` core (`Library`); this package only maps them to MCP.
