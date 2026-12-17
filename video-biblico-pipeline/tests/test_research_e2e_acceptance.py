from vbp.research_cli import review_queue, run_research, status
from vbp.research_discovery import FetchResult, SearchHit
from vbp.research_store import ResearchStore
from vbp.state import State


class FakeSearch:
    def __init__(self, hits):
        self.hits = hits
        self.queries = []

    def search(self, query, *, limit=5):
        self.queries.append(query)
        return self.hits[:limit]


class FakeFetcher:
    def __init__(self):
        self.urls = []

    def fetch(self, url):
        self.urls.append(url)
        body = (
            b"<html><body><h1>Archive catalogue</h1>"
            b"<p>Manuscript preservation requires careful archival "
            b"documentation and cataloguing.</p>"
            b"</body></html>"
        )
        return FetchResult(url, "text/html", body)


class PipelineFakeLLM:
    def __init__(self, store):
        self.store = store
        self.stages = []

    def json(self, prompt, **kwargs):
        stage = kwargs.get("stage")
        self.stages.append(stage)
        if stage == "RESEARCH_PLAN":
            return {
                "questions": ["What does the archive document?"],
                "queries": ["manuscript preservation archive records"],
            }
        if stage == "KNOWLEDGE_EXTRACT":
            evidence = self.store.search(
                "manuscript preservation",
                limit=1,
                editorial_profile_id="biblr-biblical",
            )[0]
            return {"claims": [{
                "text": "Manuscript preservation requires archival documentation.",
                "claim_type": "FACT",
                "evidence_ids": [evidence["evidence_id"]],
            }]}
        if stage == "KNOWLEDGE_ASSESS":
            return {
                "support_status": "DIRECT",
                "reasoning": "The captured excerpt explicitly states the relationship.",
            }
        raise AssertionError(f"Unexpected LLM stage: {stage}")


def make_store(tmp_path):
    return ResearchStore(State(tmp_path / "research-e2e.sqlite3"))


def test_research_pipeline_end_to_end_keeps_human_release_gate(tmp_path):
    store = make_store(tmp_path)
    llm = PipelineFakeLLM(store)
    search = FakeSearch([
        SearchHit(
            "https://archive.example.org/catalogue",
            "Archive catalogue",
            "Manuscript preservation records",
        )
    ])
    fetcher = FakeFetcher()

    result = run_research(
        store,
        llm,
        "manuscript preservation",
        editorial_profile_id="biblr-biblical",
        max_queries=1,
        results_per_query=1,
        max_sources=1,
        max_evidence_to_build=1,
        search_provider=search,
        fetcher=fetcher,
        episode="E2E001",
    )

    assert result["status"] == "PASS"
    assert result["execution_status"] == "PASS"
    assert result["editorial_release_status"] == "BLOCKED_PENDING_HUMAN_REVIEW"
    assert result["release_eligible"] is False
    assert result["pending_human_review"] is True
    assert result["sources_remain_unverified"] is True
    assert result["knowledge"]["claims_created_or_reused"] == 1
    assert result["knowledge"]["citations_created_or_reused"] == 1
    assert result["knowledge"]["direct_assessments"] == 1
    assert llm.stages == ["RESEARCH_PLAN", "KNOWLEDGE_EXTRACT", "KNOWLEDGE_ASSESS"]
    assert len(search.queries) == len(fetcher.urls) == 1

    counts = status(store)
    assert counts["sources"] == 1
    assert counts["evidences"] == 1
    assert counts["claims"] == 1
    assert counts["citations"] == 1
    assert counts["assessments"] == 1

    with store.state.conn() as conn:
        citation = conn.execute(
            """
            SELECT citation.citation_id, citation.source_id,
                   evidence.evidence_id, evidence.locator_type,
                   evidence.locator_value, evidence.excerpt_sha256,
                   source.verification_status
            FROM research_citations AS citation
            JOIN research_evidences AS evidence
              ON evidence.evidence_id = citation.evidence_id
             AND evidence.source_id = citation.source_id
            JOIN research_sources AS source
              ON source.source_id = citation.source_id
            """
        ).fetchone()

    assert citation is not None
    assert citation["locator_type"] in {"PAGE", "SECTION", "PARAGRAPH"}
    assert citation["locator_value"]
    assert len(citation["excerpt_sha256"]) == 64
    assert citation["verification_status"] == "UNVERIFIED"

    packet = review_queue(store, editorial_profile_id="biblr-biblical")
    assert packet["read_only"] is True
    assert packet["counts"]["sources_pending_or_stale"] == 1
    assert packet["counts"]["claims_pending_or_stale"] == 1
    assert packet["source_review_queue"][0]["source_id"] == citation["source_id"]
    assert packet["claim_review_queue"][0]["supporting_records"]


def test_research_pipeline_without_evidence_never_builds_or_releases(tmp_path):
    store = make_store(tmp_path)
    llm = PipelineFakeLLM(store)
    search = FakeSearch([])
    fetcher = FakeFetcher()

    result = run_research(
        store,
        llm,
        "manuscript preservation",
        editorial_profile_id="biblr-biblical",
        max_queries=1,
        results_per_query=1,
        max_sources=1,
        search_provider=search,
        fetcher=fetcher,
    )

    assert result["status"] == "BLOCKED"
    assert result["execution_status"] == "BLOCKED"
    assert result["editorial_release_status"] == "BLOCKED_NO_EVIDENCE"
    assert result["release_eligible"] is False
    assert result["knowledge"] is None
    assert llm.stages == ["RESEARCH_PLAN"]
    assert fetcher.urls == []
    assert store.counts() == {
        "sources": 0,
        "evidences": 0,
        "claims": 0,
        "citations": 0,
    }
