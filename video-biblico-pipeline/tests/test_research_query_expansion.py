from vbp.research_query_expansion import query_variants, search_expanded

class FakeStore:
    def __init__(self): self.calls = []
    def search(self, query, *, limit=10, source_id=None, match="all"):
        self.calls.append((query, limit, source_id, match))
        data = {
            "conservation": [{"evidence_id": "ev-original"}],
            "preservation": [{"evidence_id": "ev-original"}, {"evidence_id": "ev-expanded"}],
        }
        return data.get(query.casefold(), [])[:limit]

def test_variants_are_curated_and_deterministic():
    assert query_variants("conservation") == ["preservation"]
    assert query_variants("Qumran") == []
    assert query_variants("Bedouin scrolls") == ["bedouins scrolls", "Bedouin scroll"]

def test_original_results_are_prioritized_and_deduplicated():
    store = FakeStore()
    rows = search_expanded(store, "conservation", limit=5, match="any")
    assert [row["evidence_id"] for row in rows] == ["ev-original", "ev-expanded"]
    assert [call[0] for call in store.calls] == ["conservation", "preservation"]

def test_limit_and_source_filter_are_preserved():
    store = FakeStore()
    rows = search_expanded(store, "conservation", limit=1, source_id="src-1", match="any")
    assert [row["evidence_id"] for row in rows] == ["ev-original"]
    assert store.calls[0][1:] == (1, "src-1", "any")
