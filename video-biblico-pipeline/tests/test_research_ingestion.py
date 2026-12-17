
import hashlib

import pytest

from vbp.ingestion import (
    IngestionError,
    ingest_document,
)


def create_file(root, name, content):
    path = root / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(content)
    return path


def test_ingests_txt_successfully(tmp_path):
    content = "História bíblica sobre Davi e Golias."
    create_file(tmp_path, "davi.txt", content.encode("utf-8"))

    result = ingest_document(
        tmp_path,
        "davi.txt",
        accessed_at="2026-12-03T10:00:00-03:00",
    )

    assert result["text"] == content
    assert result["metadata"]["format"] == "TEXT"
    assert result["source"]["verification_status"] == "UNVERIFIED"
    assert result["source"]["content_sha256"] == hashlib.sha256(
        content.encode("utf-8")
    ).hexdigest()


def test_ingests_markdown(tmp_path):
    create_file(
        tmp_path,
        "research.md",
        "# Pesquisa\n\nConteúdo histórico.".encode("utf-8"),
    )

    result = ingest_document(tmp_path, "research.md")

    assert "# Pesquisa" in result["text"]
    assert "Conteúdo histórico." in result["text"]


def test_ingests_html_without_executable_content(tmp_path):
    html = """
    <html>
      <head><title>Documento</title></head>
      <body>
        <h1>História</h1>
        <p>Conteúdo relevante.</p>
        <script>alert('danger')</script>
        <style>body { display: none; }</style>
      </body>
    </html>
    """

    create_file(tmp_path, "document.html", html.encode("utf-8"))

    result = ingest_document(tmp_path, "document.html")

    assert "História" in result["text"]
    assert "Conteúdo relevante." in result["text"]
    assert "alert" not in result["text"]
    assert "display: none" not in result["text"]


def test_extracts_pdf_pages_with_page_markers_and_bounded_page_count(tmp_path, monkeypatch):
    import sys
    import types

    class FakePage:
        def __init__(self, value):
            self.value = value
        def extract_text(self):
            return self.value

    class FakeReader:
        def __init__(self, stream, strict=True):
            self.is_encrypted = False
            self.pages = [FakePage("First page content"), FakePage("Second page content")]

    monkeypatch.setitem(sys.modules, "pypdf", types.SimpleNamespace(PdfReader=FakeReader))
    create_file(tmp_path, "paper.pdf", b"%PDF-1.7\\nfake")
    result = ingest_document(tmp_path, "paper.pdf")
    assert result["metadata"]["format"] == "PDF"
    assert "[[BIBLR_PAGE:1]]" in result["text"]
    assert "[[BIBLR_PAGE:2]]" in result["text"]
    assert result["source"]["verification_status"] == "UNVERIFIED"


def test_rejects_scanned_or_image_only_pdf_without_ocr(tmp_path, monkeypatch):
    import sys
    import types

    class FakePage:
        def extract_text(self):
            return ""
    class FakeReader:
        def __init__(self, stream, strict=True):
            self.is_encrypted = False
            self.pages = [FakePage()]
    monkeypatch.setitem(sys.modules, "pypdf", types.SimpleNamespace(PdfReader=FakeReader))
    create_file(tmp_path, "scan.pdf", b"%PDF-1.7\\nfake")
    with pytest.raises(IngestionError, match="OCR ainda não está disponível"):
        ingest_document(tmp_path, "scan.pdf")


def test_web_pdf_ingestion_keeps_pdf_source_unverified(monkeypatch):
    import sys
    import types
    from vbp.ingestion import ingest_web_document

    class FakePage:
        def extract_text(self):
            return "A manuscript was catalogued in the archive."
    class FakeReader:
        def __init__(self, stream, strict=True):
            self.is_encrypted = False
            self.pages = [FakePage()]
    monkeypatch.setitem(sys.modules, "pypdf", types.SimpleNamespace(PdfReader=FakeReader))
    result = ingest_web_document(
        "https://archive.example.org/catalogue.pdf",
        "Archive Catalogue",
        b"%PDF-1.7\\nfake",
        "application/pdf",
    )
    assert result["metadata"]["format"] == "PDF"
    assert result["source"]["source_type"] == "OTHER"
    assert result["source"]["verification_status"] == "UNVERIFIED"
    assert "[[BIBLR_PAGE:1]]" in result["text"]


