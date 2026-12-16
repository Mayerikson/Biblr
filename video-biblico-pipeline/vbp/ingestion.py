
"""Safe local document ingestion for Biblr research."""
from __future__ import annotations

import hashlib
import os
import re
import stat
from datetime import datetime, timezone
from html.parser import HTMLParser
from pathlib import Path, PurePosixPath, PureWindowsPath

from .editorial_profiles import load_profile
from .research_contracts import (
    SOURCE_VERSION,
    validate_source,
)


DEFAULT_MAX_BYTES = 5 * 1024 * 1024

SUPPORTED_EXTENSIONS = {
    ".txt": "TEXT",
    ".md": "MARKDOWN",
    ".html": "HTML",
    ".htm": "HTML",
    ".pdf": "PDF",
}

BLOCKED_HTML_TAGS = {
    "script", "style", "noscript", "template"
}

BLOCK_TAGS = {
    "address", "article", "aside", "blockquote", "br",
    "div", "footer", "h1", "h2", "h3", "h4", "h5",
    "h6", "header", "li", "main", "p", "section",
    "table", "tr"
}


class IngestionError(ValueError):
    """Raised when a document cannot be safely ingested."""


class _HTMLTextExtractor(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.parts: list[str] = []
        self.skip_depth = 0

    def handle_starttag(self, tag, attrs):
        tag = tag.lower()

        if tag in BLOCKED_HTML_TAGS:
            self.skip_depth += 1
            return

        if not self.skip_depth and tag in BLOCK_TAGS:
            self.parts.append("\n")

    def handle_endtag(self, tag):
        tag = tag.lower()

        if tag in BLOCKED_HTML_TAGS and self.skip_depth:
            self.skip_depth -= 1
            return

        if not self.skip_depth and tag in BLOCK_TAGS:
            self.parts.append("\n")

    def handle_data(self, data):
        if not self.skip_depth:
            self.parts.append(data)

    def extract(self) -> str:
        lines = []
        for line in "".join(self.parts).splitlines():
            line = " ".join(line.split())
            if line:
                lines.append(line)

        return "\n".join(lines).strip()


def _reject_symlink(path: Path) -> None:
    try:
        mode = path.lstat().st_mode
    except FileNotFoundError:
        return

    if stat.S_ISLNK(mode):
        raise IngestionError(
            f"link simbólico não permitido: {path.name}"
        )


def _resolve_document(root: Path, relative_path: str) -> tuple[Path, str]:
    if not isinstance(relative_path, str) or not relative_path.strip():
        raise IngestionError("caminho do documento inválido")

    posix = PurePosixPath(relative_path)
    windows = PureWindowsPath(relative_path)

    if (
        posix.is_absolute()
        or windows.is_absolute()
        or windows.drive
        or ".." in posix.parts
        or ".." in windows.parts
    ):
        raise IngestionError("caminho absoluto ou traversal não permitido")

    _reject_symlink(root)

    try:
        root_real = root.resolve(strict=True)
    except OSError as exc:
        raise IngestionError("raiz autorizada indisponível") from exc

    if not root_real.is_dir():
        raise IngestionError("raiz autorizada não é um diretório")

    parts = Path(relative_path).parts

    if not parts or any(part in {"", ".", ".."} for part in parts):
        raise IngestionError("caminho relativo inválido")

    current = root_real

    for part in parts:
        current = current / part
        _reject_symlink(current)

    try:
        resolved = current.resolve(strict=True)
        resolved.relative_to(root_real)
    except (OSError, ValueError) as exc:
        raise IngestionError(
            "documento fora da raiz autorizada ou inexistente"
        ) from exc

    if not resolved.is_file():
        raise IngestionError("o caminho não aponta para um arquivo")

    return resolved, Path(*parts).as_posix()


def _read_bounded(path: Path, max_bytes: int) -> bytes:
    flags = os.O_RDONLY
    flags |= getattr(os, "O_BINARY", 0)
    flags |= getattr(os, "O_NOFOLLOW", 0)

    try:
        fd = os.open(path, flags)
    except OSError as exc:
        raise IngestionError("não foi possível abrir o documento") from exc

    try:
        info = os.fstat(fd)

        if not stat.S_ISREG(info.st_mode):
            raise IngestionError("somente arquivos regulares são aceitos")

        if info.st_size > max_bytes:
            raise IngestionError("documento excede o limite de tamanho")

        with os.fdopen(fd, "rb") as stream:
            fd = -1
            data = stream.read(max_bytes + 1)

        if len(data) > max_bytes:
            raise IngestionError("documento excede o limite de tamanho")

        return data

    finally:
        if fd >= 0:
            os.close(fd)


def _extract_pdf(data: bytes) -> str:
    """Extract bounded, page-labelled text from a PDF using optional pypdf."""
    if not data.startswith(b"%PDF-"):
        raise IngestionError("assinatura PDF inválida")
    try:
        from io import BytesIO
        from pypdf import PdfReader
    except ImportError as exc:
        raise IngestionError("leitura de PDF requer a dependência opcional pypdf; instale vbp[pdf]") from exc
    try:
        reader = PdfReader(BytesIO(data), strict=True)
        if reader.is_encrypted:
            raise IngestionError("PDF protegido por senha não é permitido")
        if len(reader.pages) < 1 or len(reader.pages) > 500:
            raise IngestionError("PDF deve conter entre 1 e 500 páginas")
        parts = []
        total_chars = 0
        for page_number, page in enumerate(reader.pages, start=1):
            page_text = page.extract_text() or ""
            page_text = page_text.replace("\\r\\n", "\\n").replace("\\r", "\\n").strip()
            if page_text:
                total_chars += len(page_text)
                if total_chars > 2_000_000:
                    raise IngestionError("texto extraído do PDF excede o limite de 2 milhões de caracteres")
                parts.append(f"[[BIBLR_PAGE:{page_number}]]\\n{page_text}")
        text = "\\n\\n".join(parts).strip()
    except IngestionError:
        raise
    except Exception as exc:
        raise IngestionError("não foi possível interpretar o PDF") from exc
    if not text:
        raise IngestionError("PDF não contém texto extraível; OCR ainda não está disponível")
    return text


def _extract_text(data: bytes, extension: str) -> str:
    if extension == ".pdf":
        return _extract_pdf(data)
    if b"\x00" in data:
        raise IngestionError("conteúdo binário não permitido")

    try:
        raw = data.decode("utf-8-sig", errors="strict")
    except UnicodeDecodeError as exc:
        raise IngestionError("documento não possui UTF-8 válido") from exc

    for char in raw:
        code = ord(char)
        if code < 32 and char not in "\t\n\r\f":
            raise IngestionError("caractere de controle não permitido")

    raw = raw.replace("\r\n", "\n").replace("\r", "\n")

    if extension in {".html", ".htm"}:
        parser = _HTMLTextExtractor()

        try:
            parser.feed(raw)
            parser.close()
        except Exception as exc:
            raise IngestionError("HTML inválido") from exc

        text = parser.extract()
    else:
        text = raw.strip()

    if not text:
        raise IngestionError("documento não contém texto útil")

    return text


def ingest_document(
    root: Path,
    relative_path: str,
    *,
    max_bytes: int = DEFAULT_MAX_BYTES,
    accessed_at: str | None = None,
    editorial_profile_id: str = "biblr-biblical",
) -> dict:
    """Read and normalize one authorized local document.

    Does not access the network, execute content or write files.
    """

    if (
        isinstance(max_bytes, bool)
        or not isinstance(max_bytes, int)
        or max_bytes < 1
    ):
        raise IngestionError("max_bytes deve ser positivo")
    if not isinstance(editorial_profile_id, str) or not re.fullmatch(r"[a-z][a-z0-9-]{1,62}", editorial_profile_id):
        raise IngestionError("editorial_profile_id inválido")
    try:
        load_profile(editorial_profile_id, require_active=True)
    except ValueError as exc:
        raise IngestionError(str(exc)) from exc

    path, normalized_path = _resolve_document(
        Path(root), relative_path
    )

    extension = path.suffix.lower()

    if extension not in SUPPORTED_EXTENSIONS:
        raise IngestionError("extensão de documento não permitida")

    data = _read_bounded(path, max_bytes)
    extracted = _extract_text(data, extension)

    content_hash = hashlib.sha256(data).hexdigest()

    identity_material = (
        f"{normalized_path}\0{content_hash}"
        if editorial_profile_id == "biblr-biblical"
        else f"{editorial_profile_id}\0{normalized_path}\0{content_hash}"
    )
    identity = hashlib.sha256(identity_material.encode("utf-8")).hexdigest()

    timestamp = accessed_at or datetime.now(
        timezone.utc
    ).isoformat()

    source = {
        "schema_version": SOURCE_VERSION,
        "source_id": f"src-{identity[:32]}",
        "editorial_profile_id": editorial_profile_id,
        "title": path.stem.strip() or path.name,
        "source_type": (
            "WEBSITE"
            if extension in {".html", ".htm"}
            else "OTHER"
        ),
        "accessed_at": timestamp,
        "verification_status": "UNVERIFIED",
        "content_sha256": content_hash,
        "notes": "Documento local; autoria e data de publicação não informadas.",
    }

    validate_source(source)

    return {
        "source": source,
        "text": extracted,
        "metadata": {
            "filename": path.name,
            "relative_path": normalized_path,
            "format": SUPPORTED_EXTENSIONS[extension],
            "size_bytes": len(data),
            "content_sha256": content_hash,
        },
    }


def ingest_web_document(
    url: str,
    title: str,
    data: bytes,
    content_type: str,
    *,
    editorial_profile_id: str = "biblr-biblical",
    accessed_at: str | None = None,
    author: str | None = None,
    organization: str | None = None,
    published_at: str | None = None,
    max_bytes: int = DEFAULT_MAX_BYTES,
) -> dict:
    """Normalize one bounded HTTP text response into a source record.

    Network access is deliberately handled by research_discovery.SafeWebFetcher.
    This function only validates and transforms bytes already received.
    """

    from urllib.parse import urlparse, urlunparse

    if not isinstance(url, str) or len(url) > 2048:
        raise IngestionError("URL da fonte inválida")
    parsed = urlparse(url)
    if parsed.scheme not in {"http", "https"} or not parsed.hostname or parsed.username or parsed.password:
        raise IngestionError("URL da fonte deve ser HTTP(S) público")
    if not isinstance(title, str) or not title.strip() or len(title) > 500:
        raise IngestionError("título da fonte inválido")
    if not isinstance(data, bytes) or not data:
        raise IngestionError("resposta web vazia ou inválida")
    if isinstance(max_bytes, bool) or not isinstance(max_bytes, int) or max_bytes < 1:
        raise IngestionError("max_bytes deve ser positivo")
    if len(data) > max_bytes:
        raise IngestionError("fonte web excede o limite de tamanho")
    if not isinstance(editorial_profile_id, str) or not re.fullmatch(r"[a-z][a-z0-9-]{1,62}", editorial_profile_id):
        raise IngestionError("editorial_profile_id inválido")
    try:
        load_profile(editorial_profile_id, require_active=True)
    except ValueError as exc:
        raise IngestionError(str(exc)) from exc

    media_type = str(content_type).split(";", 1)[0].strip().lower()
    if media_type in {"text/html", "application/xhtml+xml"}:
        extension, document_format = ".html", "HTML"
    elif media_type == "text/plain":
        extension, document_format = ".txt", "TEXT"
    elif media_type == "application/pdf":
        extension, document_format = ".pdf", "PDF"
    else:
        raise IngestionError("tipo de conteúdo web não suportado")

    extracted = _extract_text(data, extension)
    canonical_url = urlunparse(parsed._replace(fragment=""))
    content_hash = hashlib.sha256(data).hexdigest()
    identity = hashlib.sha256(
        f"{editorial_profile_id}\\0{canonical_url}\\0{content_hash}".encode("utf-8")
    ).hexdigest()
    timestamp = accessed_at or datetime.now(timezone.utc).isoformat()

    source = {
        "schema_version": SOURCE_VERSION,
        "source_id": f"src-{identity[:32]}",
        "editorial_profile_id": editorial_profile_id,
        "title": title.strip(),
        "source_type": "WEBSITE" if extension in {".html", ".htm"} else "OTHER",
        "accessed_at": timestamp,
        "verification_status": "UNVERIFIED",
        "canonical_url": canonical_url,
        "content_sha256": content_hash,
        "author": author.strip() if isinstance(author, str) and author.strip() else None,
        "organization": organization.strip() if isinstance(organization, str) and organization.strip() else None,
        "published_at": published_at,
        "notes": "Fonte capturada da web; conteúdo e autoridade ainda exigem revisão humana.",
    }
    validate_source(source)
    return {
        "source": source,
        "text": extracted,
        "metadata": {
            "format": document_format,
            "content_type": media_type,
            "size_bytes": len(data),
            "content_sha256": content_hash,
            "canonical_url": canonical_url,
        },
    }
