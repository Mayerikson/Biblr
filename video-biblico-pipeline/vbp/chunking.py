
"""Deterministic, auditable text chunking for Biblr research."""
from __future__ import annotations

import hashlib
import re

from .research_contracts import (
    EVIDENCE_VERSION,
    validate_source,
    validate_evidence,
)


DEFAULT_CHUNK_SIZE = 4000
DEFAULT_OVERLAP = 400
MAX_CHUNK_SIZE = 20000


class ChunkingError(ValueError):
    """Raised when document chunking cannot be completed safely."""


def _paragraph_spans(text: str) -> list[tuple[int, int]]:
    """Return paragraph offsets in normalized text."""
    return [
        (match.start(), match.end())
        for match in re.finditer(
            r"\S.*?(?=\n\s*\n|\Z)",
            text,
            re.DOTALL,
        )
    ]


def _heading_spans(text: str) -> list[tuple[int, int, str]]:
    """Return Markdown heading offsets and titles."""
    headings = []

    pattern = re.compile(
        r"(?m)^#{1,6}[ \t]+(.+?)[ \t]*#*[ \t]*(?:\n|$)"
    )

    for match in pattern.finditer(text):
        title = match.group(1).strip()
        if title:
            headings.append(
                (match.start(), match.end(), title)
            )

    return headings


def _choose_end(text: str, start: int, limit: int) -> int:
    """Prefer paragraph and word boundaries without exceeding limit."""
    if limit >= len(text):
        return len(text)

    minimum = start + max(1, (limit - start) // 2)

    paragraph_break = None

    for match in re.finditer(r"\n[ \t]*\n+", text[start:limit]):
        position = start + match.start()

        if position >= minimum:
            paragraph_break = position

    if paragraph_break is not None:
        return paragraph_break

    whitespace = -1

    for match in re.finditer(r"\s+", text[start:limit]):
        position = start + match.start()

        if position >= minimum:
            whitespace = position

    if whitespace > start:
        return whitespace

    return limit


def _paragraph_range(
    spans: list[tuple[int, int]],
    start: int,
    end: int,
) -> tuple[int, int]:
    indexes = [
        index
        for index, (left, right) in enumerate(spans, start=1)
        if left < end and right > start
    ]

    if not indexes:
        return 1, 1

    return indexes[0], indexes[-1]


def _locator(
    text: str,
    start: int,
    end: int,
    paragraphs: list[tuple[int, int]],
    headings: list[tuple[int, int, str]],
) -> dict:
    """Build a contract-compatible, auditable locator."""

    page_pattern = re.compile(r"\\[\\[BIBLR_PAGE:(\\d+)\\]\\]")
    page_matches = list(page_pattern.finditer(text))
    active_page = next(
        (match for match in reversed(page_matches) if match.start() <= start),
        None,
    )
    page_numbers = ([int(active_page.group(1))] if active_page else []) + [
        int(match.group(1))
        for match in page_matches
        if start < match.start() < end
    ]
    if page_numbers:
        first_page, last_page = min(page_numbers), max(page_numbers)
        return {
            "type": "PAGE",
            "value": f"pages={first_page}-{last_page};chars={start}-{end}",
        }

    first_paragraph, last_paragraph = _paragraph_range(
        paragraphs, start, end
    )

    matching_headings = [
        title
        for heading_start, heading_end, title in headings
        if heading_start < end and heading_end > start
    ]

    if not matching_headings:
        matching_headings = [
            title
            for heading_start, _, title in headings
            if heading_start <= start
        ]

    if matching_headings:
        section = matching_headings[-1]

        return {
            "type": "SECTION",
            "value": (
                f"section={section};"
                f"paragraphs={first_paragraph}-{last_paragraph};"
                f"chars={start}-{end}"
            ),
        }

    return {
        "type": "PARAGRAPH",
        "value": (
            f"paragraphs={first_paragraph}-{last_paragraph};"
            f"chars={start}-{end}"
        ),
    }


def _next_start(
    text: str,
    start: int,
    end: int,
    overlap_chars: int,
) -> int:
    """Calculate the next position while preserving real overlap."""

    if overlap_chars == 0:
        return end

    candidate = max(start + 1, end - overlap_chars)

    # Align to a word boundary by moving backward.
    while (
        candidate > start
        and candidate < end
        and not text[candidate - 1].isspace()
    ):
        candidate -= 1

    # Guarantee progress even with unusually long tokens.
    if candidate <= start:
        candidate = end

    return candidate


def chunk_document(
    source: dict,
    text: str,
    *,
    max_chars: int = DEFAULT_CHUNK_SIZE,
    overlap_chars: int = DEFAULT_OVERLAP,
) -> list[dict]:
    """Create deterministic evidence records from an authorized source."""

    validate_source(source)

    if not isinstance(text, str):
        raise ChunkingError("texto deve ser uma string")

    if (
        isinstance(max_chars, bool)
        or not isinstance(max_chars, int)
        or not 1 <= max_chars <= MAX_CHUNK_SIZE
    ):
        raise ChunkingError(
            "max_chars deve estar entre 1 e 20000"
        )

    if (
        isinstance(overlap_chars, bool)
        or not isinstance(overlap_chars, int)
        or not 0 <= overlap_chars < max_chars
    ):
        raise ChunkingError("overlap_chars inválido")

    normalized = (
        text.replace("\r\n", "\n")
        .replace("\r", "\n")
        .strip()
    )

    if not normalized:
        raise ChunkingError("documento sem conteúdo")

    if "\x00" in normalized:
        raise ChunkingError("conteúdo binário não permitido")

    paragraphs = _paragraph_spans(normalized)
    headings = _heading_spans(normalized)

    source_id = source["source_id"]
    records = []
    start = 0

    while start < len(normalized):
        limit = min(start + max_chars, len(normalized))
        end = _choose_end(normalized, start, limit)

        if end <= start:
            raise ChunkingError("segmentação sem progresso")

        excerpt = normalized[start:end].strip()

        if not excerpt:
            raise ChunkingError("segmento vazio encontrado")

        if len(excerpt) > max_chars:
            raise ChunkingError(
                "segmento excede o limite configurado"
            )

        locator = _locator(
            normalized,
            start,
            end,
            paragraphs,
            headings,
        )

        excerpt_hash = hashlib.sha256(
            excerpt.encode("utf-8")
        ).hexdigest()

        identity = hashlib.sha256(
            (
                f"{source_id}\0"
                f"{locator['value']}\0"
                f"{excerpt_hash}"
            ).encode("utf-8")
        ).hexdigest()

        evidence = {
            "schema_version": EVIDENCE_VERSION,
            "evidence_id": f"ev-{identity[:32]}",
            "source_id": source_id,
            "locator": locator,
            "excerpt": excerpt,
            "excerpt_sha256": excerpt_hash,
        }

        validate_evidence(evidence)
        records.append(evidence)

        if end >= len(normalized):
            break

        next_position = _next_start(
            normalized,
            start,
            end,
            overlap_chars,
        )

        if next_position <= start:
            raise ChunkingError(
                "não foi possível avançar a segmentação"
            )

        start = next_position

    return records
