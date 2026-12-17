"""Evidence context builder for documentary script generation.

Only directly supported claims in the selected editorial namespace are exposed
to the script generator. All included claims remain pending human review.
"""
from __future__ import annotations

import hashlib
import json

from .editorial_profiles import load_profile
from .research_store import ResearchStore
from .source_review import latest_source_reviews
from .claim_review import latest_claim_reviews


class ResearchScriptError(ValueError):
    """Raised when the research corpus cannot safely ground a script."""


def _table_exists(conn, name: str) -> bool:
    return conn.execute(
        "SELECT 1 FROM sqlite_master WHERE type='table' AND name=?",
        (name,),
    ).fetchone() is not None


def build_script_research_context(
    store: ResearchStore,
    topic: str,
    editorial_profile_id: str = "biblr-biblical",
    *,
    max_evidence: int = 100,
    max_claims: int = 80,
) -> dict:
    """Build a compact, deterministic claim/evidence context for one episode."""
    if not isinstance(store, ResearchStore):
        raise TypeError("store deve ser uma instância de ResearchStore")
    if not isinstance(topic, str) or not topic.strip():
        raise ResearchScriptError("tema do episódio vazio")
    if isinstance(max_evidence, bool) or not isinstance(max_evidence, int) or not 1 <= max_evidence <= 100:
        raise ResearchScriptError("max_evidence deve estar entre 1 e 100")
    if isinstance(max_claims, bool) or not isinstance(max_claims, int) or not 1 <= max_claims <= 200:
        raise ResearchScriptError("max_claims deve estar entre 1 e 200")
    profile = load_profile(editorial_profile_id, require_active=True)
    hits = store.search(
        topic,
        limit=max_evidence,
        match="any",
        editorial_profile_id=profile.profile_id,
    )
    evidence_ids = list(dict.fromkeys(
        item["evidence_id"] for item in hits if item.get("evidence_id")
    ))
    if not evidence_ids:
        return {
            "status": "BLOCKED",
            "reason": "nenhuma evidência indexada corresponde ao tema no perfil selecionado",
            "editorial_profile_id": profile.profile_id,
            "topic": topic,
            "claims": [],
            "allowed_references": [],
            "sources": [],
            "context_sha256": hashlib.sha256(b"").hexdigest(),
            "pending_human_review": True,
        }

    placeholders = ",".join("?" for _ in evidence_ids)
    source_ids = list(dict.fromkeys(item["source_id"] for item in hits if item.get("source_id")))
    reviews_by_source = latest_source_reviews(store, source_ids)
    with store.state.conn() as conn:
        if not _table_exists(conn, "research_claim_assessments"):
            return {
                "status": "BLOCKED",
                "reason": "ainda não existem avaliações de suporte no Knowledge Engine",
                "editorial_profile_id": profile.profile_id,
                "topic": topic,
                "claims": [],
                "allowed_references": [],
                "sources": [],
                "context_sha256": hashlib.sha256(b"").hexdigest(),
                "pending_human_review": True,
            }
        rows = conn.execute(
            f"""
            SELECT
                c.record_json AS claim_json,
                e.record_json AS evidence_json,
                s.record_json AS source_json,
                a.record_json AS assessment_json
            FROM research_citations AS cit
            JOIN research_claims AS c ON c.claim_id = cit.claim_id
            JOIN research_evidences AS e ON e.evidence_id = cit.evidence_id
            JOIN research_sources AS s ON s.source_id = cit.source_id
            JOIN research_source_scopes AS scope ON scope.source_id = s.source_id
            JOIN research_claim_assessments AS a
                ON a.claim_id = cit.claim_id
                AND a.evidence_id = cit.evidence_id
            WHERE scope.editorial_profile_id = ?
                AND COALESCE(
                    json_extract(c.record_json, '$.editorial_profile_id'),
                    'biblr-biblical'
                ) = ?
                AND e.evidence_id IN ({placeholders})
                AND a.support_status = 'DIRECT'
                AND NOT EXISTS (
                    SELECT 1
                    FROM research_source_reviews AS rejected_review
                    WHERE rejected_review.source_id = s.source_id
                        AND rejected_review.content_sha256 = json_extract(s.record_json, '$.content_sha256')
                        AND rejected_review.decision = 'REJECTED'
                        AND NOT EXISTS (
                            SELECT 1
                            FROM research_source_reviews AS newer_review
                            WHERE newer_review.source_id = rejected_review.source_id
                                AND (
                                    newer_review.reviewed_at > rejected_review.reviewed_at
                                    OR (
                                        newer_review.reviewed_at = rejected_review.reviewed_at
                                        AND newer_review.review_id > rejected_review.review_id
                                    )
                                )
                        )
                )
                AND NOT EXISTS (
                    SELECT 1
                    FROM research_claim_assessments AS contradictory
                    WHERE contradictory.claim_id = c.claim_id
                        AND contradictory.support_status = 'CONTRADICTORY'
                )
            ORDER BY c.claim_id, s.title, e.evidence_id
            LIMIT ?
            """,
            [profile.profile_id, profile.profile_id, *evidence_ids, max_claims * 10],
        ).fetchall()

    grouped: dict[str, dict] = {}
    source_map: dict[str, dict] = {}
    for row in rows:
        claim = json.loads(row["claim_json"])
        evidence = json.loads(row["evidence_json"])
        source = json.loads(row["source_json"])
        assessment = json.loads(row["assessment_json"])
        claim_id = claim["claim_id"]
        source_id = source["source_id"]
        source_map[source_id] = {
            "source_id": source_id,
            "title": source["title"],
            "canonical_url": source.get("canonical_url"),
            "verification_status": source.get("verification_status", "UNVERIFIED"),
            "content_sha256": source.get("content_sha256"),
            "author": source.get("author"),
            "organization": source.get("organization"),
            "source_review": reviews_by_source.get(source_id),
            "source_review_decision": reviews_by_source[source_id]["decision"] if source_id in reviews_by_source else "UNREVIEWED",
        }
        item = grouped.setdefault(claim_id, {
            "claim_id": claim_id,
            "text": claim["text"],
            "claim_type": claim["claim_type"],
            "editorial_profile_id": profile.profile_id,
            "evidence": [],
            "references": [],
            "review_status": "PENDING_HUMAN",
        })
        item["evidence"].append({
            "evidence_id": evidence["evidence_id"],
            "source_id": source_id,
            "source_title": source["title"],
            "canonical_url": source.get("canonical_url"),
            "locator": evidence["locator"],
            "excerpt": evidence["excerpt"],
            "excerpt_sha256": evidence["excerpt_sha256"],
            "support_status": assessment["support_status"],
            "assessment_id": assessment["assessment_id"],
            "assessment_reasoning": assessment["reasoning"],
            "review_status": assessment["review_status"],
            "source_verification_status": source.get("verification_status", "UNVERIFIED"),
            "source_review_decision": reviews_by_source[source_id]["decision"] if source_id in reviews_by_source else "UNREVIEWED",
        })
        if source["title"] not in item["references"]:
            item["references"].append(source["title"])

    claims = list(grouped.values())[:max_claims]
    claim_reviews = latest_claim_reviews(store, [item["claim_id"] for item in claims])
    for item in claims:
        review = claim_reviews.get(item["claim_id"])
        item["claim_review"] = review
        item["claim_review_decision"] = review["decision"] if review else "UNREVIEWED"
        item["evidence"].sort(key=lambda entry: (entry["source_title"], entry["evidence_id"]))
        item["references"].sort()
    # A rejected or stale human decision removes the claim from script context.
    claims = [
        item for item in claims
        if item["claim_review_decision"] not in {"REJECTED", "STALE_REVIEW"}
    ]
    sources = sorted(
        [item for item in source_map.values()
         if any(item["source_id"] in {e["source_id"] for e in claim["evidence"]} for claim in claims)],
        key=lambda item: (item["title"], item["source_id"]),
    )
    allowed_references = sorted({
        reference
        for claim in claims
        for reference in claim["references"]
    })
    canonical = json.dumps({
        "editorial_profile_id": profile.profile_id,
        "topic": topic,
        "claims": claims,
        "sources": sources,
    }, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    review_decisions = {source.get("source_review_decision", "UNREVIEWED") for source in sources}
    source_review_gate = "PASS" if review_decisions and review_decisions == {"VERIFIED"} else "PENDING"
    claim_review_decisions = {item["claim_review_decision"] for item in claims}
    claim_review_gate = (
        "PASS" if claim_review_decisions and claim_review_decisions == {"APPROVED"}
        else "PENDING"
    )
    script_release_gate = (
        "PASS" if source_review_gate == "PASS" and claim_review_gate == "PASS"
        else "PENDING"
    )
    return {
        "status": "PASS" if claims else "BLOCKED",
        "source_review_gate": source_review_gate,
        "claim_review_gate": claim_review_gate,
        "script_release_gate": script_release_gate,
        "reason": None if claims else "nenhuma afirmação com suporte direto foi encontrada para o tema",
        "editorial_profile_id": profile.profile_id,
        "topic": topic,
        "claims": claims,
        "allowed_references": allowed_references,
        "sources": sources,
        "context_sha256": hashlib.sha256(canonical.encode("utf-8")).hexdigest(),
        "pending_human_review": True,
    }


def build_script_research_manifest(sections: list[dict], context: dict) -> dict:
    """Create the script's traceability manifest without relying on LLM output."""
    if not isinstance(sections, list) or not isinstance(context, dict):
        raise ResearchScriptError("seções ou contexto de pesquisa inválidos")
    by_id = {item["claim_id"]: item for item in context.get("claims", [])}
    requested_ids: set[str] = set()
    for section in sections:
        if not isinstance(section, dict):
            raise ResearchScriptError("seção do roteiro inválida")
        claim_ids = section.get("claim_ids", [])
        if not isinstance(claim_ids, list) or not claim_ids or any(
            not isinstance(claim_id, str) or not claim_id.strip()
            for claim_id in claim_ids
        ):
            raise ResearchScriptError(
                "cada seção precisa de ao menos um claim_id válido"
            )
        requested_ids.update(claim_ids)
    unknown_ids = requested_ids - set(by_id)
    if unknown_ids:
        raise ResearchScriptError(
            "roteiro referencia afirmações ausentes ou não autorizadas: "
            + ", ".join(sorted(unknown_ids))
        )
    used_ids = sorted(requested_ids)
    used_claims = [by_id[claim_id] for claim_id in used_ids]
    for claim in used_claims:
        evidence_items = claim.get("evidence")
        if not isinstance(evidence_items, list) or not evidence_items:
            raise ResearchScriptError(
                f"afirmação {claim['claim_id']} não possui evidência vinculada"
            )
        for evidence in evidence_items:
            if not isinstance(evidence, dict) or not all(
                isinstance(evidence.get(field), str) and evidence[field].strip()
                for field in ("evidence_id", "source_id", "excerpt_sha256")
            ):
                raise ResearchScriptError(
                    f"afirmação {claim['claim_id']} possui evidência sem proveniência íntegra"
                )
    used_sources = sorted({
        evidence["source_id"]
        for claim in used_claims
        for evidence in claim["evidence"]
    })
    source_by_id = {item["source_id"]: item for item in context.get("sources", [])}
    missing_source_ids = set(used_sources) - set(source_by_id)
    if missing_source_ids:
        raise ResearchScriptError(
            "afirmações referenciam fontes ausentes no contexto: "
            + ", ".join(sorted(missing_source_ids))
        )
    for claim in used_claims:
        if claim.get("editorial_profile_id") != context.get("editorial_profile_id"):
            raise ResearchScriptError(
                f"afirmação {claim['claim_id']} pertence a outro perfil editorial"
            )
        for evidence in claim["evidence"]:
            source = source_by_id[evidence["source_id"]]
            if source.get("source_id") != evidence["source_id"]:
                raise ResearchScriptError("identificador da fonte diverge da evidência")
    used_source_records = [source_by_id[source_id] for source_id in used_sources]
    source_review_gate = (
        "PASS"
        if used_source_records and all(
            source.get("source_review_decision") == "VERIFIED"
            and isinstance(source.get("source_review"), dict)
            and source["source_review"].get("decision") == "VERIFIED"
            for source in used_source_records
        )
        else "PENDING"
    )
    claim_review_gate = (
        "PASS"
        if used_claims and all(
            claim.get("claim_review_decision") == "APPROVED"
            and isinstance(claim.get("claim_review"), dict)
            and claim["claim_review"].get("decision") == "APPROVED"
            for claim in used_claims
        )
        else "PENDING"
    )
    script_release_gate = (
        "PASS"
        if source_review_gate == "PASS" and claim_review_gate == "PASS"
        else "PENDING"
    )
    return {
        "schema_version": "biblr.script_research_manifest.v1",
        "editorial_profile_id": context["editorial_profile_id"],
        "context_sha256": context["context_sha256"],
        "pending_human_review": script_release_gate != "PASS",
        "source_review_gate": source_review_gate,
        "claim_review_gate": claim_review_gate,
        "script_release_gate": script_release_gate,
        "claim_ids": used_ids,
        "source_ids": used_sources,
        "claims": [
            {
                "claim_id": claim["claim_id"],
                "text": claim["text"],
                "claim_type": claim["claim_type"],
                "claim_review": claim.get("claim_review"),
                "claim_review_decision": claim.get("claim_review_decision", "UNREVIEWED"),
                "evidence_ids": sorted({item["evidence_id"] for item in claim["evidence"]}),
                "evidence": [
                    {
                        "evidence_id": item["evidence_id"],
                        "source_id": item["source_id"],
                        "source_title": item["source_title"],
                        "canonical_url": item.get("canonical_url"),
                        "locator": item["locator"],
                        "excerpt_preview": item["excerpt"][:1000],
                        "excerpt_sha256": item["excerpt_sha256"],
                        "support_status": item["support_status"],
                        "assessment_id": item["assessment_id"],
                        "review_status": item["review_status"],
                        "source_verification_status": item["source_verification_status"],
                        "source_review_decision": item.get("source_review_decision", "UNREVIEWED"),
                    }
                    for item in claim["evidence"]
                ],
                "references": claim["references"],
            }
            for claim in used_claims
        ],
        "sources": [source_by_id[source_id] for source_id in used_sources],
    }
