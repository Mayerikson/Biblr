import hashlib

import pytest

from vbp.knowledge_builder import KnowledgeBuilder
from vbp.research_cli import build, review_queue, search, status
from vbp.research_store import ResearchStore
from vbp.state import State
from vbp.source_review import record_source_review
from vbp.claim_review import record_claim_review
from test_research_store import make_bundle


class FakeLLM:
    def __init__(self, responses):
        self.responses = list(responses)

    def json(self, prompt, **kwargs):
        return self.responses.pop(0)


def make_store(tmp_path):
    store = ResearchStore(State(tmp_path / "research-cli.sqlite3"))
    sources, evidences, claims, citations = make_bundle()
    sources[0]["content_sha256"] = hashlib.sha256(
        b"Conteudo documental de teste."
    ).hexdigest()
    claims[0]["editorial_profile_id"] = "biblr-biblical"
    store.save_bundle(sources, evidences, claims, citations)
    return store


def test_status_reports_store_counts_before_and_after_knowledge_schema(tmp_path):
    store = make_store(tmp_path)
    initial = status(store)
    assert initial["sources"] == 1
    assert initial["evidences"] >= 1
    assert initial["assessments"] == 0

    KnowledgeBuilder(store, FakeLLM([]))
    assert status(store)["assessments"] == 0


def test_search_delegates_to_fts_store(tmp_path):
    store = make_store(tmp_path)
    results = search(store, "preservação histórica", limit=5)
    assert isinstance(results, list)
    assert len(results) <= 5


def test_build_uses_existing_knowledge_builder_and_persists_records(tmp_path):
    store = make_store(tmp_path)
    evidence = store.search("preservação histórica", limit=1)[0]
    llm = FakeLLM([
        {"claims": [{
            "text": "Afirmação sustentada pelo trecho documental.",
            "claim_type": "FACT",
            "evidence_ids": [evidence["evidence_id"]],
        }]},
        {
            "support_status": "DIRECT",
            "reasoning": "O trecho declara diretamente a afirmação.",
        },
    ])

    result = build(store, llm, [evidence["evidence_id"]], episode="DSS001")

    assert len(result["claims"]) == 1
    assert len(result["citations"]) == 1
    assert result["assessments"][0]["review_status"] == "PENDING_HUMAN"
    assert status(store)["claims"] == 2
    assert status(store)["assessments"] == 1



def test_review_queue_is_read_only_and_clears_only_after_human_decisions(tmp_path):
    store = make_store(tmp_path)
    pending = review_queue(store)
    assert pending["read_only"] is True
    assert pending["counts"]["sources_pending_or_stale"] == 1
    assert pending["counts"]["claims_pending_or_stale"] >= 1
    assert pending["source_review_queue"][0]["evidence_samples"]
    assert pending["claim_review_queue"][0]["supporting_records"]

    source_id = pending["source_review_queue"][0]["source_id"]
    claim_id = pending["claim_review_queue"][0]["claim_id"]
    record_source_review(
        store, source_id, reviewer="human-reviewer",
        decision="VERIFIED", rationale="Identidade, autoria e hash conferidos.",
    )
    record_claim_review(
        store, claim_id, reviewer="human-reviewer",
        decision="APPROVED", rationale="Afirmação confrontada com a evidência original.",
    )

    cleared = review_queue(store)
    assert cleared["counts"]["sources_pending_or_stale"] == 0
    assert cleared["counts"]["claims_pending_or_stale"] == 0


def test_review_queue_validates_profile_and_limit(tmp_path):
    store = make_store(tmp_path)
    with pytest.raises(ValueError, match="limit"):
        review_queue(store, limit=0)
    with pytest.raises(ValueError, match="editorial_profile_id"):
        review_queue(store, editorial_profile_id="")



