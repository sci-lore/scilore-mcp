"""End-to-end over the MCP protocol (in-memory transport) against the offline demo library."""


def test_catalogue(client):
    tools = {t.name: t for t in client.tools()}
    assert {"library_overview", "search", "get", "add_papers", "create_entity", "update_entity", "link",
            "add_benchmark_result", "update_note", "find_related", "upcoming_deadlines", "undo",
            "delete_entity", "list_project", "list_inbox", "recent_changes", "export_bibtex"} <= set(tools)
    assert tools["search"].annotations.read_only_hint
    assert tools["delete_entity"].annotations.destructive_hint
    assert "stage=raw|exploring" in tools["create_entity"].description  # field schema is in the description
    assert set(client.prompts()) == {"ingest_research", "weekly_review", "related_work", "paper_card"}


def test_overview_and_reading(client):
    ov = client.call("library_overview")
    assert ov["counts"]["paper"]["total"] == 4 and len(ov["projects"]) == 3
    assert "stage" in ov["entity_fields"]["idea"]
    hits = client.call("search", query="zero-shot retrieval benchmark")
    assert hits[0]["key"] in ("thakur2021beir", "beir")
    proj = client.call("list_project", project="rag-distractors")
    assert {i["key"] for i in proj["items"]} >= {"lewis2020retrieval", "thakur2021beir"}
    assert proj["project"]["status"] == "active"
    rel = client.call("find_related", ref="distractor-aware-reranker")
    assert any(x["key"] == "rag-distractors" for x in rel["linked"])
    assert rel["two_hops"]


def test_create_validate_link_and_note(client, library):
    out = client.call("create_entity", type="idea", title="Cross-lingual distractors",
                      data={"stage": "wild", "effort": "M", "colour": "red"},
                      link_to="ukrainian-retrieval", note="See [[miracl]].")
    assert out["proposed"] and out["inbox"]
    assert any("stage" in w for w in out["warnings"]) and any("colour" in w for w in out["warnings"])
    r = client.call("add_benchmark_result", paper="zhang2022making", benchmark="miracl", metric="nDCG@10",
                    value=0.394, setting="BM25 baseline, Table 3")
    assert r["type"] == "evaluated_on" and r["data"]["value"] == 0.394
    client.call("update_note", ref="zhang2022making", text="Agent: added baseline number.")
    assert "Agent: added baseline" in library.read_note("zhang2022making")
    md = client.read("scilore://entity/cross-lingual-distractors")
    assert md.startswith("# Cross-lingual distractors") and "[[miracl]]" in md
    dossier = client.read("scilore://project/rag-distractors/dossier")
    assert "Retrieval-Augmented Generation" in dossier


def test_deadlines_and_prompts(client):
    dl = client.call("upcoming_deadlines", days=400)
    assert [d["date"] for d in dl] == sorted(d["date"] for d in dl)
    assert any(d["placeholder"] for d in dl)
    text = client.prompt("ingest_research", project="rag-distractors", topic="rerankers")
    assert "add_papers" in text and "rag-distractors" in text


def test_safety_undo_and_delete(client, library):
    # the agent cannot undo the user's batches
    user_batch = [c for c in library.changes(500) if c["actor"] == "user"][0]["batch"]
    assert "error" in client.call("undo", batch=user_batch)
    created = client.call("create_entity", type="venue", title="Some workshop", data={"kind": "workshop"})
    assert client.call("undo")["reverted"] >= 1
    assert "error" in client.call("get", ref=created["key"])
    # delete needs a confirmation round-trip
    preview = client.call("delete_entity", ref="kilt")
    assert "would_delete" in preview and library.get("kilt")
    client.call("delete_entity", ref="kilt", confirm=True)
    assert not library.list("benchmark", tag=None) or all(e["key"] != "kilt" for e in library.list("benchmark"))
