import hashlib
import json

from vbp.research_cli import run_research, review_queue, status
from vbp.research_discovery import FetchResult, SearchHit
from vbp.research_store import ResearchStore
from vbp.state import State


def _canonical_text_bytes(raw: bytes) -> bytes:
    """Normalize Windows CRLF checkouts to the manifest's canonical LF bytes."""
    return raw.replace(b"\r\n", b"\n")


def test_research_corpus_hash_normalization_accepts_windows_crlf():
    canonical = b"first line\nsecond line\n"
    windows_checkout = canonical.replace(b"\n", b"\r\n")

    assert _canonical_text_bytes(windows_checkout) == canonical
    assert hashlib.sha256(_canonical_text_bytes(windows_checkout)).hexdigest() == (
        hashlib.sha256(canonical).hexdigest()
    )


class CorpusSearch:
    def __init__(self, documents):
        self.documents = documents
        self.queries = []

    def search(self, query, *, limit=5):
        self.queries.append(query)
        return [
            SearchHit(
                url=item["url"],
                title=item["title"],
                snippet=f"Versioned fixture: {item['document_id']}",
            )
            for item in self.documents[:limit]
        ]


class CorpusFetcher:
    def __init__(self, corpus_root, documents):
        self.corpus_root = corpus_root
        self.documents = {item["url"]: item for item in documents}
        self.urls = []

    def fetch(self, url):
        self.urls.append(url)
        item = self.documents[url]
        data = (self.corpus_root / item["path"]).read_bytes()
        return FetchResult(url, "text/plain", data)


class CorpusFakeLLM:
    def __init__(self, store, profile_id):
        self.store = store
        self.profile_id = profile_id
        self.stages = []

    def json(self, prompt, **kwargs):
        stage = kwargs.get("stage")
        self.stages.append(stage)
        if stage == "RESEARCH_PLAN":
            return {
                "questions": ["What do the archival records document?"],
                "queries": ["archive manuscript preservation records"],
            }
        if stage == "KNOWLEDGE_EXTRACT":
            retrieved = self.store.search(
                "archive",
                limit=10,
                match="any",
                editorial_profile_id=self.profile_id,
            )
            claims = []
            for item in retrieved:
                if item["source_title"] == "Archive catalogue":
                    claim_text = (
                        "The archive catalogue records manuscript preservation "
                        "through controlled storage, periodic inspection, and "
                        "documented conservation actions."
                    )
                elif item["source_title"] == "Conservation survey":
                    claim_text = (
                        "The conservation survey describes environmental "
                        "monitoring and condition reports for manuscripts "
                        "held in the archive."
                    )
                else:
                    raise AssertionError(f"Unexpected corpus source: {item['source_title']}")
                claims.append({
                    "text": claim_text,
                    "claim_type": "FACT",
                    "evidence_ids": [item["evidence_id"]],
                })
            return {"claims": claims}
        if stage == "KNOWLEDGE_ASSESS":
            return {
                "support_status": "DIRECT",
                "reasoning": "The synthetic source excerpt explicitly supports the claim.",
            }
        raise AssertionError(f"Unexpected LLM stage: {stage}")


