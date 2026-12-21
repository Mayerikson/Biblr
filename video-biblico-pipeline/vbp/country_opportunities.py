"""Two-way offline editorial triage from locally replayed geographic signals.

A censored Wikimedia top list is attention, not search demand, momentum,
competition or audience fit. Preserve evidence per exact project/page/country.
The existing evaluator is intentionally called with no normalized dimensions
until review and comparable measurement exist. Optional evidence remains
separate from the index. No live transport or ranking.
"""
from __future__ import annotations

from datetime import date, datetime
from pathlib import Path

from . import (editorial_opportunity, opportunity_evidence, source_pilot,
               source_pilot_diagnostics, wikimedia_country_discovery as geo)
from .wikimedia_observations import PROJECT_LOCALES
from .intelligence_registry import LOCALES, normalize_alias
from .registry_reporting import RegistryManifest

DEFAULT_LIMIT = 20
MAX_LIMIT = 50
MAX_TOPIC_LENGTH = 200
MAX_CANDIDATES = geo.MAX_COUNTRIES * geo.MAX_ROWS
RESEARCH_REQUIREMENTS = {
    "demand": "Comparable approved demand signals by market and time window.",
    "momentum": "Additional comparable dates; one day cannot establish growth.",
    "attention": "Review source suitability and censored attention coverage; do not equate it to demand.",
    "audience_fit": "Define the target audience and editorial angle; confirm fit.",
    "editorial_gap": "Review comparable content and underserved questions.",
    "competition": "Measure comparable content supply without inferring viewership.",
    "timing": "Review relevant dates, events or recurrence.",
    "production_feasibility": "Assess format, effort, tools, budget and applicable rights.",
    "factual_feasibility": "Find and verify relevant primary or bibliographic sources.",
}


def _topic_text(topic: str) -> str:
    if (not isinstance(topic, str) or not topic.strip() or len(topic) > MAX_TOPIC_LENGTH
            or not topic.isprintable()):
        raise ValueError("invalid proposed topic")
    return topic.strip()


def _card(label: str, pages: list[dict], *, identity: dict, key: str,
          owner_selected: bool, scope: str) -> dict:
    # Preserve raw signals. No source coverage percentage is inferred from
    # list presence, no edition/page views are summed, and no metrics promoted.
    assessment = editorial_opportunity.assess_topic(
        label, {}, owner_selected=owner_selected, evidence_confidence="UNKNOWN")
    return {
        "candidate_id": key, "candidate_kind": scope, "label": label,
        "identity": identity, "page_count": len(pages),
        "pages": pages,
        "assessment": assessment,
        "advice": "RESEARCH_MORE",
        "verdict_basis": "INSUFFICIENT_COMPARABLE_EVIDENCE",
        "owner_may_propose_or_override": True,
        "conditions_to_reconsider": [
            {"dimension": dimension, "required_evidence": RESEARCH_REQUIREMENTS[dimension]}
            for dimension in assessment["missing_dimensions"]
        ],
    }


def _discover(matrix: dict) -> tuple[list[dict], dict[str, list[dict]]]:
    grouped: dict[str, list[dict]] = {}
    unresolved: list[dict] = []
    for page in matrix["candidates"]:
        identity = page["identity"]
        if identity["status"] == "MATCHED":
            grouped.setdefault(identity["topic_id"], []).append(page)
        else:
            # Keep every unresolved page discoverable without making it a topic.
            unresolved.append(page)
    cards = []
    for topic_id, pages in sorted(grouped.items()):
        cards.append(_card(pages[0]["title"], pages, identity=pages[0]["identity"],
                           key="topic:" + topic_id, owner_selected=False, scope="CANONICAL_TOPIC"))
    for page in unresolved:
        cards.append(_card(page["title"], [page], identity=page["identity"],
                           key="page:" + page["page_id"], owner_selected=False,
                           scope="PAGE_REVIEW_CANDIDATE"))
    return cards, grouped


def _owner_card(topic: str, locale: str, manifest: RegistryManifest | None,
                matrix: dict, grouped: dict[str, list[dict]]) -> dict:
    identity = (manifest.topics.resolve(topic, locale) if manifest else
                {"status": "REGISTRY_NOT_PROVIDED", "topic_id": None})
    matched = identity["status"] == "MATCHED"
    pages = grouped.get(identity["topic_id"], []) if matched else []
    card = _card(topic, pages, identity=identity,
                 key="topic:" + identity["topic_id"] if matched else "owner:unresolved",
                 owner_selected=True, scope="OWNER_PROPOSAL")
    # Exact title matches may guide identity review, but never silently bind
    # uncurated or ambiguous pages to an owner's free-text topic.
    possible = [page for page in matrix["candidates"]
                if page["edition_alias_locale"] == locale
                and normalize_alias(page["title"]) == normalize_alias(topic)
                and (not matched or page["identity"].get("topic_id") != identity["topic_id"])]
    card.update({
        "proposal_locale": locale,
        "identity_review_candidates": possible,
        "evidence_status": ("CANONICAL_PAGES_LISTED" if pages else
                            "NO_CANONICAL_PAGE_EVIDENCE_UNKNOWN" if matched else
                            "TOPIC_IDENTITY_REVIEW_REQUIRED"),
        "matches_discovered_candidate_id": card["candidate_id"] if pages else None,
    })
    return card


