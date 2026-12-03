
import hashlib
from datetime import datetime, timezone

import pytest

from vbp.chunking import chunk_document, ChunkingError


def make_source():
    return {
        "schema_version": "biblr.source.v1",
        "source_id": "src-chunk-test",
        "title": "Documento de teste",
        "source_type": "OTHER",
        "accessed_at": datetime.now(timezone.utc).isoformat(),
        "verification_status": "UNVERIFIED",
    }


def test_chunk_document_creates_valid_evidence():
    chunks = chunk_document(
        make_source(),
        "Primeiro parágrafo.\n\nSegundo parágrafo.",
    )

    assert chunks
    assert all(c["source_id"] == "src-chunk-test" for c in chunks)
    assert all(c["locator"]["type"] == "PARAGRAPH" for c in chunks)


def test_chunk_document_is_deterministic():
    source = make_source()
    text = "Primeiro parágrafo.\n\nSegundo parágrafo."

    assert chunk_document(source, text) == chunk_document(source, text)


def test_chunk_document_preserves_content():
    text = "Texto inicial.\n\nTexto final."

    chunks = chunk_document(
        make_source(), text, overlap_chars=0
    )

    combined = "\n".join(c["excerpt"] for c in chunks)

    assert "Texto inicial." in combined
    assert "Texto final." in combined


def test_chunk_document_respects_maximum_size():
    text = "Palavra " * 1000

    chunks = chunk_document(
        make_source(),
        text,
        max_chars=500,
        overlap_chars=50,
    )

    assert all(len(c["excerpt"]) <= 500 for c in chunks)


def test_chunk_document_generates_valid_hashes():
    chunks = chunk_document(
        make_source(), "Conteúdo para verificar integridade."
    )

    for chunk in chunks:
        expected = hashlib.sha256(
            chunk["excerpt"].encode("utf-8")
        ).hexdigest()

        assert chunk["excerpt_sha256"] == expected


def test_chunk_document_generates_unique_ids():
    chunks = chunk_document(
        make_source(),
        "Primeiro parágrafo.\n\nSegundo parágrafo.",
        max_chars=15,
        overlap_chars=2,
    )

    ids = [c["evidence_id"] for c in chunks]

    assert len(ids) == len(set(ids))


def test_chunk_document_rejects_empty_text():
    with pytest.raises(ChunkingError):
        chunk_document(make_source(), "   ")


def test_chunk_document_rejects_invalid_source():
    with pytest.raises(ValueError):
        chunk_document({}, "Texto de teste.")


def test_chunk_document_rejects_invalid_overlap():
    with pytest.raises(ChunkingError):
        chunk_document(
            make_source(),
            "Texto de teste.",
            max_chars=100,
            overlap_chars=100,
        )


def test_chunk_document_rejects_binary_content():
    with pytest.raises(ChunkingError):
        chunk_document(make_source(), "Texto\x00inválido")


def test_chunk_document_supports_unicode():
    chunks = chunk_document(
        make_source(),
        "Bíblia, fé, história e conhecimento.",
    )

    assert "Bíblia" in chunks[0]["excerpt"]

def test_chunk_document_preserves_section_headings():
    text = (
        "# História bíblica\n\n"
        "Primeira seção com conteúdo.\n\n"
        "## Contexto histórico\n\n"
        "Segunda seção com conteúdo."
    )

    chunks = chunk_document(
        make_source(), text, overlap_chars=0
    )

    combined = "\n".join(c["excerpt"] for c in chunks)

    assert "# História bíblica" in combined
    assert "## Contexto histórico" in combined


def test_chunk_document_does_not_lose_words():
    words = [f"palavra{i:04d}" for i in range(300)]
    text = " ".join(words)

    chunks = chunk_document(
        make_source(),
        text,
        max_chars=100,
        overlap_chars=20,
    )

    for word in words:
        assert any(
            word in chunk["excerpt"]
            for chunk in chunks
        ), f"Palavra perdida: {word}"


def test_chunk_document_uses_section_locator_for_markdown():
    text = (
        "# História bíblica\n\n"
        "Primeira seção com conteúdo histórico.\n\n"
        "## Contexto histórico\n\n"
        "Segunda seção com conteúdo relevante."
    )

    chunks = chunk_document(
        make_source(),
        text,
        overlap_chars=0,
    )

    assert any(
        chunk["locator"]["type"] == "SECTION"
        for chunk in chunks
    )

    assert any(
        "História bíblica" in chunk["locator"]["value"]
        or "Contexto histórico" in chunk["locator"]["value"]
        for chunk in chunks
    )


def test_chunk_document_preserves_effective_overlap():
    text = " ".join(f"palavra{i:03d}" for i in range(100))

    chunks = chunk_document(
        make_source(),
        text,
        max_chars=100,
        overlap_chars=20,
    )

    assert len(chunks) > 1

    for previous, current in zip(chunks, chunks[1:]):
        assert set(previous["excerpt"].split()) & set(
            current["excerpt"].split()
        )


def test_chunk_document_handles_long_unbroken_token():
    text = "A" * 500

    chunks = chunk_document(
        make_source(),
        text,
        max_chars=100,
        overlap_chars=20,
    )

    assert chunks
    assert all(len(chunk["excerpt"]) <= 100 for chunk in chunks)


def test_chunk_document_rejects_invalid_max_chars():
    with pytest.raises(ChunkingError):
        chunk_document(
            make_source(),
            "Conteúdo",
            max_chars=True,
        )


def test_chunk_document_keeps_source_identity():
    source = make_source()

    chunks = chunk_document(
        source,
        "Primeiro texto.\n\nSegundo texto.",
    )

    assert all(
        chunk["source_id"] == source["source_id"]
        for chunk in chunks
    )