def test_versioned_research_corpus_runs_end_to_end_without_external_services(tmp_path):
    from vbp.source_review import latest_source_reviews

    corpus_root = (
        __import__("pathlib").Path(__file__).parent
        / "fixtures"
        / "research_corpus"
        / "v1"
    )
    manifest = json.loads((corpus_root / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["schema_version"] == "biblr.research_corpus.v1"

    for document in manifest["documents"]:
        raw = (corpus_root / document["path"]).read_bytes()
        actual_sha256 = hashlib.sha256(_canonical_text_bytes(raw)).hexdigest()
        assert actual_sha256 == document["sha256"], (
            f"Fixture integrity mismatch for {document['path']}: "
            f"expected {document['sha256']}, got {actual_sha256}"
        )

    store = ResearchStore(State(tmp_path / "research-corpus.sqlite3"))
    search = CorpusSearch(manifest["documents"])
    fetcher = CorpusFetcher(corpus_root, manifest["documents"])
    llm = CorpusFakeLLM(store, manifest["editorial_profile_id"])

    result = run_research(
        store,
        llm,
        manifest["topic"],
        editorial_profile_id=manifest["editorial_profile_id"],
        max_queries=1,
        results_per_query=2,
        max_sources=2,
        max_evidence_to_build=10,
        max_claims=10,
        max_assessments=20,
        episode="CORPUS001",
        search_provider=search,
        fetcher=fetcher,
    )

    assert result["status"] == "PASS"
    assert result["execution_status"] == "PASS"
    assert result["editorial_release_status"] == "BLOCKED_PENDING_HUMAN_REVIEW"
    assert result["release_eligible"] is False
    assert result["sources_remain_unverified"] is True
    assert result["knowledge"]["claims_created_or_reused"] == 2
    assert result["knowledge"]["citations_created_or_reused"] == 2
    assert result["knowledge"]["direct_assessments"] == 2
    assert llm.stages == [
        "RESEARCH_PLAN",
        "KNOWLEDGE_EXTRACT",
        "KNOWLEDGE_ASSESS",
        "KNOWLEDGE_ASSESS",
    ]
    assert len(search.queries) == 1
    assert len(fetcher.urls) == 2

    counts = status(store)
    assert counts["sources"] == 2
    assert counts["evidences"] == 2
    assert counts["claims"] == 2
    assert counts["citations"] == 2
    assert counts["assessments"] == 2
    assert counts["sources_without_human_review"] == 2
    assert counts["claims_without_valid_human_review"] == 2

    retrieved = store.search(
        "archive",
        limit=10,
        match="any",
        editorial_profile_id=manifest["editorial_profile_id"],
    )
    assert len(retrieved) == 2
    assert all(item["source_verification_status"] == "UNVERIFIED" for item in retrieved)
    assert all(item["source_review_decision"] == "UNREVIEWED" for item in retrieved)
    assert all(item["locator_type"] == "SECTION" for item in retrieved)
    assert all("section=" in item["locator_value"] for item in retrieved)

    citations = store.list_citations(limit=10)
    citation_links = []
    for citation in citations:
        evidence = store.get_evidence(citation["evidence_id"])
        source = store.get_source(citation["source_id"])
        assert evidence["source_id"] == citation["source_id"]
        assert source["verification_status"] == "UNVERIFIED"
        assert len(evidence["excerpt_sha256"]) == 64
        citation_links.append({
            "citation_id": citation["citation_id"],
            "claim_id": citation["claim_id"],
            "source_id": citation["source_id"],
            "evidence_id": citation["evidence_id"],
            "locator": evidence["locator"],
            "excerpt_sha256": evidence["excerpt_sha256"],
        })

    latest_reviews = latest_source_reviews(
        store, [item["source_id"] for item in retrieved]
    )
    assert latest_reviews == {}

    queue = review_queue(
        store,
        editorial_profile_id=manifest["editorial_profile_id"],
    )
    assert queue["read_only"] is True
    assert queue["counts"]["sources_pending_or_stale"] == 2
    assert queue["counts"]["claims_pending_or_stale"] == 2

    report = {
        "schema_version": "biblr.research_execution_report.v1",
        "corpus_id": manifest["corpus_id"],
        "corpus_version": manifest["schema_version"],
        "execution_status": result["execution_status"],
        "editorial_release_status": result["editorial_release_status"],
        "release_eligible": result["release_eligible"],
        "counts": counts,
        "search_queries": search.queries,
        "fetched_fixture_urls": fetcher.urls,
        "llm_stages": llm.stages,
        "citation_links": citation_links,
        "review_queue_counts": queue["counts"],
        "external_network_calls": 0,
        "real_llm_calls": 0,
    }
    report_path = tmp_path / "research-execution-report.json"
    report_path.write_text(
        json.dumps(report, ensure_ascii=False, sort_keys=True, indent=2),
        encoding="utf-8",
    )
    persisted_report = json.loads(report_path.read_text(encoding="utf-8"))
    assert persisted_report["schema_version"] == "biblr.research_execution_report.v1"
    assert persisted_report["counts"]["citations"] == 2
    assert persisted_report["external_network_calls"] == 0
    assert persisted_report["real_llm_calls"] == 0
