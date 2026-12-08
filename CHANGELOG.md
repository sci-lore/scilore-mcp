# Changelog

## 0.1.0 — unreleased

* 20 tools: orientation (`library_overview`, `entity_fields`), read, write (`add_papers`, `create_entity`
  with per-type field validation, `add_benchmark_result`, notes, links), safety (`undo` limited to the
  agent's own batches, two-step `delete_entity`).
* Resources: overview, entity dossier, project dossier. Prompts: ingest_research, weekly_review,
  related_work, paper_card.
* Agent-created items are `proposed` and stay in the Inbox until accepted.
* stdio and streamable-http transports; `python -m scilore_mcp`.