def test_review_queue_surfaces_stale_source_and_claim_reviews(tmp_path):
    import json

    store = make_store(tmp_path)
    pending = review_queue(store)
    source_id = pending["source_review_queue"][0]["source_id"]
    claim_id = pending["claim_review_queue"][0]["claim_id"]
    record_source_review(
        store, source_id, reviewer="reviewer",
        decision="VERIFIED", rationale="Original source content inspected.",
    )
    record_claim_review(
        store, claim_id, reviewer="reviewer",
        decision="APPROVED", rationale="Claim and supporting record inspected.",
    )

    with store.state.conn() as conn:
        row = conn.execute(
            "SELECT record_json FROM research_sources WHERE source_id = ?",
            (source_id,),
        ).fetchone()
        source = json.loads(row["record_json"])
        source["content_sha256"] = "a" * 64
        conn.execute(
            "UPDATE research_sources SET record_json = ? WHERE source_id = ?",
            (json.dumps(source), source_id),
        )

    stale = review_queue(store)
    assert stale["source_review_queue"][0]["review_status"] == "STALE_REVIEW"
    assert stale["claim_review_queue"][0]["review_status"] == "STALE_REVIEW"
    assert stale["source_review_queue"][0]["latest_review"]["reviewed_decision"] == "VERIFIED"
    assert stale["claim_review_queue"][0]["latest_review"]["reviewed_decision"] == "APPROVED"


def test_review_queue_limit_is_applied_after_pending_filtering(tmp_path):
    store = make_store(tmp_path)
    pending = review_queue(store)
    source_id = pending["source_review_queue"][0]["source_id"]
    record_source_review(
        store, source_id, reviewer="reviewer",
        decision="VERIFIED", rationale="Source checked and approved.",
    )
    result = review_queue(store, limit=1)
    assert result["counts"]["sources_pending_or_stale"] == 0
    assert result["counts"]["claims_pending_or_stale"] == 1
    with pytest.raises(ValueError, match="limit"):
        review_queue(store, limit=101)


def test_review_queue_never_mixes_editorial_profile_scopes(tmp_path):
    import copy

    store = make_store(tmp_path)
    sources, evidences, claims, citations = make_bundle()
    history_source = copy.deepcopy(sources[0])
    history_evidence = copy.deepcopy(evidences[0])
    history_claim = copy.deepcopy(claims[0])
    history_citation = copy.deepcopy(citations[0])

    history_source.update({
        "source_id": "src-history-001",
        "editorial_profile_id": "biblr-history",
        "title": "Documento histórico de teste",
    })
    history_evidence.update({
        "evidence_id": "ev-history-001",
        "source_id": "src-history-001",
    })
    history_claim.update({
        "claim_id": "claim-history-001",
        "editorial_profile_id": "biblr-history",
        "text": "Afirmação exclusiva do perfil histórico.",
    })
    history_citation.update({
        "citation_id": "citation-history-001",
        "claim_id": "claim-history-001",
        "evidence_id": "ev-history-001",
        "source_id": "src-history-001",
    })
    store.save_bundle(
        [history_source], [history_evidence], [history_claim], [history_citation]
    )

    biblical = review_queue(store, editorial_profile_id="biblr-biblical")
    history = review_queue(store, editorial_profile_id="biblr-history")

    assert [item["source_id"] for item in biblical["source_review_queue"]] == ["src-test-001"]
    assert [item["claim_id"] for item in biblical["claim_review_queue"]] == ["claim-test-001"]
    assert [item["source_id"] for item in history["source_review_queue"]] == ["src-history-001"]
    assert [item["claim_id"] for item in history["claim_review_queue"]] == ["claim-history-001"]


def test_review_queue_keeps_legacy_claims_in_default_biblical_profile(tmp_path):
    import json

    store = make_store(tmp_path)
    with store.state.conn() as conn:
        row = conn.execute(
            "SELECT record_json FROM research_claims WHERE claim_id = ?",
            ("claim-test-001",),
        ).fetchone()
        legacy = json.loads(row["record_json"])
        legacy.pop("editorial_profile_id", None)
        conn.execute(
            "UPDATE research_claims SET record_json = ? WHERE claim_id = ?",
            (json.dumps(legacy), "claim-test-001"),
        )

    biblical = review_queue(store, editorial_profile_id="biblr-biblical")
    history = review_queue(store, editorial_profile_id="biblr-history")
    assert [item["claim_id"] for item in biblical["claim_review_queue"]] == ["claim-test-001"]
    assert history["claim_review_queue"] == []


