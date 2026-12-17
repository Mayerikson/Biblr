
import hashlib

import pytest

from vbp.research_contracts import (
    SOURCE_VERSION,
    EVIDENCE_VERSION,
    CLAIM_VERSION,
    CITATION_VERSION,
    validate_source,
    validate_evidence,
    validate_claim,
    validate_citation,
    validate_references,
)


def fixtures():
    excerpt = "O documento registra o acontecimento em 1988."
    digest = hashlib.sha256(excerpt.encode("utf-8")).hexdigest()

    source = {
        "schema_version": SOURCE_VERSION,
        "source_id": "source-001",
        "title": "Documento histórico",
        "source_type": "OFFICIAL_DOCUMENT",
        "accessed_at": "2026-12-03T10:00:00-03:00",
        "verification_status": "VERIFIED",
        "canonical_url": "https://example.org/documento",
        "content_sha256": "a" * 64,
    }

    evidence = {
        "schema_version": EVIDENCE_VERSION,
        "evidence_id": "evidence-001",
        "source_id": "source-001",
        "locator": {"type": "PAGE", "value": "12"},
        "excerpt": excerpt,
        "excerpt_sha256": digest,
    }

    claim = {
        "schema_version": CLAIM_VERSION,
        "claim_id": "claim-001",
        "text": "O acontecimento ocorreu em 1988.",
        "claim_type": "FACT",
    }

    citation = {
        "schema_version": CITATION_VERSION,
        "citation_id": "citation-001",
        "claim_id": "claim-001",
        "evidence_id": "evidence-001",
        "source_id": "source-001",
    }

    return source, evidence, claim, citation


def test_valid_source():
    source, _, _, _ = fixtures()
    validate_source(source)


@pytest.mark.parametrize("published_at", ["2026", "2026-04"])
def test_source_accepts_iso8601_reduced_precision_publication_date(published_at):
    source, _, _, _ = fixtures()
    source["published_at"] = published_at
    validate_source(source)


@pytest.mark.parametrize("published_at", ["2026-13", "0000", "2026-00", "2026-04-31"])
def test_source_rejects_invalid_reduced_precision_publication_date(published_at):
    source, _, _, _ = fixtures()
    source["published_at"] = published_at
    with pytest.raises(ValueError, match="ISO-8601"):
        validate_source(source)


def test_source_rejects_invalid_version():
    source, _, _, _ = fixtures()
    source["schema_version"] = "biblr.source.v2"

    with pytest.raises(ValueError, match="versão"):
        validate_source(source)


def test_source_rejects_invalid_url():
    source, _, _, _ = fixtures()
    source["canonical_url"] = "javascript:alert(1)"

    with pytest.raises(ValueError, match="HTTP"):
        validate_source(source)


def test_source_rejects_invalid_verification_status():
    source, _, _, _ = fixtures()
    source["verification_status"] = "APPROVED"

    with pytest.raises(ValueError, match="verification_status"):
        validate_source(source)


def test_valid_evidence():
    _, evidence, _, _ = fixtures()
    validate_evidence(evidence)


def test_evidence_rejects_modified_excerpt():
    _, evidence, _, _ = fixtures()
    evidence["excerpt"] = "Texto alterado."

    with pytest.raises(ValueError, match="hash"):
        validate_evidence(evidence)


def test_evidence_rejects_invalid_locator():
    _, evidence, _, _ = fixtures()
    evidence["locator"] = {"type": "UNKNOWN", "value": "12"}

    with pytest.raises(ValueError, match="locator"):
        validate_evidence(evidence)


def test_valid_claim():
    _, _, claim, _ = fixtures()
    validate_claim(claim)


def test_claim_rejects_invalid_type():
    _, _, claim, _ = fixtures()
    claim["claim_type"] = "GUARANTEED_FACT"

    with pytest.raises(ValueError, match="claim_type"):
        validate_claim(claim)


def test_valid_citation():
    _, _, _, citation = fixtures()
    validate_citation(citation)


def test_valid_cross_references():
    source, evidence, claim, citation = fixtures()

    validate_references(
        [source], [evidence], [claim], [citation]
    )


def test_rejects_missing_source_reference():
    source, evidence, claim, citation = fixtures()
    evidence["source_id"] = "source-missing"

    with pytest.raises(ValueError, match="fonte inexistente"):
        validate_references(
            [source], [evidence], [claim], [citation]
        )


def test_rejects_missing_claim_reference():
    source, evidence, claim, citation = fixtures()
    citation["claim_id"] = "claim-missing"

    with pytest.raises(ValueError, match="afirmação inexistente"):
        validate_references(
            [source], [evidence], [claim], [citation]
        )


def test_rejects_citation_source_mismatch():
    source, evidence, claim, citation = fixtures()

    other_source = {
        **source,
        "source_id": "source-002",
    }
    citation["source_id"] = "source-002"

    with pytest.raises(ValueError, match="diverge"):
        validate_references(
            [source, other_source],
            [evidence],
            [claim],
            [citation],
        )


def test_rejects_duplicate_source_ids():
    source, evidence, claim, citation = fixtures()

    with pytest.raises(ValueError, match="duplicado"):
        validate_references(
            [source, source],
            [evidence],
            [claim],
            [citation],
        )


def test_rejects_duplicate_citation_ids():
    source, evidence, claim, citation = fixtures()

    with pytest.raises(ValueError, match="duplicado"):
        validate_references(
            [source],
            [evidence],
            [claim],
            [citation, citation],
        )
