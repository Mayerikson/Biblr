"""Conservative deterministic query expansion for ResearchStore."""
from __future__ import annotations
import re
from typing import Any

# Curated lexical equivalents; extend only after corpus-backed review.
LEXICAL_EQUIVALENTS: dict[str, tuple[str, ...]] = {
    "conservation": ("preservation",),
    "preservation": ("conservation",),
    "scroll": ("scrolls",),
    "scrolls": ("scroll",),
    "bedouin": ("bedouins",),
    "bedouins": ("bedouin",),
}

def query_variants(query: str, *, max_variants: int = 8) -> list[str]:
    if not isinstance(query, str) or not query.strip():
        return []
    if isinstance(max_variants, bool) or not isinstance(max_variants, int) or max_variants < 1:
        raise ValueError("max_variants deve ser inteiro positivo")
    variants: list[str] = []
    seen = {query.casefold()}
    for match in re.finditer(r"\w+", query, flags=re.UNICODE):
        token = match.group(0)
        for replacement in LEXICAL_EQUIVALENTS.get(token.casefold(), ()):
            candidate = query[:match.start()] + replacement + query[match.end():]
            if candidate.casefold() not in seen:
                seen.add(candidate.casefold())
                variants.append(candidate)
                if len(variants) >= max_variants:
                    return variants
    return variants

def search_expanded(store: Any, query: str, *, limit: int = 10,
                    source_id: str | None = None, match: str = "all",
                    editorial_profile_id: str | None = None) -> list[dict]:
    if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 100:
        raise ValueError("limit deve estar entre 1 e 100")
    search_kwargs = {"limit": limit, "source_id": source_id, "match": match}
    if editorial_profile_id is not None:
        search_kwargs["editorial_profile_id"] = editorial_profile_id
    rows = store.search(query, **search_kwargs)
    results: list[dict] = []
    seen: set[str] = set()
    def add(items):
        for item in items:
            evidence_id = item.get("evidence_id")
            if isinstance(evidence_id, str) and evidence_id and evidence_id not in seen:
                seen.add(evidence_id)
                results.append(item)
                if len(results) >= limit:
                    return
    add(rows)
    for variant in query_variants(query):
        if len(results) >= limit:
            break
        variant_kwargs = {
            "limit": limit-len(results),
            "source_id": source_id,
            "match": match,
        }
        if editorial_profile_id is not None:
            variant_kwargs["editorial_profile_id"] = editorial_profile_id
        add(store.search(variant, **variant_kwargs))
    return results