def replay_briefs(as_of: date, countries, directory: Path, *, captured_at: datetime,
                  manifest: RegistryManifest | None = None, topic: str | None = None,
                  locale: str | None = None, limit: int = DEFAULT_LIMIT,
                  offset: int = 0, observations_path: opportunity_evidence.ObservationPaths = None,
                  pilot_db: Path | None = None, pilot_as_of: date | None = None) -> dict:
    """Create review candidates and optionally assess a freely proposed topic.

    Receives raw local fixtures through the existing validated replay, not an
    externally supplied matrix/report with potentially forged identities.
    """
    if type(limit) is not int or not 1 <= limit <= MAX_LIMIT:
        raise ValueError("invalid discovery limit")
    if type(offset) is not int or not 0 <= offset <= MAX_CANDIDATES:
        raise ValueError("invalid discovery offset")
    if topic is None and locale is not None:
        raise ValueError("proposal locale requires a topic")
    if topic is not None:
        topic = _topic_text(topic)
        locale = "pt-BR" if locale is None else locale
        if not isinstance(locale, str) or locale not in LOCALES:
            raise ValueError("unsupported proposal locale")
    if manifest is not None and not isinstance(manifest, RegistryManifest):
        raise ValueError("invalid registry manifest")
    replay = geo.replay(as_of, countries, directory, captured_at=captured_at,
                        registry=manifest.topics if manifest else None,
                        registry_sha256=manifest.sha256 if manifest else None,
                        include_candidate_matrix=True)
    matrix = replay["candidate_matrix"]
    index, evidence_summary, owner_series_review = opportunity_evidence.build_index(
        manifest=manifest, as_of=as_of, countries=[row["country"] for row in matrix["country_lists"]],
        observations_path=observations_path, pilot_db=pilot_db, pilot_as_of=pilot_as_of,
        owner_query=(topic, locale) if topic is not None else None)
    discovered, grouped = _discover(matrix)
    owner = _owner_card(topic, locale, manifest, matrix, grouped) if topic is not None else None
    if owner is not None:
        owner["historical_exact_query_review_series"] = owner_series_review
    page = discovered[offset:offset + limit]
    more = offset + len(page) < len(discovered)
    for card in page + ([owner] if owner is not None else []):
        card["research_evidence"] = opportunity_evidence.for_identity(index, card["identity"])
    return {
        "schema_version": 1, "mode": "offline_country_opportunity_briefs",
        "status": "INSUFFICIENT_DATA", "replay_status": replay["status"],
        "as_of_utc": replay["as_of_utc"], "day": matrix["day"],
        "source_id": matrix["source_id"], "plan_sha256": matrix["plan_sha256"],
        "registry_sha256": matrix["registry_sha256"],
        "metric": matrix["metric"], "coverage": matrix["coverage"],
        "country_lists": matrix["country_lists"],
        "research_evidence_summary": evidence_summary,
        "discovery": {
            "page_candidates_observed": matrix["candidate_count"],
            "canonical_topics_with_listed_pages": len(grouped),
            "unresolved_page_candidates": matrix["candidate_count"] - sum(map(len, grouped.values())),
            "total_cards": len(discovered), "offset": offset, "limit": limit,
            "returned_cards": len(page), "next_offset": offset + len(page) if more else None,
            "ordering": "canonical_topic_id_then_exact_page_identity_not_ranked",
            "cards": page,
            "recommendation": None,
        },
        "owner_proposal": owner,
        "comparison": {
            "status": "INSUFFICIENT_DATA" if owner is not None else "OWNER_TOPIC_NOT_PROPOSED",
            "recommended_topic": None, "owner_topic_rejected": False,
            "missing_data_is_not_negative_evidence": True,
            "basis": "unnormalized_attention_and_research_evidence",
        },
        "recommendation_authorized": False, "source_homologated": False,
        "ranking_authorized": False, "network_requests": 0, "live_authorized": False,
        "limitations": [
            "One captured day cannot establish momentum, demand or competitive saturation.",
            "A page not listed or not resolved has unknown interest, not zero interest.",
            "Pageviews identify attention to Wikimedia pages, not Biblr's actual audience.",
            "Canonical topic grouping preserves edition-specific evidence without adding metrics.",
            "Local capture and registry claims are not source homologation or permission to rank.",
            "Bibliographic candidates require factual relevance review; they are not demand.",
            "Structural temporal comparability does not authorize a score or establish market demand.",
        ],
    }