def test_review_queue_hides_cross_profile_supporting_evidence(tmp_path):
    import copy
    import json

    store = make_store(tmp_path)
    sources, evidences, claims, citations = make_bundle()
    history_source = copy.deepcopy(sources[0])
    history_source.update({
        "source_id": "src-history-review-001",
        "editorial_profile_id": "biblr-history",
        "title": "Fonte exclusiva de History",
    })
    history_evidence = copy.deepcopy(evidences[0])
    history_evidence.update({
        "evidence_id": "ev-history-review-001",
        "source_id": "src-history-review-001",
        "excerpt": "Evidência exclusiva do perfil histórico.",
    })
    history_evidence["excerpt_sha256"] = hashlib.sha256(
        history_evidence["excerpt"].encode("utf-8")
    ).hexdigest()
    store.save_bundle([history_source], [history_evidence], [], [])

    with store.state.conn() as conn:
        citation = conn.execute(
            "SELECT record_json FROM research_citations WHERE citation_id = ?",
            ("citation-test-001",),
        ).fetchone()
        record = json.loads(citation["record_json"])
        record.update({
            "source_id": "src-history-review-001",
            "evidence_id": "ev-history-review-001",
        })
        conn.execute(
            "UPDATE research_citations SET source_id = ?, evidence_id = ?, record_json = ? WHERE citation_id = ?",
            ("src-history-review-001", "ev-history-review-001", json.dumps(record), "citation-test-001"),
        )

    queue = review_queue(store, editorial_profile_id="biblr-biblical")
    claim = next(item for item in queue["claim_review_queue"] if item["claim_id"] == "claim-test-001")
    assert claim["supporting_records"] == []

def test_ingest_url_captures_curated_source_without_llm_and_is_idempotent(tmp_path):
    from vbp.research_cli import ingest_url
    from vbp.research_discovery import FetchResult

    class FakeFetcher:
        def __init__(self):
            self.calls = []

        def fetch(self, url):
            self.calls.append(url)
            return FetchResult(
                url="https://archive.example.org/records",
                content_type="text/html",
                data=(
                    b"<html><body><h1>Archive records</h1>"
                    b"<p>The archive preserves manuscript records and their provenance.</p>"
                    b"</body></html>"
                ),
            )

    store = make_store(tmp_path)
    fetcher = FakeFetcher()
    first = ingest_url(
        store,
        "https://archive.example.org/records",
        "Archive records",
        organization="Example Archive",
        fetcher=fetcher,
    )
    second = ingest_url(
        store,
        "https://archive.example.org/records",
        "Archive records",
        organization="Example Archive",
        fetcher=fetcher,
    )

    assert first["status"] == "PASS"
    assert first["verification_status"] == "UNVERIFIED"
    assert first["human_review_required"] is True
    assert first["llm_calls"] == 0
    assert first["canonical_url"] == "https://archive.example.org/records"
    assert len(first["content_sha256"]) == 64
    assert first["evidence_count"] >= 1
    assert first["already_ingested"] is False
    assert second["source_id"] == first["source_id"]
    assert second["evidence_ids"] == first["evidence_ids"]
    assert second["already_ingested"] is True
    assert fetcher.calls == [
        "https://archive.example.org/records",
        "https://archive.example.org/records",
    ]
    source = store.get_source(first["source_id"])
    assert source["verification_status"] == "UNVERIFIED"
    assert source["organization"] == "Example Archive"
    assert len(store.search(
        "manuscript provenance", editorial_profile_id="biblr-biblical"
    )) >= 1