def test_pdf_chunks_use_page_locators_even_when_chunk_starts_after_marker():
    from vbp.chunking import chunk_document

    source = {
        "schema_version": "biblr.source.v1",
        "source_id": "src-pdf-test",
        "editorial_profile_id": "biblr-biblical",
        "title": "PDF test",
        "source_type": "OTHER",
        "accessed_at": "2026-12-16T00:00:00+00:00",
        "verification_status": "UNVERIFIED",
    }
    text = "[[BIBLR_PAGE:7]]\\n" + ("A sentence from page seven. " * 12) + "\\n\\n[[BIBLR_PAGE:8]]\\n" + ("A sentence from page eight. " * 12)
    chunks = chunk_document(source, text, max_chars=180, overlap_chars=20)
    assert chunks
    assert all(item["locator"]["type"] == "PAGE" for item in chunks)
    assert any("pages=7-" in item["locator"]["value"] for item in chunks)
    assert any("pages=8-" in item["locator"]["value"] for item in chunks)


def test_real_pypdf_reader_parses_pdf_and_rejects_image_only_document(tmp_path):
    from io import BytesIO
    from pypdf import PdfWriter

    writer = PdfWriter()
    writer.add_blank_page(width=612, height=792)
    output = BytesIO()
    writer.write(output)
    create_file(tmp_path, "blank.pdf", output.getvalue())

    with pytest.raises(IngestionError, match="OCR ainda não está disponível"):
        ingest_document(tmp_path, "blank.pdf")


def test_real_pypdf_reader_rejects_encrypted_pdf(tmp_path):
    from io import BytesIO
    from pypdf import PdfWriter

    writer = PdfWriter()
    writer.add_blank_page(width=612, height=792)
    writer.encrypt("test-password")
    output = BytesIO()
    writer.write(output)
    create_file(tmp_path, "encrypted.pdf", output.getvalue())

    with pytest.raises(IngestionError, match="protegido por senha"):
        ingest_document(tmp_path, "encrypted.pdf")


def test_rejects_unsupported_extension(tmp_path):
    create_file(tmp_path, "document.docx", b"fake document")

    with pytest.raises(IngestionError, match="extensão"):
        ingest_document(tmp_path, "document.docx")


def test_rejects_invalid_pdf_signature(tmp_path):
    create_file(tmp_path, "document.pdf", b"fake pdf")

    with pytest.raises(IngestionError, match="assinatura PDF inválida"):
        ingest_document(tmp_path, "document.pdf")


@pytest.mark.parametrize(
    "relative_path",
    [
        "../outside.txt",
        "..\\outside.txt",
        "folder/../../outside.txt",
        "C:\\outside.txt",
        "/outside.txt",
    ],
)
def test_rejects_path_traversal(tmp_path, relative_path):
    with pytest.raises(IngestionError):
        ingest_document(tmp_path, relative_path)


def test_rejects_missing_file(tmp_path):
    with pytest.raises(IngestionError):
        ingest_document(tmp_path, "missing.txt")


def test_rejects_invalid_utf8(tmp_path):
    create_file(tmp_path, "invalid.txt", b"\xff\xfe\xfa")

    with pytest.raises(IngestionError, match="UTF-8"):
        ingest_document(tmp_path, "invalid.txt")


def test_rejects_binary_content(tmp_path):
    create_file(tmp_path, "binary.txt", b"hello\x00world")

    with pytest.raises(IngestionError, match="binário"):
        ingest_document(tmp_path, "binary.txt")


