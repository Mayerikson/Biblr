from vbp.research_store import ResearchStore
from vbp.state import State
from test_research_store import make_bundle


def test_fts5_search_matches_locator_value(tmp_path):
    store = ResearchStore(State(tmp_path / "retrieval-v2.sqlite3"))
    sources, evidences, claims, citations = make_bundle()

    updated_evidences = []
    for item in evidences:
        evidence = dict(item)
        evidence["locator"] = dict(item["locator"])
        updated_evidences.append(evidence)

    target = updated_evidences[0]
    target["locator"]["value"] = "Conservation"
    store.save_bundle(sources, updated_evidences, claims, citations)

    results = store.search("Conservation", match="any")
    assert any(result["evidence_id"] == target["evidence_id"] for result in results)


def test_fts5_search_still_matches_excerpt(tmp_path):
    store = ResearchStore(State(tmp_path / "retrieval-v2-excerpt.sqlite3"))
    store.save_bundle(*make_bundle())
    assert store.search("preservação histórica", match="any")