def pilot_briefs(as_of: date, *, db_path: Path, manifest: RegistryManifest | None = None,
                 topic: str | None = None, locale: str | None = None) -> dict:
    """Privacy-minimized review of an existing receipt, without geographic fixtures.

    The original plan defines the research subjects, not editorial selections.
    Receipt counts and completeness are safe local diagnostic summaries;
    titles/DOIs, pageview values, paths and hashes are not emitted. Only an
    unambiguous curated alias links a free proposal to a pilot subject.
    """
    if topic is None and locale is not None:
        raise ValueError("proposal locale requires a topic")
    if topic is not None:
        topic = _topic_text(topic)
        locale = "pt-BR" if locale is None else locale
        if locale not in LOCALES:
            raise ValueError("unsupported proposal locale")
    if manifest is not None and not isinstance(manifest, RegistryManifest):
        raise ValueError("invalid registry manifest")
    receipt = source_pilot_diagnostics.verify_receipt(as_of, db_path=db_path)
    plan = source_pilot.build_plan(as_of, second_source=source_pilot.CROSSREF)
    checked = {capture["id"]: capture for capture in receipt["captures"]}
    subjects = []
    for wiki in (r for r in plan.requests if r.source_id == source_pilot.WIKI):
        identity = (manifest.topics.resolve(wiki.term, PROJECT_LOCALES[wiki.edition])
                    if manifest else {"status": "REGISTRY_NOT_PROVIDED", "topic_id": None})
        # Plan identity is independent of the curated topic registry.
        # The pilot remains reviewable even before somebody curates aliases.
        card = _card(wiki.term, [], identity=identity, key="pilot:" + wiki.topic_id,
                     owner_selected=False, scope="PILOT_REVIEW_SUBJECT")
        signals = []
        for request in (r for r in plan.requests if r.topic_id == wiki.topic_id):
            capture = checked.get(request.id)
            signal = {
                "source_id": request.source_id,
                "signal_kind": ("EDITION_ATTENTION" if request.source_id == source_pilot.WIKI
                                else "BIBLIOGRAPHIC_CANDIDATES"),
                "status": "VERIFIED_CAPTURE" if capture else "NO_VERIFIED_CAPTURE_UNKNOWN",
                "raw_payload_reverified": capture["raw_payload_reverified"] if capture else None,
                "actual_audience_market": None, "ranking_authorized": False,
            }
            if request.source_id == source_pilot.WIKI:
                expected = (plan.end - plan.start).days + 1
                observations = capture["observations"] if capture else None
                missing = capture["missing_days"] if capture else None
                signal.update(
                    edition=request.edition, window_start=plan.start.isoformat(),
                    window_end=plan.end.isoformat(), expected_days=expected,
                    observations=observations, missing_days=missing,
                    temporal_status=("COMPLETE_VERIFIED_DAILY_WINDOW" if
                                     capture and observations == expected and missing == 0
                                     else "INCOMPLETE_OR_UNKNOWN_WINDOW"))
            else:
                records = capture["bibliographic_records"] if capture else None
                signal.update(bibliographic_records=records,
                              relevance="REVIEW_REQUIRED" if records else "UNKNOWN")
            signals.append(signal)
        card["pilot_evidence"] = signals
        card["identity_review_required"] = identity["status"] != "MATCHED"
        subjects.append(card)
    owner = None
    if topic is not None:
        owner = _owner_card(topic, locale, manifest, {"candidates": []}, {})
        owner["linked_pilot_subject_ids"] = [
            card["candidate_id"] for card in subjects
            if owner["identity"]["status"] == "MATCHED"
            and card["identity"]["status"] == "MATCHED"
            and card["identity"]["topic_id"] == owner["identity"]["topic_id"]
        ]
        owner["pilot_evidence_status"] = ("LINKED_FOR_REVIEW" if owner["linked_pilot_subject_ids"]
                                          else "UNKNOWN_NO_CURATED_LINK")
    return {
        "schema_version": 1, "mode": "offline_pilot_opportunity_review",
        "pilot_plan_date_utc": as_of.isoformat(),
        "status": "INSUFFICIENT_DATA",
        "receipt_status": receipt["status"],
        "verified_successful_captures": receipt["verified_successful_captures"],
        "reserved_attempts": receipt["reserved_attempts"],
        "ledger_chronology_verified": receipt["ledger_chronology_verified"],
        "geographic_discovery": "NOT_RUN",
        "actual_audience_market": None, "market_demand": "UNKNOWN",
        "pilot_subjects": subjects, "owner_proposal": owner,
        "comparison": {"status": "INSUFFICIENT_DATA" if owner else "OWNER_TOPIC_NOT_PROPOSED",
                       "recommended_topic": None, "owner_topic_rejected": False},
        "required_next_evidence": ["CURATED_TOPIC_IDENTITY", "REVIEWED_FACTUAL_RELEVANCE",
                                   "COMPARABLE_MARKET_DEMAND", "COMPETITION", "TARGET_AUDIENCE"],
        "source_homologated": False, "ranking_authorized": False,
        "recommendation_authorized": False, "live_authorized": False,
        "network_requests": 0,
        "limitations": [
            "Pilot subjects are test requests, not selected or demanded topics.",
            "A verified edition window has no geographic or audience attribution.",
            "Crossref normalized metadata was checked; raw payload is not retained.",
            "Unlinked or unavailable evidence is unknown, not negative evidence.",
            "Receipt verification is local, not independent live transport attestation.",
        ],
    }
