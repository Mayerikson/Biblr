"""Deterministic fusion of Trends, Alert signals and reviewed research coverage.

This layer ranks discovery signals for human triage. It never verifies sources,
generates scripts, spends LLM budget, or starts media/publication workflows.
"""
from __future__ import annotations

import re
from datetime import datetime, timezone

from . import alert_intelligence, trend_intelligence
from .editorial_profiles import load_profile
from .research_store import ResearchStore


class GlobalTopicIntelligenceError(ValueError):
    """Invalid request or inconsistent upstream intelligence data."""


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def _tokens(value: str) -> set[str]:
    return set(re.findall(r"\w+", trend_intelligence.normalize_term(value), flags=re.UNICODE))


def _alert_matches(topic: str, title: str) -> bool:
    topic_norm = trend_intelligence.normalize_term(topic)
    title_norm = trend_intelligence.normalize_term(title)
    if not topic_norm or not title_norm:
        return False
    return topic_norm == title_norm or topic_norm in title_norm or title_norm in topic_norm


def build_report(
    state,
    research_store: ResearchStore,
    *,
    editorial_profile_id: str = "biblr-biblical",
    target_month: str = "2027-01",
    limit: int = 10,
    evidence_per_topic: int = 5,
) -> dict:
    """Fuse current trend candidates with profile-scoped alerts and research evidence."""
    if not isinstance(research_store, ResearchStore):
        raise TypeError("research_store deve ser ResearchStore")
    if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 50:
        raise GlobalTopicIntelligenceError("limit deve estar entre 1 e 50")
    if (isinstance(evidence_per_topic, bool) or not isinstance(evidence_per_topic, int)
            or not 1 <= evidence_per_topic <= 10):
        raise GlobalTopicIntelligenceError("evidence_per_topic deve estar entre 1 e 10")
    try:
        profile = load_profile(editorial_profile_id, require_active=True)
    except ValueError as exc:
        raise GlobalTopicIntelligenceError("perfil editorial inexistente ou não ativo") from exc

    alert_intelligence.initialize(state)
    trend_report = trend_intelligence.report(state, target_month=target_month, limit=limit)
    if trend_report.get("status") not in {"ok", "no_data"}:
        raise GlobalTopicIntelligenceError("Trend Intelligence retornou status inesperado")

    feeds = [
        feed for feed in alert_intelligence.list_feeds(state)
        if feed["editorial_profile_id"] == profile.profile_id
    ]
    alert_rows = []
    for feed in feeds:
        alert_rows.extend(alert_intelligence.list_entries(state, feed["feed_id"], limit=500))

    research_store.initialize()
    candidates = []
    research_matches_total = 0
    alert_matches_total = 0
    for candidate in trend_report.get("candidates", []):
        topic = candidate.get("topic")
        if not isinstance(topic, str) or not topic.strip():
            raise GlobalTopicIntelligenceError("Trend Intelligence retornou tópico inválido")
        try:
            evidence_rows = research_store.search(
                topic,
                limit=evidence_per_topic,
                match="all",
                editorial_profile_id=profile.profile_id,
            )
        except ValueError as exc:
            # A topic can contain only tokens that are not searchable in FTS.
            if "consulta sem termos pesquisáveis" in str(exc):
                evidence_rows = []
            else:
                raise

        evidence = []
        source_ids = set()
        verification_states = {}
        for row in evidence_rows:
            source_id = row["source_id"]
            source_ids.add(source_id)
            source = research_store.get_source(source_id) or {}
            status = source.get("verification_status", "UNKNOWN")
            verification_states[status] = verification_states.get(status, 0) + 1
            evidence.append({
                "evidence_id": row["evidence_id"],
                "source_id": source_id,
                "source_title": row["source_title"],
                "verification_status": status,
                "excerpt": row["excerpt"][:500],
            })

        matched_alerts = [
            {
                "entry_id": row["entry_id"],
                "title": row["title"],
                "article_url": row["article_url"],
                "first_seen_at": row["first_seen_at"],
                "imported": bool(row.get("research_source_id")),
            }
            for row in alert_rows
            if _alert_matches(topic, row["title"])
        ]
        research_count = len(evidence)
        alert_count = len(matched_alerts)
        research_matches_total += research_count
        alert_matches_total += alert_count
        if research_count and alert_count:
            disposition = "prioritize_for_human_review"
        elif research_count:
            disposition = "research_coverage_available"
        elif alert_count:
            disposition = "alert_signal_only"
        else:
            disposition = "trend_signal_only"

        candidates.append({
            **candidate,
            "editorial_profile_id": profile.profile_id,
            "research_coverage": {
                "evidence_count": research_count,
                "distinct_sources": len(source_ids),
                "verification_status_counts": verification_states,
                "evidence": evidence,
            },
            "alert_coverage": {
                "matching_entries": alert_count,
                "entries": matched_alerts[:10],
            },
            "triage_disposition": disposition,
            "human_review_required": True,
            "automated_approval": False,
        })

    return {
        "report_version": 1,
        "generated_at": _now(),
        "editorial_profile": {
            "id": profile.profile_id,
            "display_name": profile.display_name,
            "domain": profile.domain,
            "language": profile.language,
        },
        "target_month": target_month,
        "status": trend_report["status"],
        "candidate_count": len(candidates),
        "coverage": {
            "trend_candidates": len(candidates),
            "matching_research_evidence": research_matches_total,
            "matching_alert_entries": alert_matches_total,
            "monitored_feeds_for_profile": len(feeds),
        },
        "candidates": candidates,
        "limitations": [
            "Trend score remains a preliminary signal and is not an audience forecast.",
            "Alert matches use normalized title overlap only; they are not independent-source verification.",
            "Research excerpts are profile-scoped and retain their existing verification status.",
            "No source or claim is automatically approved; editorial review remains mandatory.",
            "No LLM, external network request, media generation, or publication is performed.",
        ],
    }