def test_research_ingest_url_cli_requires_explicit_network_confirmation(tmp_path, monkeypatch):
    from vbp import cli

    store = make_store(tmp_path)
    captured = []
    monkeypatch.setattr(cli, "load_config", lambda path=None: {})
    monkeypatch.setattr(cli, "_state", lambda cfg: store.state)
    monkeypatch.setattr(cli, "_print", captured.append)

    with pytest.raises(ValueError, match="--confirm-network"):
        cli.main([
            "research", "ingest-url",
            "--url", "https://archive.example.org/records",
            "--title", "Archive records",
        ])

    called = []

    def fake_ingest_url(store_arg, url, title, **kwargs):
        called.append((url, title, kwargs))
        return {"status": "PASS", "llm_calls": 0, "verification_status": "UNVERIFIED"}

    monkeypatch.setattr(cli.research_cli, "ingest_url", fake_ingest_url)
    rc = cli.main([
        "research", "ingest-url",
        "--url", "https://archive.example.org/records",
        "--title", "Archive records",
        "--profile", "biblr-biblical",
        "--organization", "Example Archive",
        "--confirm-network",
    ])

    assert rc == 0
    assert len(called) == 1
    assert called[0][0:2] == (
        "https://archive.example.org/records", "Archive records"
    )
    assert called[0][2]["organization"] == "Example Archive"
    assert captured[-1]["verification_status"] == "UNVERIFIED"

def test_ingest_manifest_captures_curated_sources_and_isolates_partial_failures(tmp_path):
    import json

    from vbp.research_cli import ingest_manifest
    from vbp.research_discovery import FetchResult

    class FakeFetcher:
        def __init__(self):
            self.calls = []

        def fetch(self, url):
            self.calls.append(url)
            if url.endswith("/unavailable"):
                raise OSError("simulated upstream failure")
            return FetchResult(
                url=url,
                content_type="text/html",
                data=(
                    b"<html><body><h1>Primary records</h1>"
                    b"<p>The archive preserves primary manuscript records and provenance.</p>"
                    b"</body></html>"
                ),
            )

    manifest = {
        "schema_version": 1,
        "editorial_profile_id": "biblr-biblical",
        "sources": [
            {
                "source_key": "DSS-SRC-001",
                "url": "https://archive.example.org/records",
                "title": "Archive records",
                "organization": "Example Archive",
            },
            {
                "source_key": "DSS-SRC-002",
                "url": "https://archive.example.org/unavailable",
                "title": "Unavailable source",
            },
        ],
    }
    manifest_path = tmp_path / "sources.json"
    manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
    store = make_store(tmp_path)
    fetcher = FakeFetcher()

    result = ingest_manifest(store, manifest_path, fetcher=fetcher)

    assert result["status"] == "PARTIAL"
    assert result["sources_attempted"] == 2
    assert result["sources_ingested"] == 1
    assert result["sources_failed"] == 1
    assert result["llm_calls"] == 0
    assert result["human_review_required"] is True
    assert len(result["manifest_sha256"]) == 64
    assert result["results"][0]["source_key"] == "DSS-SRC-001"
    assert result["results"][0]["verification_status"] == "UNVERIFIED"
    assert result["failures"][0]["source_key"] == "DSS-SRC-002"
    assert result["failures"][0]["error_type"] == "OSError"
    assert result["failures"][0]["reason"] == "simulated upstream failure"
    assert result["failures"][0]["stage"] == "fetch_or_ingest"
    assert fetcher.calls == [
        "https://archive.example.org/records",
        "https://archive.example.org/unavailable",
    ]


def test_ingest_manifest_validates_all_entries_before_network_access(tmp_path):
    import json

    from vbp.research_cli import ingest_manifest

    class NeverFetch:
        def __init__(self):
            self.calls = []

        def fetch(self, url):
            self.calls.append(url)
            raise AssertionError("network must not start for invalid manifest")

    manifest = {
        "schema_version": 1,
        "editorial_profile_id": "biblr-biblical",
        "sources": [
            {
                "source_key": "DSS-SRC-001",
                "url": "https://archive.example.org/valid",
                "title": "Valid entry",
            },
            {
                "source_key": "DSS-SRC-002",
                "url": "file:///etc/passwd",
                "title": "Invalid scheme",
            },
        ],
    }
    manifest_path = tmp_path / "invalid-sources.json"
    manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
    fetcher = NeverFetch()

    with pytest.raises(ValueError, match=r"HTTP\(S\)"):
        ingest_manifest(make_store(tmp_path), manifest_path, fetcher=fetcher)

    assert fetcher.calls == []