def test_rejects_oversized_document(tmp_path):
    create_file(tmp_path, "large.txt", b"A" * 100)

    with pytest.raises(IngestionError, match="limite"):
        ingest_document(tmp_path, "large.txt", max_bytes=50)


def test_rejects_empty_document(tmp_path):
    create_file(tmp_path, "empty.txt", b"   \n ")

    with pytest.raises(IngestionError, match="texto útil"):
        ingest_document(tmp_path, "empty.txt")


def test_rejects_invalid_max_bytes(tmp_path):
    with pytest.raises(IngestionError):
        ingest_document(tmp_path, "anything.txt", max_bytes=0)

    with pytest.raises(IngestionError):
        ingest_document(tmp_path, "anything.txt", max_bytes=True)


def test_source_id_is_deterministic(tmp_path):
    create_file(tmp_path, "stable.txt", b"Stable content")

    first = ingest_document(tmp_path, "stable.txt")
    second = ingest_document(tmp_path, "stable.txt")

    assert first["source"]["source_id"] == second["source"]["source_id"]


def test_source_id_changes_when_content_changes(tmp_path):
    path = create_file(tmp_path, "change.txt", b"Original")

    first = ingest_document(tmp_path, "change.txt")

    path.write_bytes(b"Modified")

    second = ingest_document(tmp_path, "change.txt")

    assert first["source"]["source_id"] != second["source"]["source_id"]


def test_ingestion_does_not_modify_original_file(tmp_path):
    original = b"Original document"
    path = create_file(tmp_path, "readonly.txt", original)

    ingest_document(tmp_path, "readonly.txt")

    assert path.read_bytes() == original


def test_rejects_invalid_source_timestamp(tmp_path):
    create_file(tmp_path, "date.txt", b"Document")

    with pytest.raises(ValueError):
        ingest_document(
            tmp_path,
            "date.txt",
            accessed_at="invalid-date",
        )


def make_symlink_or_skip(link, target, target_is_directory=False):
    try:
        link.symlink_to(
            target,
            target_is_directory=target_is_directory,
        )
    except (OSError, NotImplementedError) as exc:
        pytest.skip(f"Symlink indisponível: {exc}")


def test_rejects_external_file_symlink(tmp_path):
    root = tmp_path / "workspace"
    root.mkdir()

    external = tmp_path / "secret.txt"
    external.write_text("SECRET", encoding="utf-8")

    make_symlink_or_skip(root / "external.txt", external)

    with pytest.raises(IngestionError):
        ingest_document(root, "external.txt")


def test_rejects_symlink_directory(tmp_path):
    root = tmp_path / "workspace"
    root.mkdir()

    external = tmp_path / "outside"
    external.mkdir()

    (external / "secret.txt").write_text(
        "SECRET", encoding="utf-8"
    )

    make_symlink_or_skip(
        root / "linked",
        external,
        target_is_directory=True,
    )

    with pytest.raises(IngestionError):
        ingest_document(root, "linked/secret.txt")


def test_rejects_symlink_root(tmp_path):
    real_root = tmp_path / "real"
    real_root.mkdir()

    create_file(real_root, "document.txt", b"Document")

    linked_root = tmp_path / "linked"

    make_symlink_or_skip(
        linked_root,
        real_root,
        target_is_directory=True,
    )

    with pytest.raises(IngestionError):
        ingest_document(linked_root, "document.txt")


def test_biblical_source_identity_remains_compatible_with_existing_research_store(tmp_path):
    content = b"Legacy biblical source"
    create_file(tmp_path, "legacy.txt", content)
    result = ingest_document(tmp_path, "legacy.txt")
    content_hash = hashlib.sha256(content).hexdigest()
    legacy_identity = hashlib.sha256(
        f"legacy.txt\0{content_hash}".encode("utf-8")
    ).hexdigest()
    assert result["source"]["source_id"] == f"src-{legacy_identity[:32]}"
    assert result["source"]["editorial_profile_id"] == "biblr-biblical"