def test_ingest_manifest_rejects_duplicate_keys_and_unknown_fields(tmp_path):
    import json

    from vbp.research_cli import ingest_manifest

    base = {
        "schema_version": 1,
        "editorial_profile_id": "biblr-biblical",
        "sources": [
            {
                "source_key": "DSS-SRC-001",
                "url": "https://archive.example.org/one",
                "title": "One",
            },
            {
                "source_key": "DSS-SRC-001",
                "url": "https://archive.example.org/two",
                "title": "Two",
            },
        ],
    }
    path = tmp_path / "duplicate.json"
    path.write_text(json.dumps(base), encoding="utf-8")
    with pytest.raises(ValueError, match="duplicada"):
        ingest_manifest(make_store(tmp_path), path)

    base["sources"] = [{
        "source_key": "DSS-SRC-003",
        "url": "https://archive.example.org/three",
        "title": "Three",
        "unexpected": "must reject",
    }]
    path.write_text(json.dumps(base), encoding="utf-8")
    with pytest.raises(ValueError, match="campos não permitidos"):
        ingest_manifest(make_store(tmp_path), path)


def test_research_ingest_manifest_cli_requires_explicit_network_confirmation(tmp_path, monkeypatch):
    from vbp import cli

    store = make_store(tmp_path)
    captured = []
    monkeypatch.setattr(cli, "load_config", lambda path=None: {})
    monkeypatch.setattr(cli, "_state", lambda cfg: store.state)
    monkeypatch.setattr(cli, "_print", captured.append)

    with pytest.raises(ValueError, match="--confirm-network"):
        cli.main([
            "research", "ingest-manifest",
            "--file", str(tmp_path / "sources.json"),
        ])

    calls = []

    def fake_ingest_manifest(store_arg, manifest_path):
        calls.append(manifest_path)
        return {"status": "PASS", "sources_ingested": 6, "llm_calls": 0}

    monkeypatch.setattr(cli.research_cli, "ingest_manifest", fake_ingest_manifest)
    rc = cli.main([
        "research", "ingest-manifest",
        "--file", str(tmp_path / "sources.json"),
        "--confirm-network",
    ])

    assert rc == 0
    assert calls == [tmp_path / "sources.json"]
    assert captured[-1]["sources_ingested"] == 6

def test_ingest_manifest_cli_persists_report_without_overwriting_by_default(tmp_path, monkeypatch):
    import json

    from vbp import cli

    store = make_store(tmp_path)
    manifest = tmp_path / "sources.json"
    manifest.write_text("{}", encoding="utf-8")
    report = tmp_path / "reports" / "capture.json"
    monkeypatch.setattr(cli, "load_config", lambda path=None: {})
    monkeypatch.setattr(cli, "_state", lambda cfg: store.state)
    monkeypatch.setattr(cli, "_print", lambda value: None)
    monkeypatch.setattr(
        cli.research_cli,
        "ingest_manifest",
        lambda store_arg, path_arg: {
            "status": "PASS",
            "manifest_sha256": "a" * 64,
            "sources_ingested": 6,
            "llm_calls": 0,
        },
    )

    args = [
        "research", "ingest-manifest",
        "--file", str(manifest),
        "--confirm-network",
        "--output", str(report),
    ]
    assert cli.main(args) == 0
    saved = json.loads(report.read_text(encoding="utf-8"))
    assert saved["sources_ingested"] == 6
    assert saved["report_path"] == str(report)

    with pytest.raises(ValueError, match="já existe"):
        cli.main(args)

    assert cli.main(args + ["--overwrite"]) == 0

    with pytest.raises(ValueError, match="próprio manifesto"):
        cli.main([
            "research", "ingest-manifest",
            "--file", str(manifest),
            "--confirm-network",
            "--output", str(manifest),
        ])
