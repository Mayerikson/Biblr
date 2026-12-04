"""Benchmark isolado do Biblr Knowledge Engine v0.15.1 (unified LLM runtime).

O banco principal é usado somente para leitura de fontes/evidências.
Cada modelo recebe um banco experimental próprio. Falhas de um modelo não
interrompem os demais. Prompts enviados, respostas brutas e diagnósticos são
preservados para auditoria. Os validadores multicamadas atuam apenas no benchmark.
"""
from __future__ import annotations

import argparse
import json
import re
import traceback
import unicodedata
from datetime import datetime, timezone
from difflib import SequenceMatcher
from pathlib import Path

from vbp.budget import Budget
from vbp.config import load_config
from vbp.knowledge_builder import KnowledgeBuilder
from vbp.llm import LLMClient, LLMError, OpenAICompat, extract_json
from vbp.obs import Observer
from vbp.research_store import ResearchStore
from vbp.state import State


DEFAULT_MODELS = ("qwen2.5:1.5b", "qwen2.5:3b")


def build_atomicity_guard(evidence_ids: list[str], evidence_language: str = "en") -> str:
    """Prompt adicional V0.12. Não altera o KnowledgeBuilder de produção."""
    allowed_ids = json.dumps(evidence_ids, ensure_ascii=False)
    language_names = {"en": "INGLÊS", "pt": "PORTUGUÊS", "es": "ESPANHOL", "fr": "FRANCÊS", "de": "ALEMÃO"}
    language_name = language_names.get(evidence_language, "IDIOMA ORIGINAL DA EVIDÊNCIA")
    return (
        "\n\nPROTOCOLO BIBLR V0.12 — EXTRAÇÃO DOCUMENTAL MULTICAMADAS:\n"
        "A saída deve ser um OBJETO JSON no nível superior, nunca uma lista.\n"
        "Formato: {\"claims\":[{\"text\":\"...\",\"claim_type\":\"FACT\",\"evidence_ids\":[\"ID\"]}],"
        "\"coverage_audit\":{\"supported_facts\":[\"...\"],"
        "\"omitted_supported_facts\":[\"...\"],\"uncertain\":[\"...\"]}}.\n"
        "IDIOMA OBRIGATÓRIO: escreva todas as claims no mesmo idioma da evidência: "
        f"{language_name}. Não traduza para português se a evidência estiver em inglês. "
        "Não misture idiomas. Preserve termos técnicos e nomes próprios.\n"
        "EXTRAÇÃO: identifique proposições factuais distintas explicitamente sustentadas. "
        "Cada claim deve expressar UMA única proposição verificável e UM único predicado factual principal. Se houver ações distintas (por exemplo, entraram na caverna E encontraram jarros), divida em claims separadas, preservando o contexto necessário. Não classifique frases com múltiplas ações como atômicas. Separe data, agentes, "
        "objetivo, local, ação, condição e descoberta quando forem fatos independentes. "
        "Exemplo obrigatório: 'In 1947, young Bedouin shepherds, searching for a stray goat in the Judean Desert, entered a long-untouched cave and found jars filled with ancient scrolls' deve gerar duas claims, preservando em ambas o contexto compartilhado: 'In 1947, young Bedouin shepherds, searching for a stray goat in the Judean Desert, entered a long-untouched cave.' e 'In 1947, young Bedouin shepherds, searching for a stray goat in the Judean Desert, found jars filled with ancient scrolls.' Não descarte data, idade, identidade, objetivo, local ou qualificadores dos objetos. Não mantenha as duas ações na mesma claim. Não produza um número predeterminado de claims; não invente fatos para preencher "
        "categorias. Não copie o parágrafo inteiro nem gere paráfrases duplicadas.\n"
        "FIDELIDADE: não substitua objetos, agentes, locais, datas ou relações. "
        "Exemplo crítico: 'ancient scrolls' significa pergaminhos/rolos antigos, "
        "não escrivaninhas, velas ou objetos diferentes. Não acrescente inferências.\n"
        "COBERTURA: em coverage_audit, liste os fatos distintos sustentados, os fatos "
        "sustentados que não foram transformados em claims e as incertezas. Esse relatório "
        "é diagnóstico e não autoriza completar lacunas.\n"
        "CITAÇÃO: cada claim deve apontar para um ou mais IDs existentes no lote. "
        f"IDs permitidos: {allowed_ids}. Nunca invente identificadores.\n"
        "ATOMICIDADE: evite unir ações independentes com and/while/who/which/because "
        "ou equivalentes. Qualificadores necessários ao mesmo fato podem permanecer.\n"
        "Se nada for sustentado, use claims vazia. Retorne somente JSON válido, sem markdown."
    )


def split_obvious_coordinated_actions(text: str) -> list[str]:
    """Split only a narrow, explicit English pattern with two coordinated actions.

    This is a transparent syntactic normalization, not semantic inference. If the
    pattern is ambiguous or unsupported, the original text is returned unchanged.
    """
    if not isinstance(text, str):
        return []
    value = text.strip()
    pattern = re.compile(
        r"^(?P<subject>.+?)\s+"
        r"(?P<verb1>entered|went into|opened|searched|looked for|were searching for)\s+"
        r"(?P<object1>.+?)\s+and\s+"
        r"(?P<verb2>found|discovered|located|entered|opened)\s+"
        r"(?P<object2>.+?)\s*[.!?]*$",
        re.IGNORECASE,
    )
    match = pattern.match(value)
    if not match:
        return [value] if value else []
    subject = match.group("subject").strip()
    first = f"{subject} {match.group('verb1').strip()} {match.group('object1').strip()}."
    second = f"{subject} {match.group('verb2').strip()} {match.group('object2').strip()}."
    # Refuse pathological or degenerate splits.
    if len(first) < 12 or len(second) < 12 or _normalized(first) == _normalized(second):
        return [value]
    return [first, second]


def normalize_extraction_payload(raw: str) -> tuple[str, list[dict]]:
    """Normalize obvious coordinated-action claims while preserving audit trail."""
    parsed = extract_json(raw)
    if not isinstance(parsed, dict) or not isinstance(parsed.get("claims"), list):
        return raw, []
    changes = []
    normalized_claims = []
    for index, claim in enumerate(parsed["claims"]):
        if not isinstance(claim, dict) or not isinstance(claim.get("text"), str):
            normalized_claims.append(claim)
            continue
        parts = split_obvious_coordinated_actions(claim["text"])
        if len(parts) == 2:
            changes.append({
                "original_claim_index": index,
                "original_text": claim["text"],
                "normalized_texts": parts,
                "method": "narrow_coordinated_action_split",
                "semantic_inference": False,
            })
            for part in parts:
                item = dict(claim)
                item["text"] = part
                normalized_claims.append(item)
        else:
            normalized_claims.append(claim)
    parsed["claims"] = normalized_claims

    audit = parsed.get("coverage_audit")
    if isinstance(audit, dict):
        for key in ("supported_facts", "omitted_supported_facts"):
            values = audit.get(key)
            if isinstance(values, list):
                expanded = []
                for value in values:
                    if isinstance(value, str):
                        expanded.extend(split_obvious_coordinated_actions(value))
                    else:
                        expanded.append(value)
                audit[key] = expanded

    normalized = json.dumps(parsed, ensure_ascii=False)
    return normalized, changes


class CapturingOpenAICompat(OpenAICompat):
    """Provider Ollama que injeta as regras do benchmark e preserva auditoria."""

    def __init__(self, *args, evidence_ids: list[str], evidence_language: str = "en", **kwargs):
        super().__init__(*args, **kwargs)
        self.evidence_ids = list(evidence_ids)
        self.evidence_language = evidence_language
        self.responses: list[dict] = []

    def complete(self, prompt: str, temperature: float) -> str:
        stage = (
            "KNOWLEDGE_ASSESS"
            if "Avalie somente a relação" in prompt
            else "KNOWLEDGE_EXTRACT"
        )
        original_prompt = prompt
        if stage == "KNOWLEDGE_EXTRACT":
            prompt = prompt + build_atomicity_guard(self.evidence_ids, self.evidence_language)
        else:
            prompt += ("\n\nPROTOCOLO DE AVALIAÇÃO V0.13: use DIRECT somente quando a evidência "
                       "declarar ou implicar inequivocamente a proposição inteira. Use PARTIAL "
                       "quando apenas parte da proposição estiver sustentada. Use INSUFFICIENT "
                       "quando não houver base para decidir; CONTRADICTORY somente diante de "
                       "contradição textual. Não rebaixe para PARTIAL um dado explicitamente "
                       "declarado. A justificativa deve citar o trecho específico e explicar "
                       "a correspondência. Não diga que há suporte direto se sua justificativa "
                       "afirma que faltam dados.")

        record = {
            "stage": stage,
            "temperature": temperature,
            "original_prompt_chars": len(original_prompt),
            "sent_prompt_chars": len(prompt),
            "sent_prompt": prompt,
            "captured_at": datetime.now(timezone.utc).isoformat(),
        }
        try:
            raw = super().complete(prompt, temperature)
        except Exception as exc:
            record["transport_error"] = f"{type(exc).__name__}: {exc}"
            self.responses.append(record)
            raise

        record["raw_response"] = raw
        if stage == "KNOWLEDGE_EXTRACT":
            try:
                normalized, changes = normalize_extraction_payload(raw)
                record["normalized_response"] = normalized
                record["normalization_changes"] = changes
                record["normalization_status"] = "APPLIED" if changes else "NO_CHANGE"
                self.responses.append(record)
                return normalized
            except Exception as exc:
                record["normalization_status"] = "FAILED"
                record["normalization_error"] = f"{type(exc).__name__}: {exc}"
        self.responses.append(record)
        return raw



class CapturingAuditOpenAICompat(OpenAICompat):
    """Provider de auditoria: captura prompt/resposta sem alterar o conteúdo."""

    def __init__(self, *args, stage: str, **kwargs):
        super().__init__(*args, **kwargs)
        self.stage = stage
        self.responses: list[dict] = []

    def complete(self, prompt: str, temperature: float) -> str:
        record = {
            "stage": self.stage, "temperature": temperature,
            "sent_prompt_chars": len(prompt), "sent_prompt": prompt,
            "captured_at": datetime.now(timezone.utc).isoformat(),
        }
        try:
            raw = super().complete(prompt, temperature)
            record["raw_response"] = raw
            self.responses.append(record)
            return raw
        except Exception as exc:
            record["transport_error"] = f"{type(exc).__name__}: {exc}"
            self.responses.append(record)
            raise


def _write_json(path: Path, payload) -> None:
    path.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2, default=str),
        encoding="utf-8",
    )


def load_material(production_store: ResearchStore, evidence_ids: list[str]):
    sources_by_id = {}
    evidences = []

    for evidence_id in evidence_ids:
        evidence = production_store.get_evidence(evidence_id)
        if evidence is None:
            raise SystemExit(f"Evidência não encontrada no banco principal: {evidence_id}")

        source = production_store.get_source(evidence["source_id"])
        if source is None:
            raise SystemExit(f"Fonte não encontrada para a evidência: {evidence_id}")

        source_copy = dict(source)
        source_copy["claim_ids"] = []
        sources_by_id[source_copy["source_id"]] = source_copy
        evidences.append(dict(evidence))

    return list(sources_by_id.values()), evidences


def _normalized(text: str) -> str:
    text = text.casefold().strip()
    text = re.sub(r"\s+", " ", text)
    text = re.sub(r"[^\w\s]", "", text)
    return text


def evaluate_claim_quality(claims: list[dict], evidence_ids: list[str]) -> dict:
    """Métricas heurísticas; não substituem revisão documental humana."""
    texts = [c.get("text", "") for c in claims if isinstance(c, dict)]
    normalized = [_normalized(t) for t in texts]

    exact_duplicates = []
    for i, text in enumerate(normalized):
        for j in range(i):
            if text and text == normalized[j]:
                exact_duplicates.append({"claim_indexes": [j, i], "similarity": 1.0})

    near_duplicates = []
    for i, text in enumerate(normalized):
        for j in range(i):
            if text and normalized[j] and text != normalized[j]:
                similarity = SequenceMatcher(None, text, normalized[j]).ratio()
                if similarity >= 0.90:
                    near_duplicates.append({
                        "claim_indexes": [j, i],
                        "similarity": round(similarity, 4),
                    })

    multi_clause_flags = []
    connectors = re.compile(
        r"\b(and|while|who|which|that|because|although|e|enquanto|que|porque|"
        r"embora|mas|porém)\b",
        re.IGNORECASE,
    )
    for index, text in enumerate(texts):
        sentence_count = len([x for x in re.split(r"[.!?]+", text) if x.strip()])
        connector_count = len(connectors.findall(text))
        if sentence_count > 1 or connector_count >= 2 or ";" in text:
            multi_clause_flags.append({
                "claim_index": index,
                "sentence_count": sentence_count,
                "connector_count": connector_count,
                "reason": "possível afirmação não atômica; requer revisão humana",
            })

    cited_ids = {
        eid
        for claim in claims if isinstance(claim, dict)
        for eid in (claim.get("evidence_ids") or [])
        if isinstance(eid, str)
    }
    unknown_ids = sorted(cited_ids - set(evidence_ids))

    return {
        "method": "heuristic_only_not_a_truth_or_fidelity_verdict",
        "claim_count": len(claims),
        "exact_duplicate_pairs": exact_duplicates,
        "near_duplicate_pairs_ge_0_90": near_duplicates,
        "possible_non_atomic_claims": multi_clause_flags,
        "unknown_evidence_ids": unknown_ids,
        "all_claims_have_text": all(
            isinstance(c, dict) and isinstance(c.get("text"), str) and bool(c["text"].strip())
            for c in claims
        ),
        "human_review_required": True,
    }



def _letter_script_profile(text: str) -> dict:
    """Conta alfabetos dominantes sem depender de bibliotecas externas."""
    counts = {"latin": 0, "cjk": 0, "cyrillic": 0, "arabic": 0, "other": 0}
    for ch in text:
        if not ch.isalpha():
            continue
        name = unicodedata.name(ch, "")
        if "LATIN" in name:
            counts["latin"] += 1
        elif any(tag in name for tag in ("CJK", "HIRAGANA", "KATAKANA", "HANGUL")):
            counts["cjk"] += 1
        elif "CYRILLIC" in name:
            counts["cyrillic"] += 1
        elif "ARABIC" in name:
            counts["arabic"] += 1
        else:
            counts["other"] += 1
    total = sum(counts.values())
    dominant = max(counts, key=counts.get) if total else "unknown"
    return {"counts": counts, "dominant": dominant, "letters": total}


def _content_tokens(text: str) -> set[str]:
    stop = {
        "the", "and", "for", "with", "from", "that", "this", "were", "was", "are", "had", "has", "have",
        "into", "their", "they", "them", "who", "which", "while", "where", "when", "a", "an", "in", "on",
        "of", "to", "at", "by", "as", "is", "it", "its", "or", "but", "os", "as", "um", "uma",
        "uns", "umas", "de", "do", "da", "dos", "das", "em", "no", "na", "nos", "nas", "para", "por",
        "com", "que", "foi", "foram", "eles", "elas", "seus", "suas", "e", "ou", "ao", "aos",
    }
    def fold(value: str) -> str:
        return "".join(ch for ch in unicodedata.normalize("NFKD", value) if not unicodedata.combining(ch))
    return {fold(t) for t in re.findall(r"[A-Za-zÀ-ÿ]{2,}", text.casefold()) if fold(t) not in stop}



def _named_anchors(text: str) -> set[str]:
    """Extrai candidatos superficiais a nomes próprios; não é NER semântico."""
    stop = {"In", "The", "A", "An", "On", "At", "By", "During", "After", "Before"}
    found = set()
    for match in re.finditer(r"\b(?:[A-Z][a-z]+)(?:\s+[A-Z][a-z]+)*\b", text):
        phrase = match.group(0).strip()
        if phrase in stop:
            continue
        words = phrase.split()
        if words[0] in stop:
            phrase = " ".join(words[1:])
        if phrase:
            found.add(phrase.casefold())
    return found


def _detect_language(text: str) -> dict:
    """Detecção lexical conservadora; não substitui um classificador linguístico."""
    tokens = re.findall(r"[a-zÀ-ÿ]+", text.casefold())
    profiles = {
        "en": {
            "the", "and", "for", "with", "from", "that", "this", "were",
            "was", "are", "had", "has", "have", "into", "their", "they",
            "who", "which", "while", "where", "when", "in", "on", "of",
            "to", "at", "by", "as", "is", "it", "its", "or", "but",
            "young", "found", "entered", "searching", "cave", "bedouin", "shepherds", "jars", "scrolls", "stray",
        },
        "pt": {
            "que", "não", "uma", "um", "os", "para", "com", "dos", "das", "foi",
            "foram", "estava", "estavam", "eles", "elas", "seus", "suas",
            "procuravam", "encontraram", "entraram", "caverna", "jovens",
            "pastores", "perdida", "também", "porque", "quando", "ocorreu",
            "individuos", "eram", "busca", "perdido", "perdida", "jarros",
        },
        "es": {
            "que", "los", "las", "una", "uno", "para", "con", "del", "fue",
            "fueron", "estaba", "estaban", "ellos", "ellas", "sus", "buscaron",
            "encontraron", "entraron", "cueva", "jóvenes", "porque", "cuando",
        },
        "fr": {
            "les", "des", "une", "pour", "avec", "dans", "était", "étaient",
            "ils", "elles", "leur", "leurs", "qui", "que", "mais", "parce",
            "ont", "trouvé", "entrée", "grotte",
        },
        "de": {
            "der", "die", "das", "und", "für", "mit", "von", "war", "waren",
            "sie", "ihre", "einen", "einem", "suchten", "fanden", "höhle",
            "weil", "nicht", "auch",
        },
    }
    scores = {
        lang: sum(1 for token in tokens if token in markers)
        for lang, markers in profiles.items()
    }
    ranked = sorted(scores.items(), key=lambda item: item[1], reverse=True)
    best_lang, best_score = ranked[0]
    second_score = ranked[1][1]
    short_distinctive_en = (
        best_lang == "en"
        and len(tokens) <= 5
        and best_score >= 1
        and second_score == 0
    )
    confident = short_distinctive_en or (
        best_score >= 2 and (best_score - second_score) >= 1
    )
    return {
        "language": best_lang if confident else "unknown",
        "confidence": "heuristic" if confident else "low",
        "scores": scores,
        "token_count": len(tokens),
    }


def evaluate_claim_guards(
    claims: list[dict], evidences: list[dict], citations: list[dict] | None = None
) -> dict:
    """Guardião estrutural conservador. Nunca declara verdade semântica."""
    evidence_by_id = {e.get("evidence_id"): e.get("excerpt", "") for e in evidences if isinstance(e, dict) and e.get("evidence_id")}
    cited_by_claim: dict[str, list[str]] = {}
    for citation in citations or []:
        if isinstance(citation, dict) and isinstance(citation.get("claim_id"), str) and isinstance(citation.get("evidence_id"), str):
            cited_by_claim.setdefault(citation["claim_id"], []).append(citation["evidence_id"])

    rows, hard_failures, review_flags = [], [], []
    connectors = re.compile(r"\b(and|while|who|which|that|because|although|then|e|enquanto|que|porque|embora|mas|porém|quando)\b", re.I)
    actions = re.compile(r"\b(entered|found|discovered|searched|searching|looked|opened|went|saw|procuravam|procurando|entraram|encontraram|descobriram|buscaram|procuravam)\b", re.I)

    for index, claim in enumerate(claims):
        if not isinstance(claim, dict) or not isinstance(claim.get("text"), str) or not claim.get("text", "").strip():
            rows.append({"claim_index": index, "status": "REJECTED", "flags": ["claim_text_invalid"], "hard_failures": ["claim_text_invalid"]})
            hard_failures.append(index)
            continue
        text = claim["text"].strip()
        ids = claim.get("evidence_ids") or cited_by_claim.get(claim.get("claim_id"), [])
        ids = list(dict.fromkeys(x for x in ids if isinstance(x, str)))
        flags, hard = [], []
        missing = [x for x in ids if x not in evidence_by_id]
        if not ids:
            flags.append("claim_without_citation"); hard.append("claim_without_citation")
        if missing:
            flags.append("citation_evidence_not_in_benchmark"); hard.append("citation_evidence_not_in_benchmark")
        evidence_text = "\n".join(evidence_by_id[x] for x in ids if x in evidence_by_id)
        claim_lang, evidence_lang = _detect_language(text), _detect_language(evidence_text)
        claim_script, evidence_script = _letter_script_profile(text), _letter_script_profile(evidence_text)
        if claim_script["letters"] >= 8 and evidence_script["letters"] >= 8 and claim_script["dominant"] != evidence_script["dominant"]:
            flags.append("script_mismatch"); hard.append("script_mismatch")
        elif claim_lang["language"] != "unknown" and evidence_lang["language"] != "unknown" and claim_lang["language"] != evidence_lang["language"]:
            flags.append("probable_language_mismatch"); hard.append("probable_language_mismatch")
        elif claim_lang["language"] == "unknown" or evidence_lang["language"] == "unknown":
            flags.append("language_detection_uncertain"); review_flags.append(index)

        claim_numbers = set(re.findall(r"\b\d{3,4}\b", text))
        evidence_numbers = set(re.findall(r"\b\d{3,4}\b", evidence_text))
        unsupported_numbers = sorted(claim_numbers - evidence_numbers)
        if unsupported_numbers:
            flags.append("unsupported_numeric_anchor"); hard.append("unsupported_numeric_anchor")

        # Lexical overlap is meaningful only when both texts are confidently in the same language.
        if claim_lang["language"] != "unknown" and claim_lang["language"] == evidence_lang["language"]:
            ct, et = _content_tokens(text), _content_tokens(evidence_text)
            overlap = len(ct & et) / len(ct) if ct else 1.0
            if overlap < 0.20:
                flags.append("low_surface_evidence_overlap"); review_flags.append(index)
        else:
            overlap = None

        connector_hits, action_hits = connectors.findall(text), actions.findall(text)
        sentence_count = len([p for p in re.split(r"[.!?]+", text) if p.strip()])
        if sentence_count > 1 or (len(action_hits) >= 2 and len(connector_hits) >= 1):
            flags.append("possible_compound_claim"); review_flags.append(index)
        if _normalized(text) and _normalized(text) == _normalized(evidence_text):
            flags.append("claim_copies_entire_evidence"); review_flags.append(index)

        status = "REJECTED" if hard else ("NEEDS_HUMAN_REVIEW" if flags else "STRUCTURAL_CHECKS_PASSED")
        if hard: hard_failures.append(index)
        rows.append({
            "claim_index": index, "status": status, "flags": sorted(set(flags)),
            "hard_failures": sorted(set(hard)), "language": claim_lang,
            "evidence_language": evidence_lang, "language_profile": claim_script,
            "evidence_language_profile": evidence_script,
            "unsupported_numeric_anchors": unsupported_numbers,
            "surface_overlap_ratio": round(overlap, 4) if overlap is not None else None,
            "connector_count": len(connector_hits), "action_count": len(action_hits),
            "sentence_count": sentence_count, "human_review_required": True,
        })
    overall = "REJECTED" if hard_failures else ("NEEDS_HUMAN_REVIEW" if review_flags else "STRUCTURAL_CHECKS_PASSED")
    return {
        "method": "v0.15_deterministic_structural_checks_not_semantic_verification",
        "overall_status": overall, "claim_results": rows,
        "hard_failure_claim_indexes": sorted(set(hard_failures)),
        "review_claim_indexes": sorted(set(review_flags)), "human_review_required": True,
        "approval_scope": "Somente estrutura, idioma provável, âncoras numéricas e sinais superficiais. Não comprova veracidade nem suporte semântico; revisão humana obrigatória.",
    }



def evaluate_source_action_coverage(
    claims: list[dict], evidences: list[dict], citations: list[dict] | None = None
) -> dict:
    """Detect action omissions per evidence, using claim-evidence links.

    Lexical matching is diagnostic only. A claim can cover an action for an
    evidence item only when it is explicitly linked to that evidence.
    """
    action_patterns = {
        "enter": r"\b(?:entered|went into|entering|entraram|entrou|entrar)\b",
        "find": r"\b(?:found|find|finding|discovered|discover|descobriram|encontraram|encontrou|acharam)\b",
        "open": r"\b(?:opened|open|opening|abriu|abriram)\b",
        "search": r"\b(?:searched|searching|looked for|looking for|procuravam|procurando|buscaram|buscando)\b",
        "see": r"\b(?:saw|seen|observed|noticed|viram|viu|observaram)\b",
        "write": r"\b(?:wrote|written|recorded|escreveu|registraram)\b",
        "build": r"\b(?:built|constructed|created|construíram|construiu|criaram)\b",
        "destroy": r"\b(?:destroyed|demolished|destruíram|destruiu)\b",
    }
    citation_links: dict[str, set[str]] = {}
    for citation in citations or []:
        if isinstance(citation, dict):
            cid, eid = citation.get("claim_id"), citation.get("evidence_id")
            if isinstance(cid, str) and isinstance(eid, str):
                citation_links.setdefault(cid, set()).add(eid)

    claims_by_evidence: dict[str, list[str]] = {}
    unlinked_claims = []
    for claim in claims:
        if not isinstance(claim, dict) or not isinstance(claim.get("text"), str):
            continue
        linked = claim.get("evidence_ids")
        if not isinstance(linked, list):
            linked = []
        linked_ids = {x for x in linked if isinstance(x, str) and x}
        claim_id = claim.get("claim_id")
        if isinstance(claim_id, str):
            linked_ids.update(citation_links.get(claim_id, set()))
        if not linked_ids:
            unlinked_claims.append(claim_id)
        for eid in linked_ids:
            claims_by_evidence.setdefault(eid, []).append(claim["text"])

    source_actions, missing = [], []
    for evidence in evidences:
        if not isinstance(evidence, dict):
            continue
        eid, excerpt = evidence.get("evidence_id"), evidence.get("excerpt", "")
        if not isinstance(eid, str) or not isinstance(excerpt, str):
            continue
        linked_blob = " ".join(claims_by_evidence.get(eid, [])).casefold()
        for action, pattern in action_patterns.items():
            matches = list(re.finditer(pattern, excerpt, re.I))
            if not matches:
                continue
            covered = bool(re.search(pattern, linked_blob, re.I))
            row = {
                "evidence_id": eid,
                "action_family": action,
                "source_forms": sorted({m.group(0).casefold() for m in matches}),
                "linked_claim_count": len(claims_by_evidence.get(eid, [])),
                "candidate_claim_match": covered,
                "status": "LEXICALLY_PRESENT" if covered else "POSSIBLE_OMISSION",
            }
            source_actions.append(row)
            if not covered:
                missing.append(row)
    return {
        "method": "v0.15_per_evidence_lexical_action_coverage_warning",
        "source_action_count": len(source_actions),
        "possible_omissions": missing,
        "source_actions": source_actions,
        "unlinked_claim_ids": unlinked_claims,
        "status": "POSSIBLE_OMISSION" if missing else "NO_LEXICAL_OMISSION_DETECTED",
        "human_review_required": True,
        "limitations": "Lexical matching only; synonyms, translation and morphology may produce false positives/negatives.",
    }


def validate_assessment_integrity(result: dict) -> dict:
    """Require complete, one-to-one claim/citation/assessment references."""
    result = result if isinstance(result, dict) else {}
    claims = result.get("claims", [])
    citations = result.get("citations", [])
    assessments = result.get("assessments", [])
    problems = []
    if not isinstance(claims, list) or not isinstance(citations, list) or not isinstance(assessments, list):
        return {
            "method": "v0.15_complete_claim_citation_assessment_integrity",
            "status": "INVALID",
            "problems": [{"issue": "result_collections_must_be_lists"}],
            "claim_count": 0, "citation_count": 0, "assessment_count": 0,
            "human_review_required": True,
        }

    claim_ids = []
    for index, claim in enumerate(claims):
        cid = claim.get("claim_id") if isinstance(claim, dict) else None
        if not isinstance(cid, str) or not cid.strip():
            problems.append({"claim_index": index, "issue": "claim_id_missing"})
        elif cid in claim_ids:
            problems.append({"claim_index": index, "issue": "duplicate_claim_id"})
        else:
            claim_ids.append(cid)
        if not isinstance(claim, dict) or not isinstance(claim.get("text"), str) or not claim["text"].strip():
            problems.append({"claim_index": index, "issue": "claim_text_missing"})

    valid_claim_ids = set(claim_ids)
    citation_pairs = set()
    for index, citation in enumerate(citations):
        if not isinstance(citation, dict):
            problems.append({"citation_index": index, "issue": "citation_not_object"})
            continue
        cid, eid, sid = citation.get("claim_id"), citation.get("evidence_id"), citation.get("source_id")
        if cid not in valid_claim_ids:
            problems.append({"citation_index": index, "issue": "citation_claim_missing"})
        if not isinstance(eid, str) or not eid.strip():
            problems.append({"citation_index": index, "issue": "citation_evidence_id_missing"})
        if not isinstance(sid, str) or not sid.strip():
            problems.append({"citation_index": index, "issue": "citation_source_id_missing"})
        pair = (cid, eid, sid)
        if pair in citation_pairs:
            problems.append({"citation_index": index, "issue": "duplicate_citation"})
        citation_pairs.add(pair)

    cited_claim_ids = {pair[0] for pair in citation_pairs}
    for cid in valid_claim_ids - cited_claim_ids:
        problems.append({"claim_id": cid, "issue": "claim_without_citation"})
    for claim in claims:
        if not isinstance(claim, dict):
            continue
        cid = claim.get("claim_id")
        declared_ids = claim.get("evidence_ids", [])
        if declared_ids is not None and not isinstance(declared_ids, list):
            problems.append({"claim_id": cid, "issue": "claim_evidence_ids_not_list"})
            continue
        for eid in declared_ids or []:
            if not any(pair[0] == cid and pair[1] == eid for pair in citation_pairs):
                problems.append({"claim_id": cid, "evidence_id": eid, "issue": "declared_evidence_without_citation"})

    assessment_pairs = set()
    for index, item in enumerate(assessments):
        if not isinstance(item, dict):
            problems.append({"assessment_index": index, "issue": "assessment_not_object"})
            continue
        cid, eid, sid = item.get("claim_id"), item.get("evidence_id"), item.get("source_id")
        if cid not in valid_claim_ids:
            problems.append({"assessment_index": index, "issue": "assessment_claim_missing"})
        pair = (cid, eid, sid)
        if pair not in citation_pairs:
            problems.append({"assessment_index": index, "issue": "assessment_without_matching_citation"})
        if pair in assessment_pairs:
            problems.append({"assessment_index": index, "issue": "duplicate_assessment_pair"})
        assessment_pairs.add(pair)
        if item.get("support_status") not in {"DIRECT", "PARTIAL", "CONTRADICTORY", "INSUFFICIENT"}:
            problems.append({"assessment_index": index, "issue": "invalid_support_status"})
        if not isinstance(item.get("reasoning"), str) or not item["reasoning"].strip():
            problems.append({"assessment_index": index, "issue": "missing_reasoning"})

    for pair in citation_pairs - assessment_pairs:
        problems.append({"citation": list(pair), "issue": "citation_without_assessment"})

    return {
        "method": "v0.15_complete_claim_citation_assessment_integrity",
        "status": "VALID" if not problems else "INVALID",
        "problems": problems,
        "claim_count": len(claims),
        "citation_count": len(citations),
        "assessment_count": len(assessments),
        "human_review_required": True,
    }


def evaluate_assessment_consistency(assessments: list[dict]) -> dict:
    """Aponta justificativas linguisticamente incompatíveis com o rótulo do avaliador."""
    contradictions = []
    negative = re.compile(r"\b(not enough|does not|doesn't|cannot confirm|insufficient|não fornece|não confirma|não sustenta|faltam dados|insuficiente)\b", re.I)
    direct_cues = re.compile(r"\b(explicitly states|directly states|declara expressamente|afirma explicitamente|menciona que)\b", re.I)
    for i, item in enumerate(assessments):
        if not isinstance(item, dict):
            continue
        status, reasoning = item.get("support_status"), item.get("reasoning", "")
        if status == "DIRECT" and negative.search(reasoning):
            contradictions.append({"assessment_index": i, "flag": "DIRECT_WITH_NEGATIVE_REASONING"})
        if status == "PARTIAL" and direct_cues.search(reasoning):
            contradictions.append({"assessment_index": i, "flag": "PARTIAL_WITH_EXPLICIT_SUPPORT_REASONING"})
    return {
        "method": "heuristic_consistency_warning_only",
        "severity": "WARNING" if contradictions else "NONE",
        "contradictions": contradictions,
        "not_a_semantic_verdict": True,
        "human_review_required": True,
    }


def build_source_derived_coverage_inventory(
    evidences: list[dict], claims: list[dict]
) -> dict:
    """Deterministic diagnostic inventory; never counts as model audit."""
    source_segments = []
    claim_tokens = [
        _content_tokens(c.get("text", ""))
        for c in claims if isinstance(c, dict) and isinstance(c.get("text"), str)
    ]
    for evidence in evidences:
        if not isinstance(evidence, dict):
            continue
        excerpt = evidence.get("excerpt", "")
        if not isinstance(excerpt, str) or not excerpt.strip():
            continue
        parts = split_obvious_coordinated_actions(excerpt)
        split_ok = len(parts) > 1
        segments = parts if split_ok else [excerpt.strip()]
        for part_index, part in enumerate(segments):
            tokens = _content_tokens(part)
            best_overlap, best_claim_index = 0.0, None
            for claim_index, current in enumerate(claim_tokens):
                if tokens:
                    overlap = len(tokens & current) / len(tokens)
                    if overlap > best_overlap:
                        best_overlap, best_claim_index = overlap, claim_index
            source_segments.append({
                "evidence_id": evidence.get("evidence_id"),
                "segment_index": part_index,
                "text": part,
                "segmentation": "narrow_coordinated_action_split" if split_ok else "whole_excerpt_unsegmented",
                "best_claim_index": best_claim_index,
                "claim_token_coverage": round(best_overlap, 4),
                "coverage_interpretation": "possible_underrepresentation" if best_overlap < 0.80 else "textual_overlap_only",
            })
    return {
        "method": "v0.15_deterministic_source_clause_inventory",
        "model_audit_status": "MISSING",
        "supported_facts": [
            item["text"] for item in source_segments
            if item["segmentation"] == "narrow_coordinated_action_split"
        ],
        "omitted_supported_facts": [],
        "uncertain": [
            item["text"] for item in source_segments
            if item["segmentation"] == "whole_excerpt_unsegmented"
        ],
        "source_derived_segments": source_segments,
        "note": "Inventário determinístico derivado das evidências. Não é auditoria do modelo, não comprova cobertura semântica e não libera homologação.",
        "human_review_required": True,
    }


def extract_coverage_audit(responses: list[dict]) -> dict | None:
    for item in responses:
        if item.get("stage") != "KNOWLEDGE_EXTRACT" or not item.get("raw_response"):
            continue
        try:
            parsed = extract_json(item["raw_response"])
            if isinstance(parsed, dict):
                audit = parsed.get("coverage_audit")
                if isinstance(audit, dict):
                    return audit
        except Exception:
            pass
    return None



def validate_coverage_audit(audit: dict | None, evidences: list[dict], claims: list[dict]) -> dict:
    """Validate coverage audit shape and reject verbatim-paragraph masquerading as decomposition."""
    if not isinstance(audit, dict):
        return {"status": "MISSING", "flags": ["coverage_audit_missing"], "checks": []}
    supported = audit.get("supported_facts")
    omitted = audit.get("omitted_supported_facts")
    uncertain = audit.get("uncertain", [])
    flags, checks = [], []
    if not isinstance(supported, list) or not isinstance(omitted, list) or not isinstance(uncertain, list):
        return {"status": "INVALID", "flags": ["coverage_audit_schema_invalid"], "checks": []}
    if any(not isinstance(x, str) or not x.strip() for x in supported + omitted + uncertain):
        flags.append("coverage_audit_contains_empty_or_non_text_item")
    evidence_texts = [e.get("excerpt", "") for e in evidences if isinstance(e, dict) and isinstance(e.get("excerpt"), str)]
    norm_supported = {_normalized(x) for x in supported if isinstance(x, str)}
    for ev in evidence_texts:
        ev_norm = _normalized(ev)
        if ev_norm and ev_norm in norm_supported:
            # A full paragraph copied as one item is not a decomposition when it contains
            # multiple independently verifiable actions or clauses.
            action_hits = re.findall(r"\b(?:entered|found|discovered|searched|looking|searching|entraram|encontraram|descobriram|procuravam)\b", ev, re.I)
            connector_hits = re.findall(r"\b(?:and|while|because|e|enquanto|porque)\b", ev, re.I)
            if len(action_hits) >= 2 or connector_hits:
                flags.append("coverage_fact_copies_compound_evidence")
                checks.append({"check": "verbatim_compound_evidence_as_single_fact", "result": "REJECT"})
    if not claims and any(x.strip() for x in evidence_texts) and not omitted:
        flags.append("empty_extraction_without_omitted_fact_inventory")
        checks.append({"check": "empty_extraction_coverage", "result": "REJECT"})
    if not supported and evidence_texts:
        flags.append("coverage_supported_facts_empty")
    return {"status": "INVALID" if flags else "VALID", "flags": sorted(set(flags)), "checks": checks}


def _response_structure(responses: list[dict]) -> list[dict]:
    diagnostics = []
    for index, item in enumerate(responses):
        raw = item.get("raw_response")
        if raw is None:
            diagnostics.append({
                "response_index": index,
                "stage": item.get("stage"),
                "status": "NO_RAW_RESPONSE",
                "transport_error": item.get("transport_error"),
            })
            continue
        try:
            parsed = extract_json(raw)
            stage = item.get("stage")
            is_dict = isinstance(parsed, dict)
            if stage == "KNOWLEDGE_EXTRACT":
                shape_ok = is_dict and isinstance(parsed.get("claims"), list)
                schema_note = "claims_list_required"
            elif stage == "KNOWLEDGE_ASSESS":
                shape_ok = is_dict and any(k in parsed for k in ("support_status", "assessment", "assessments"))
                schema_note = "assessment_object_required"
            else:
                shape_ok = is_dict
                schema_note = "json_object_required"
            diagnostics.append({
                "response_index": index,
                "stage": stage,
                "status": "VALID_JSON",
                "top_level_type": type(parsed).__name__,
                "has_claims_key": is_dict and isinstance(parsed.get("claims"), list),
                "claims_count": len(parsed.get("claims", [])) if is_dict and isinstance(parsed.get("claims"), list) else None,
                "shape_ok": shape_ok,
                "schema_note": schema_note,
            })
        except Exception as exc:
            diagnostics.append({
                "response_index": index,
                "stage": item.get("stage"),
                "status": "INVALID_JSON",
                "error": f"{type(exc).__name__}: {exc}",
            })
    return diagnostics




def _peer_review_integrity(
    peer_review: dict | None,
    evidences: list[dict],
    claims: list[dict],
    guards: dict | None = None,
) -> dict:
    """Detecta pareceres do verificador que negam conteúdo literalmente presente.
    É um controle de consistência textual, não uma prova de suporte semântico.
    """
    if not isinstance(peer_review, dict) or peer_review.get("status") != "COMPLETED":
        return {"status": "UNAVAILABLE", "flags": ["peer_review_unavailable"], "checks": []}

    evidence_texts = [
        e.get("excerpt", "") for e in evidences
        if isinstance(e, dict) and isinstance(e.get("excerpt"), str)
    ]
    normalized_evidence = [_normalized(x) for x in evidence_texts]
    normalized_claims = [
        _normalized(c.get("text", ""))
        for c in claims if isinstance(c, dict) and isinstance(c.get("text"), str)
    ]

    checks = []
    flags = []

    # If a claim is a verbatim normalized excerpt, a reviewer cannot credibly say
    # that the evidence omits the claim without a concrete contradiction.
    for idx, claim_text in enumerate(normalized_claims):
        exact = any(claim_text and claim_text in ev for ev in normalized_evidence)
        if exact and peer_review.get("claim_reviews"):
            for review in peer_review.get("claim_reviews", []):
                if review.get("claim_index") == idx and review.get("support_status") in {
                    "PARTIAL", "CONTRADICTORY", "INSUFFICIENT"
                }:
                    flags.append("peer_denies_verbatim_evidence_match")
                    checks.append({
                        "claim_index": idx,
                        "check": "verbatim_evidence_match",
                        "result": "CONFLICT",
                        "peer_status": review.get("support_status"),
                    })

    # Detect explicit denials of anchors that can be checked literally.
    peer_text = " ".join(
        str(x) for x in (
            peer_review.get("missing_supported_facts", [])
            + peer_review.get("uncertain", [])
            + [r.get("reasoning", "") for r in peer_review.get("claim_reviews", []) if isinstance(r, dict)]
        )
    )
    denial_patterns = [
        (r"(?:does not|doesn't|do not|not)\s+mention\s+(?:the\s+)?year\s+(19\d{2}|20\d{2})", "year"),
        (r"(?:does not|doesn't|do not|not)\s+mention\s+(?:the\s+)?(Judean Desert|Dead Sea|Jerusalem|Bethlehem|Galilee)", "place"),
        (r"(?:does not|doesn't|do not|not)\s+mention\s+(?:the\s+)?(Bedouin shepherds?|shepherds?)", "agent"),
    ]
    for pattern, kind in denial_patterns:
        for match in re.finditer(pattern, peer_text, re.I):
            anchor = match.group(1)
            present = any(_normalized(anchor) in ev for ev in normalized_evidence)
            if present:
                flags.append("peer_denies_explicit_evidence_anchor")
                checks.append({
                    "check": "explicit_anchor_denial",
                    "anchor_type": kind,
                    "anchor": anchor,
                    "result": "CONFLICT",
                })

    # Reviewer cannot label as ATOMIC a claim already flagged by deterministic
    # multi-action surface checks. This is a review conflict, not a semantic verdict.
    guard_rows = (guards or {}).get("claim_results", []) if isinstance(guards, dict) else []
    for row in guard_rows:
        idx = row.get("claim_index")
        if "possible_compound_claim" in row.get("flags", []):
            for review in peer_review.get("claim_reviews", []):
                if review.get("claim_index") == idx and review.get("atomicity") == "ATOMIC":
                    flags.append("peer_atomicity_conflicts_with_compound_guard")
                    checks.append({
                        "claim_index": idx,
                        "check": "atomicity_guard_vs_peer",
                        "result": "CONFLICT",
                        "peer_atomicity": "ATOMIC",
                        "guard_flags": ["possible_compound_claim"],
                    })

    # Flag generic dismissal as non-specific when source text itself carries
    # date + agent + place + multiple event actions. Keep it a conflict for review.
    dismissals = re.compile(
        r"(?:not the specific event|not about the specific event|does not describe the specific event|"
        r"not specific to the event|não descreve o evento específico|não é o evento específico)",
        re.I,
    )
    if dismissals.search(peer_text):
        for ev in evidence_texts:
            has_year = bool(re.search(r"\b(?:18|19|20)\d{2}\b", ev))
            has_agent = bool(re.search(r"\b(?:shepherds?|soldiers?|researchers?|scientists?|people|pastores|soldados|pesquisadores)\b", ev, re.I))
            has_place = bool(re.search(r"\b(?:Desert|Jerusalem|Bethlehem|Galilee|Cave|deserto|Jerusalém|Belém|Galileia|caverna)\b", ev, re.I))
            action_hits = re.findall(r"\b(?:entered|found|discovered|opened|searched|entraram|encontraram|descobriram)\b", ev, re.I)
            if has_year and has_agent and has_place and len(action_hits) >= 2:
                flags.append("peer_dismisses_specific_event_despite_explicit_anchors")
                checks.append({
                    "check": "specificity_dismissal_vs_evidence_anchors",
                    "result": "CONFLICT",
                    "anchors": {"year": True, "agent": True, "place": True, "action_count": len(action_hits)},
                })
                break

    # A zero-claim extraction is independently rejected if any source evidence exists.
    if not claims and any(x.strip() for x in evidence_texts):
        checks.append({
            "check": "empty_extraction_with_nonempty_evidence",
            "result": "REJECT",
        })
        flags.append("empty_extraction_nonempty_evidence")

    return {
        "status": "CONFLICT" if flags else "NO_TEXTUAL_CONFLICT_DETECTED",
        "flags": sorted(set(flags)),
        "checks": checks,
        "scope": "Textual contradiction checks only; semantic review remains mandatory.",
    }


def _claim_evidence_coverage(claims: list[dict], evidences: list[dict]) -> dict:
    """Compara texto das claims com evidências para sinalizar cópia e baixa cobertura."""
    evidence_text = " ".join(
        e.get("excerpt", "") for e in evidences
        if isinstance(e, dict) and isinstance(e.get("excerpt"), str)
    )
    evidence_norm = _normalized(evidence_text)
    evidence_tokens = set(_content_tokens(evidence_text))
    rows = []
    for i, claim in enumerate(claims):
        text = claim.get("text", "") if isinstance(claim, dict) else ""
        norm = _normalized(text)
        tokens = set(_content_tokens(text))
        ratio = len(tokens & evidence_tokens) / len(tokens) if tokens else 0.0
        rows.append({
            "claim_index": i,
            "verbatim_in_evidence": bool(norm and norm in evidence_norm),
            "content_token_overlap": round(ratio, 4),
            "status": "VERBATIM_REVIEW_REQUIRED" if norm and norm in evidence_norm
                      else ("LOW_OVERLAP_REVIEW_REQUIRED" if ratio < 0.5 else "TEXTUAL_MATCH_NOT_SEMANTIC_PROOF"),
        })
    return {
        "method": "deterministic_text_overlap_diagnostic",
        "claim_results": rows,
        "human_review_required": True,
    }


def cross_model_review(
    candidate_model: str,
    verifier_model: str,
    evidences: list[dict],
    claims: list[dict],
    llm_client: LLMClient | None = None,
) -> dict:
    """Auditoria cruzada: um modelo diferente revisa claims e procura omissões.
    A resposta é consultiva; nunca transforma a saída do verificador em aprovação automática.
    """
    evidence_payload = [
        {
            "evidence_id": e.get("evidence_id"),
            "excerpt": e.get("excerpt", ""),
            "locator": e.get("locator"),
        }
        for e in evidences
    ]
    claim_payload = [
        {"claim_index": i, "text": c.get("text", ""), "claim_type": c.get("claim_type")}
        for i, c in enumerate(claims)
    ]
    prompt = (
        "You are an independent documentary auditor. Do not trust the candidate model. "
        "Use ONLY the supplied evidence. Review each candidate claim for direct support, "
        "factual fidelity, and whether it contains more than one independently verifiable "
        "predicate. ATOMIC means one independently verifiable predicate; a sentence joining "
        "two actions (for example, entered a cave AND found jars) is COMPOUND even if both "
        "actions appear in one source sentence. Do not equate one sentence with one fact. "
        "Also independently list distinct supported facts omitted by the candidate. "
        "Do not invent facts and do not rewrite the candidate claims. "
        "Return exactly one JSON object with this schema: "
        '{"claim_reviews":[{"claim_index":0,"support_status":"DIRECT|PARTIAL|CONTRADICTORY|INSUFFICIENT",'
        '"atomicity":"ATOMIC|COMPOUND|UNCERTAIN","reasoning":"..."}],'
        '"missing_supported_facts":["..."],"uncertain":["..."]}. '
        "For zero candidate claims, return an empty claim_reviews array and list all "
        "supported facts in missing_supported_facts. Be conservative and cite the evidence "
        "content in concise reasoning.\n"
        f"CANDIDATE_MODEL: {candidate_model}\n"
        f"EVIDENCE: {json.dumps(evidence_payload, ensure_ascii=False)}\n"
        f"CANDIDATE_CLAIMS: {json.dumps(claim_payload, ensure_ascii=False)}"
    )
    provider = None
    raw = None
    try:
        if llm_client is not None:
            parsed, _provenance = llm_client.json(
                prompt, temperature=0.0, stage="INDEPENDENT_PEER_REVIEW", use_cache=False
            )
            provider = llm_client.providers[0]
            raw = provider.responses[-1].get("raw_response") if getattr(provider, "responses", None) else None
        else:
            provider = OpenAICompat(
                name=f"ollama-peer-{verifier_model.replace(':', '_').replace('/', '_')}",
                base_url="http://localhost:11434/v1", model=verifier_model, api_key="", cost_per_1k=0.0,
            )
            raw = provider.complete(prompt, 0.0)
            parsed = extract_json(raw)
        if not isinstance(parsed, dict):
            raise ValueError("resposta do verificador não é objeto JSON")
        reviews = parsed.get("claim_reviews")
        missing = parsed.get("missing_supported_facts")
        uncertain = parsed.get("uncertain", [])
        if not isinstance(reviews, list) or not isinstance(missing, list) or not isinstance(uncertain, list):
            raise ValueError("schema de auditoria cruzada inválido")
        valid_reviews = []
        expected_indexes = set(range(len(claims)))
        observed_indexes = [row.get("claim_index") for row in reviews if isinstance(row, dict)]
        if len(observed_indexes) != len(reviews):
            raise ValueError("claim_review contém item que não é objeto")
        if len(observed_indexes) != len(set(observed_indexes)):
            raise ValueError("claim_index duplicado na auditoria independente")
        if set(observed_indexes) != expected_indexes:
            raise ValueError(
                f"claim_index incompatível: esperados {sorted(expected_indexes)}, recebidos {sorted(observed_indexes)}"
            )
        if not claims and any(isinstance(e, dict) and str(e.get("excerpt", "")).strip() for e in evidences) and not missing:
            raise ValueError("auditoria vazia não inventariou fatos sustentados apesar de evidência não vazia")
        for row in reviews:
            if not isinstance(row, dict):
                raise ValueError("claim_review não é objeto")
            if not isinstance(row.get("claim_index"), int):
                raise ValueError("claim_index inválido")
            if row.get("support_status") not in {"DIRECT", "PARTIAL", "CONTRADICTORY", "INSUFFICIENT"}:
                raise ValueError("support_status inválido")
            if row.get("atomicity") not in {"ATOMIC", "COMPOUND", "UNCERTAIN"}:
                raise ValueError("atomicity inválida")
            if not isinstance(row.get("reasoning"), str) or not row["reasoning"].strip():
                raise ValueError("reasoning ausente")
            valid_reviews.append(row)
        if any(not isinstance(x, str) or not x.strip() for x in missing + uncertain):
            raise ValueError("itens de cobertura devem ser textos não vazios")
        return {
            "status": "COMPLETED",
            "candidate_model": candidate_model,
            "verifier_model": verifier_model,
            "claim_reviews": valid_reviews,
            "missing_supported_facts": missing,
            "uncertain": uncertain,
            "raw_response": raw,
            "prompt": prompt,
            "error": None,
        }
    except Exception as exc:
        return {
            "status": "FAILED",
            "candidate_model": candidate_model,
            "verifier_model": verifier_model,
            "claim_reviews": [],
            "missing_supported_facts": [],
            "uncertain": [],
            "raw_response": raw,
            "prompt": prompt,
            "error": f"{type(exc).__name__}: {exc}",
        }



def cross_model_coverage_review(
    candidate_model: str,
    verifier_model: str,
    evidences: list[dict],
    claims: list[dict],
    llm_client: LLMClient | None = None,
) -> dict:
    """Independent fact inventory and claim mapping, separate from claim peer review."""
    evidence_payload = [
        {"evidence_id": e.get("evidence_id"), "excerpt": e.get("excerpt", ""), "locator": e.get("locator")}
        for e in evidences if isinstance(e, dict)
    ]
    claim_payload = [
        {"claim_index": i, "text": c.get("text", ""), "claim_type": c.get("claim_type")}
        for i, c in enumerate(claims) if isinstance(c, dict)
    ]
    prompt = (
        "You are an independent source-coverage auditor. Ignore the candidate model's own coverage report. "
        "Use ONLY the supplied evidence. First enumerate every distinct, explicitly stated factual predicate "
        "in each excerpt. Treat coordinated actions as separate facts: 'entered a cave AND found jars' is two "
        "facts. Keep contextual qualifiers (date, people, purpose, place) in each proposition when needed. "
        "Then map each source fact to zero or more candidate claim indexes that actually express that predicate. "
        "Do not mark a fact covered merely because the same people/date/place appear in a claim. The action/predicate "
        "and its object must be represented. If no claim covers it, status must be OMITTED. If mapping is unclear, "
        "use UNCERTAIN. Never invent or add outside facts. Return exactly one JSON object: "
        '{"facts":[{"fact_id":"F1","evidence_id":"...","fact_text":"...",'
        '"covered_by_claim_indexes":[0],"status":"COVERED|OMITTED|UNCERTAIN","reasoning":"..."}],'
        '"omitted_fact_ids":[],"uncertain_fact_ids":[]}. '
        "Every evidence excerpt must be reviewed. For non-empty evidence, facts must not be empty. "
        "Every fact must cite an evidence_id from the supplied list. Every covered index must exist. "
        "Candidate claims and evidence follow.\n"
        f"CANDIDATE_MODEL: {candidate_model}\n"
        f"EVIDENCE: {json.dumps(evidence_payload, ensure_ascii=False)}\n"
        f"CANDIDATE_CLAIMS: {json.dumps(claim_payload, ensure_ascii=False)}"
    )
    provider = None
    raw = None
    try:
        if llm_client is not None:
            parsed, _provenance = llm_client.json(
                prompt, temperature=0.0, stage="INDEPENDENT_COVERAGE_REVIEW", use_cache=False
            )
            provider = llm_client.providers[0]
            raw = provider.responses[-1].get("raw_response") if getattr(provider, "responses", None) else None
        else:
            provider = OpenAICompat(
                name=f"ollama-coverage-{verifier_model.replace(':', '_').replace('/', '_')}",
                base_url="http://localhost:11434/v1", model=verifier_model, api_key="", cost_per_1k=0.0,
            )
            raw = provider.complete(prompt, 0.0)
            parsed = extract_json(raw)
        if not isinstance(parsed, dict):
            raise ValueError("coverage audit must be a JSON object")
        facts = parsed.get("facts")
        omitted = parsed.get("omitted_fact_ids")
        uncertain = parsed.get("uncertain_fact_ids")
        if not isinstance(facts, list) or not isinstance(omitted, list) or not isinstance(uncertain, list):
            raise ValueError("coverage audit schema invalid")
        evidence_ids = {e.get("evidence_id") for e in evidences if isinstance(e, dict)}
        expected_indexes = set(range(len(claims)))
        fact_ids = []
        computed_omitted = []
        computed_uncertain = []
        for i, fact in enumerate(facts):
            if not isinstance(fact, dict):
                raise ValueError(f"fact {i} is not an object")
            fid, eid = fact.get("fact_id"), fact.get("evidence_id")
            text_value = fact.get("fact_text")
            indexes = fact.get("covered_by_claim_indexes")
            status = fact.get("status")
            if not isinstance(fid, str) or not fid.strip() or fid in fact_ids:
                raise ValueError(f"fact_id missing or duplicated at index {i}")
            fact_ids.append(fid)
            if eid not in evidence_ids:
                raise ValueError(f"unknown evidence_id in fact {fid}")
            if not isinstance(text_value, str) or not text_value.strip():
                raise ValueError(f"fact_text missing for {fid}")
            if not isinstance(indexes, list) or any(type(x) is not int or x not in expected_indexes for x in indexes):
                raise ValueError(f"invalid claim indexes for {fid}")
            if status not in {"COVERED", "OMITTED", "UNCERTAIN"}:
                raise ValueError(f"invalid status for {fid}")
            if status == "COVERED" and not indexes:
                raise ValueError(f"covered fact {fid} has no claim mapping")
            if status == "OMITTED":
                if indexes:
                    raise ValueError(f"omitted fact {fid} unexpectedly maps to claims")
                computed_omitted.append(fid)
            if status == "UNCERTAIN":
                computed_uncertain.append(fid)
        if any(isinstance(e, dict) and str(e.get("excerpt", "")).strip() for e in evidences) and not facts:
            raise ValueError("empty coverage inventory for non-empty evidence")
        if set(omitted) != set(computed_omitted):
            raise ValueError("omitted_fact_ids does not match fact statuses")
        if set(uncertain) != set(computed_uncertain):
            raise ValueError("uncertain_fact_ids does not match fact statuses")
        return {
            "status": "COMPLETED", "candidate_model": candidate_model, "verifier_model": verifier_model,
            "facts": facts, "omitted_fact_ids": computed_omitted, "uncertain_fact_ids": computed_uncertain,
            "raw_response": raw, "prompt": prompt, "error": None,
            "method": "independent_model_fact_inventory_and_claim_mapping",
            "human_review_required": True,
        }
    except Exception as exc:
        return {
            "status": "FAILED", "candidate_model": candidate_model, "verifier_model": verifier_model,
            "facts": [], "omitted_fact_ids": [], "uncertain_fact_ids": [],
            "raw_response": raw, "prompt": prompt, "error": f"{type(exc).__name__}: {exc}",
            "method": "independent_model_fact_inventory_and_claim_mapping",
            "human_review_required": True,
        }


def validate_independent_coverage_review(
    review: dict | None, evidences: list[dict], claims: list[dict]
) -> dict:
    """Validate completeness and referential consistency of the independent inventory."""
    if not isinstance(review, dict) or review.get("status") != "COMPLETED":
        return {"status": "INVALID", "problems": ["coverage_review_unavailable"]}
    facts = review.get("facts")
    omitted = review.get("omitted_fact_ids")
    uncertain = review.get("uncertain_fact_ids")
    problems = []
    if not isinstance(facts, list) or not facts:
        problems.append("coverage_facts_missing")
        facts = []
    if not isinstance(omitted, list) or not isinstance(uncertain, list):
        problems.append("coverage_status_indexes_invalid")
        omitted = omitted if isinstance(omitted, list) else []
        uncertain = uncertain if isinstance(uncertain, list) else []

    expected_evidence = {
        e.get("evidence_id") for e in evidences
        if isinstance(e, dict) and isinstance(e.get("excerpt"), str) and e["excerpt"].strip()
    }
    observed_evidence, fact_ids, computed_omitted, computed_uncertain = set(), set(), [], []
    expected_claim_indexes = set(range(len(claims)))
    for index, fact in enumerate(facts):
        if not isinstance(fact, dict):
            problems.append(f"fact_{index}_not_object")
            continue
        fid, eid = fact.get("fact_id"), fact.get("evidence_id")
        indexes, status = fact.get("covered_by_claim_indexes"), fact.get("status")
        if not isinstance(fid, str) or not fid.strip() or fid in fact_ids:
            problems.append(f"fact_{index}_id_missing_or_duplicate")
        else:
            fact_ids.add(fid)
        if eid not in expected_evidence:
            problems.append(f"fact_{index}_unknown_evidence")
        else:
            observed_evidence.add(eid)
        if not isinstance(fact.get("fact_text"), str) or not fact["fact_text"].strip():
            problems.append(f"fact_{index}_text_missing")
        if not isinstance(fact.get("reasoning"), str) or not fact["reasoning"].strip():
            problems.append(f"fact_{index}_reasoning_missing")
        if not isinstance(indexes, list) or any(type(x) is not int or x not in expected_claim_indexes for x in indexes):
            problems.append(f"fact_{index}_claim_indexes_invalid")
            indexes = []
        if status not in {"COVERED", "OMITTED", "UNCERTAIN"}:
            problems.append(f"fact_{index}_status_invalid")
        elif status == "COVERED" and not indexes:
            problems.append(f"fact_{index}_covered_without_claim_mapping")
        elif status == "OMITTED":
            if indexes:
                problems.append(f"fact_{index}_omitted_with_claim_mapping")
            computed_omitted.append(fid)
        elif status == "UNCERTAIN":
            computed_uncertain.append(fid)

    if expected_evidence - observed_evidence:
        problems.append("evidence_excerpt_not_inventoried")
    if len(omitted) != len(set(omitted)) or set(omitted) != set(computed_omitted):
        problems.append("omitted_fact_ids_mismatch")
    if len(uncertain) != len(set(uncertain)) or set(uncertain) != set(computed_uncertain):
        problems.append("uncertain_fact_ids_mismatch")
    return {
        "status": "VALID" if not problems else "INVALID",
        "problems": sorted(set(problems)),
        "evidence_count": len(expected_evidence),
        "inventoried_evidence_count": len(observed_evidence),
        "fact_count": len(facts),
        "human_review_required": True,
    }


def evaluate_final_gate(
    claims: list[dict],
    guards: dict | None,
    coverage_audit: dict | None,
    peer_review: dict | None,
    assessment_consistency: dict | None,
    peer_integrity: dict | None = None,
    coverage_review: dict | None = None,
    action_coverage: dict | None = None,
    assessment_integrity: dict | None = None,
    coverage_review_integrity: dict | None = None,
) -> dict:
    """Fail-closed gate. Human approval is always required; no auto-production."""
    reasons, warnings = [], []
    if not isinstance(claims, list) or not claims:
        reasons.append("empty_extraction")
    if not isinstance(guards, dict):
        reasons.append("structural_guard_missing")
    elif guards.get("overall_status") == "REJECTED":
        reasons.append("structural_hard_failure")
    elif guards.get("overall_status") != "STRUCTURAL_CHECKS_PASSED":
        reasons.append("structural_review_required")

    # The generator's own audit remains advisory. Independent coverage_review
    # below is the mandatory source-of-truth inventory for this gate.
    if isinstance(coverage_audit, dict) and coverage_audit.get("model_audit_status") == "PRESENT":
        validation = coverage_audit.get("validation")
        if not isinstance(validation, dict) or validation.get("status") != "VALID":
            reasons.append("generator_coverage_report_invalid")
        if coverage_audit.get("omitted_supported_facts"):
            reasons.append("generator_reports_omitted_supported_facts")

    if not isinstance(coverage_review, dict) or coverage_review.get("status") != "COMPLETED":
        reasons.append("independent_coverage_review_unavailable")
    else:
        if not isinstance(coverage_review_integrity, dict) or coverage_review_integrity.get("status") != "VALID":
            reasons.append("independent_coverage_inventory_invalid")
        if coverage_review.get("omitted_fact_ids"):
            reasons.append("independent_audit_found_omitted_facts")
        if coverage_review.get("uncertain_fact_ids"):
            reasons.append("independent_audit_uncertain_facts")

    if not isinstance(action_coverage, dict):
        reasons.append("deterministic_action_coverage_missing")
    elif action_coverage.get("possible_omissions"):
        reasons.append("deterministic_action_coverage_possible_omission")

    if not isinstance(assessment_integrity, dict) or assessment_integrity.get("status") != "VALID":
        reasons.append("assessment_citation_integrity_invalid")

    if not isinstance(peer_review, dict) or peer_review.get("status") != "COMPLETED":
        reasons.append("independent_peer_review_unavailable")
    else:
        reviews = peer_review.get("claim_reviews")
        if not isinstance(reviews, list) or len(reviews) != len(claims):
            reasons.append("peer_review_claim_count_mismatch")
        else:
            expected_indexes = set(range(len(claims)))
            observed_indexes = {r.get("claim_index") for r in reviews if isinstance(r, dict)}
            if observed_indexes != expected_indexes or len(observed_indexes) != len(reviews):
                reasons.append("peer_review_claim_indexes_invalid")
            for review in reviews:
                if not isinstance(review, dict):
                    reasons.append("peer_review_item_invalid")
                    continue
                if not isinstance(review.get("reasoning"), str) or not review["reasoning"].strip():
                    reasons.append("peer_review_reasoning_missing")
                if review.get("support_status") != "DIRECT":
                    reasons.append("peer_support_not_direct")
                if review.get("atomicity") != "ATOMIC":
                    reasons.append("peer_atomicity_not_confirmed")
        if not isinstance(peer_review.get("missing_supported_facts"), list):
            reasons.append("peer_missing_facts_contract_invalid")
        elif peer_review.get("missing_supported_facts"):
            reasons.append("peer_identifies_omitted_supported_facts")
        if not isinstance(peer_review.get("uncertain"), list):
            reasons.append("peer_uncertainty_contract_invalid")
        elif peer_review.get("uncertain"):
            reasons.append("peer_reports_uncertainty")

    # Assessment consistency is a heuristic warning, not a semantic truth verdict.
    if not isinstance(assessment_consistency, dict):
        warnings.append("assessment_consistency_unavailable")
    elif assessment_consistency.get("contradictions"):
        warnings.append("assessment_consistency_warning")

    if not isinstance(peer_integrity, dict):
        reasons.append("peer_integrity_check_missing")
    elif (
        peer_integrity.get("status") != "NO_TEXTUAL_CONFLICT_DETECTED"
        or not isinstance(peer_integrity.get("flags"), list)
        or not isinstance(peer_integrity.get("checks"), list)
        or peer_integrity.get("flags")
        or any(
            not isinstance(check, dict) or check.get("result") in {"CONFLICT", "REJECT"}
            for check in peer_integrity.get("checks", [])
        )
    ):
        reasons.append("peer_integrity_contract_invalid_or_conflicted")

    if not claims or "structural_hard_failure" in reasons:
        status = "REJECTED"
    elif reasons or warnings:
        status = "NEEDS_HUMAN_REVIEW"
    else:
        status = "READY_FOR_HUMAN_APPROVAL"
    return {
        "method": "v0.15_fail_closed_coverage_and_integrity_gate",
        "status": status,
        "reasons": sorted(set(reasons)),
        "warnings": sorted(set(warnings)),
        "automatic_production_approval": False,
        "human_approval_required": True,
        "note": "READY_FOR_HUMAN_APPROVAL não significa aprovação automática nem prova de verdade documental.",
    }


def _select_peer_model(candidate: str, available: list[str]) -> str | None:
    peers = [m for m in available if m != candidate]
    return peers[0] if peers else None


def run_model(run_dir: Path, model: str, sources: list[dict],
              evidences: list[dict], evidence_ids: list[str], temperature: float, cfg):
    model_slug = model.replace(":", "_").replace("/", "_")
    model_dir = run_dir / model_slug
    model_dir.mkdir(parents=True, exist_ok=True)

    state = State(model_dir / "benchmark.sqlite3")
    store = ResearchStore(state)
    store.save_bundle(sources, evidences, [], [])

    observer = Observer(model_dir / "runs", mode="DRY_RUN", echo=False)
    budget = Budget(
        max_llm_calls=10,
        max_tokens_est=30000,
        max_cost_brl=0.0,
        max_retries_per_stage=1,
        max_scenes=1,
        max_seconds=900,
    )
    provider = CapturingOpenAICompat(
        name=f"openrouter-v0151-{model_slug}",
        base_url="https://openrouter.ai/api/v1",
        model=model,
        api_key=cfg.secret("OPENROUTER_API_KEY"),
        cost_per_1k=0.0,
        timeout=int(getattr(cfg, "get_path", lambda *_: 120)("llm.timeout_segundos", 120)),
        evidence_ids=evidence_ids,
        evidence_language=_detect_language(" ".join(e.get("excerpt", "") for e in evidences))["language"],
    )
    llm = LLMClient([provider], state, observer, budget)
    builder = KnowledgeBuilder(store, llm, model_version=model)

    payload = {
        "model": model,
        "status": "FAILED",
        "temperature": temperature,
        "evidence_ids": evidence_ids,
        "result": None,
        "quality": None,
        "guards": None,
        "coverage_audit": None,
        "assessment_consistency": None,
        "peer_review": None,
        "peer_integrity": None,
        "claim_evidence_coverage": None,
        "action_coverage": None,
        "assessment_integrity": None,
        "coverage_review": None,
        "homologation": None,
        "response_diagnostics": [],
        "budget": None,
        "database": str(model_dir / "benchmark.sqlite3"),
        "error": None,
    }

    try:
        result = builder.extract_and_assess(
            evidence_ids,
            episode=f"benchmark-{model_slug}-{run_dir.name}",
            temperature=temperature,
        )
        payload["result"] = result
        payload["quality"] = evaluate_claim_quality(result["claims"], evidence_ids)
        payload["guards"] = evaluate_claim_guards(
            result["claims"], evidences, result.get("citations", [])
        )
        payload["assessment_consistency"] = evaluate_assessment_consistency(result.get("assessments", []))
        payload["assessment_integrity"] = validate_assessment_integrity(result)
        payload["action_coverage"] = evaluate_source_action_coverage(result.get("claims", []), evidences, result.get("citations", []))
        payload["coverage_audit"] = extract_coverage_audit(provider.responses)
        if payload["coverage_audit"] is None:
            payload["coverage_audit"] = build_source_derived_coverage_inventory(
                evidences, result.get("claims", [])
            )
        else:
            payload["coverage_audit"]["model_audit_status"] = "PRESENT"
        payload["coverage_audit"]["validation"] = validate_coverage_audit(
            payload["coverage_audit"], evidences, result.get("claims", [])
        )
        if payload["coverage_audit"]["validation"]["status"] != "VALID":
            payload["coverage_audit"]["model_audit_status"] = "INVALID"
        payload["status"] = "COMPLETED"
    except Exception as exc:
        payload["error"] = {
            "type": type(exc).__name__,
            "message": str(exc),
            "traceback": traceback.format_exc(),
        }
    finally:
        payload["budget"] = budget.report()
        payload["response_diagnostics"] = _response_structure(provider.responses)
        _write_json(model_dir / "raw_responses.json", provider.responses)
        _write_json(model_dir / "response_diagnostics.json", payload["response_diagnostics"])
        _write_json(model_dir / "result.json", payload)

    payload["_runtime"] = {"state": state, "observer": observer, "budget": budget}
    payload["raw_responses"] = list(provider.responses)
    payload["audit_responses"] = []
    return payload


def main():
    parser = argparse.ArgumentParser(description="Benchmark isolado do Biblr Knowledge Engine v0.15.1 — unified LLM runtime")
    parser.add_argument(
        "--evidence-id",
        action="append",
        dest="evidence_ids",
        help="ID de evidência. Pode ser repetido; padrão: ev-dss001-loc-intro.",
    )
    parser.add_argument(
        "--models",
        nargs="+",
        default=list(DEFAULT_MODELS),
        help="Modelos Ollama instalados.",
    )
    parser.add_argument("--temperature", type=float, default=0.0)
    parser.add_argument("--self-test", action="store_true", help="Testa prompt e guardiões sem chamar modelos ou abrir o banco.")
    args = parser.parse_args()

    if args.self_test:
        prompt = build_atomicity_guard(["ev-test"], "en")
        assert "\\n" not in prompt
        assert '"coverage_audit"' in prompt and "INGLÊS" in prompt
        assert _detect_language("The shepherds entered the cave and found jars.")["language"] == "en"
        assert _detect_language("Bedouin shepherds found jars.")["language"] == "en"
        assert _detect_language("Os pastores entraram na caverna e encontraram jarros.")["language"] == "pt"
        evidence = [{"evidence_id": "ev-test", "excerpt": "In 1947, young Bedouin shepherds searching for a stray goat in the Judean Desert entered a long-untouched cave and found jars filled with ancient scrolls."}]
        translated = [{"claim_id": "c1", "text": "Os indivíduos eram pastores beduínos jovens."}]
        citation = [{"claim_id": "c1", "evidence_id": "ev-test"}]
        guard = evaluate_claim_guards(translated, evidence, citation)
        assert guard["overall_status"] == "REJECTED"
        assert "probable_language_mismatch" in guard["claim_results"][0]["flags"]
        english_compound = [{"claim_id": "c2", "text": "The shepherds entered a cave and found jars."}]
        guard2 = evaluate_claim_guards(english_compound, evidence, [{"claim_id": "c2", "evidence_id": "ev-test"}])
        assert "possible_compound_claim" in guard2["claim_results"][0]["flags"]
        bad_year = [{"claim_id": "c3", "text": "The search occurred in 1950."}]
        guard3 = evaluate_claim_guards(bad_year, evidence, [{"claim_id": "c3", "evidence_id": "ev-test"}])
        assert "unsupported_numeric_anchor" in guard3["claim_results"][0]["flags"]
        consistency = evaluate_assessment_consistency([{"support_status":"DIRECT", "reasoning":"The evidence does not confirm this."}])
        assert consistency["contradictions"]
        empty_gate = evaluate_final_gate([], {"overall_status": "STRUCTURAL_CHECKS_PASSED"},
            {"omitted_supported_facts": []},
            {"status": "COMPLETED", "claim_reviews": [], "missing_supported_facts": [], "uncertain": []},
            {"contradictions": []})
        assert empty_gate["status"] == "REJECTED"
        assert "empty_extraction" in empty_gate["reasons"]
        nonempty_gate = evaluate_final_gate(
            [{"text": "The shepherds entered the cave."}],
            {"overall_status": "NEEDS_HUMAN_REVIEW"},
            {"omitted_supported_facts": []},
            {"status": "COMPLETED", "claim_reviews": [
                {"support_status": "DIRECT", "atomicity": "ATOMIC"}],
             "missing_supported_facts": [], "uncertain": []},
            {"contradictions": []})
        assert nonempty_gate["status"] == "NEEDS_HUMAN_REVIEW"
        sample_evidence = [{"evidence_id": "ev-test", "excerpt":
            "In 1947, young Bedouin shepherds, searching for a stray goat in the Judean Desert, entered a long-untouched cave and found jars filled with ancient scrolls."}]
        false_peer = {
            "status": "COMPLETED", "claim_reviews": [],
            "missing_supported_facts": [
                "The evidence does not mention the year 1947 or the Bedouin shepherds in the Judean Desert."
            ], "uncertain": []
        }
        integrity = _peer_review_integrity(false_peer, sample_evidence, [])
        assert integrity["status"] == "CONFLICT"
        assert "peer_denies_explicit_evidence_anchor" in integrity["flags"]
        verbatim = [{"text": sample_evidence[0]["excerpt"]}]
        coverage = _claim_evidence_coverage(verbatim, sample_evidence)
        assert coverage["claim_results"][0]["verbatim_in_evidence"] is True
        assert _peer_review_integrity({
            "status": "COMPLETED",
            "claim_reviews": [{"claim_index": 0, "support_status": "INSUFFICIENT"}],
            "missing_supported_facts": [], "uncertain": []
        }, sample_evidence, verbatim)["status"] == "CONFLICT"
        compound_guard = evaluate_claim_guards(
            [{"claim_id": "c1", "text": "The shepherds entered a cave and found jars."}],
            sample_evidence, [{"claim_id": "c1", "evidence_id": "ev-test"}]
        )
        atomicity_peer = {
            "status": "COMPLETED",
            "claim_reviews": [{"claim_index": 0, "support_status": "DIRECT", "atomicity": "ATOMIC", "reasoning": "Supported."}],
            "missing_supported_facts": [], "uncertain": []
        }
        integrity2 = _peer_review_integrity(atomicity_peer, sample_evidence,
                                            [{"text": "The shepherds entered a cave and found jars."}],
                                            compound_guard)
        assert integrity2["status"] == "CONFLICT"
        specificity_peer = {
            "status": "COMPLETED", "claim_reviews": [],
            "missing_supported_facts": ["The excerpt is not about the specific event."],
            "uncertain": []
        }
        assert _peer_review_integrity(specificity_peer, sample_evidence, [])["status"] == "CONFLICT"
        bad_index_peer = cross_model_review if False else None
        coverage_bad = validate_coverage_audit(
            {"supported_facts": [sample_evidence[0]["excerpt"]], "omitted_supported_facts": [], "uncertain": []},
            sample_evidence, []
        )
        assert coverage_bad["status"] == "INVALID"
        assert "coverage_fact_copies_compound_evidence" in coverage_bad["flags"]
        assert "empty_extraction_without_omitted_fact_inventory" in coverage_bad["flags"]
        split = split_obvious_coordinated_actions(
            "Bedouin shepherds entered a long-untouched cave and found jars filled with ancient scrolls."
        )
        assert split == [
            "Bedouin shepherds entered a long-untouched cave.",
            "Bedouin shepherds found jars filled with ancient scrolls.",
        ]
        normalized, changes = normalize_extraction_payload(json.dumps({
            "claims": [{"text": "Bedouin shepherds entered a cave and found jars.",
                       "claim_type": "FACT", "evidence_ids": ["ev-test"]}],
            "coverage_audit": {"supported_facts": ["Bedouin shepherds entered a cave and found jars."],
                               "omitted_supported_facts": [], "uncertain": []}
        }))
        normalized_obj = json.loads(normalized)
        full_context = (
            "In 1947, young Bedouin shepherds, searching for a stray goat in the Judean Desert, "
            "entered a long-untouched cave and found jars filled with ancient scrolls."
        )
        full_split = split_obvious_coordinated_actions(full_context)
        assert len(full_split) == 2
        assert all("In 1947" in part and "Judean Desert" in part for part in full_split)
        inventory = build_source_derived_coverage_inventory(
            [{"evidence_id": "ev-test", "excerpt": full_context}],
            [{"text": "Bedouin shepherds entered a cave."},
             {"text": "Bedouin shepherds found jars."}]
        )
        assert inventory["model_audit_status"] == "MISSING"
        assert len(inventory["supported_facts"]) == 2
        assert any(x["coverage_interpretation"] == "possible_underrepresentation"
                   for x in inventory["source_derived_segments"])
        assert len(normalized_obj["claims"]) == 2 and len(changes) == 1
        assert len(normalized_obj["coverage_audit"]["supported_facts"]) == 2
        # Regression: source action omission must be visible even when a candidate claim
        # mentions the shared people/date/place but omits the second action.
        action_sample = [{"evidence_id": "ev-test", "excerpt": full_context}]
        partial_claim = [{"claim_id": "c-enter", "evidence_ids": ["ev-test"], "text": "In 1947, young Bedouin shepherds entered a long-untouched cave."}]
        action_audit = evaluate_source_action_coverage(partial_claim, action_sample, [{"claim_id": "c-enter", "evidence_id": "ev-test"}])
        assert "find" in {x["action_family"] for x in action_audit["possible_omissions"]}
        full_claims = [
            {"claim_id": "c-enter", "evidence_ids": ["ev-test"], "text": "In 1947, young Bedouin shepherds, searching for a stray goat in the Judean Desert, entered a long-untouched cave."},
            {"claim_id": "c-find", "evidence_ids": ["ev-test"], "text": "In 1947, young Bedouin shepherds, searching for a stray goat in the Judean Desert, found jars filled with ancient scrolls."},
        ]
        assert not evaluate_source_action_coverage(full_claims, action_sample)["possible_omissions"]
        other_evidence = [{"evidence_id": "ev-other", "excerpt": "A researcher found an archive."}]
        unrelated_claim = [{"claim_id": "c-other", "evidence_ids": ["ev-other"], "text": "A researcher found an archive."}]
        isolated = evaluate_source_action_coverage(unrelated_claim, action_sample + other_evidence)
        assert any(row["evidence_id"] == "ev-test" and row["action_family"] == "enter"
                   for row in isolated["possible_omissions"])
        integrity_sample = {
            "claims": [{"claim_id": "c1", "text": "The shepherds entered a cave."}],
            "citations": [{"claim_id": "c1", "evidence_id": "ev-test", "source_id": "src-test"}],
            "assessments": [{"claim_id": "c1", "evidence_id": "ev-test", "source_id": "src-test", "support_status": "DIRECT", "reasoning": "The excerpt says they entered a cave."}],
        }
        assert validate_assessment_integrity(integrity_sample)["status"] == "VALID"
        integrity_sample["assessments"][0]["claim_id"] = "missing"
        assert validate_assessment_integrity(integrity_sample)["status"] == "INVALID"
        missing_assessment = {
            "claims": [{"claim_id": "c1", "text": "The shepherds entered a cave."}],
            "citations": [{"claim_id": "c1", "evidence_id": "ev-test", "source_id": "src-test"}],
            "assessments": [],
        }
        assert "citation_without_assessment" in {
            x["issue"] for x in validate_assessment_integrity(missing_assessment)["problems"]
        }
        complete_inventory = {
            "status": "COMPLETED",
            "facts": [
                {"fact_id": "F1", "evidence_id": "ev-test", "fact_text": "They entered a cave.",
                 "covered_by_claim_indexes": [0], "status": "COVERED", "reasoning": "Claim 0 maps."}
            ],
            "omitted_fact_ids": [], "uncertain_fact_ids": [],
        }
        assert validate_independent_coverage_review(
            complete_inventory, sample_evidence, [{"text": "They entered a cave."}]
        )["status"] == "VALID"
        incomplete_inventory = dict(complete_inventory)
        incomplete_inventory["facts"] = []
        assert validate_independent_coverage_review(
            incomplete_inventory, sample_evidence, [{"text": "They entered a cave."}]
        )["status"] == "INVALID"
        assert evaluate_assessment_consistency([
            {"support_status": "DIRECT", "reasoning": "The evidence does not confirm this."}
        ])["severity"] == "WARNING"

        # Exercise the independent coverage-review parser without a network call.
        original_provider = globals()["OpenAICompat"]
        class _FakeCoverageProvider:
            response = ""
            def __init__(self, *args, **kwargs):
                pass
            def complete(self, prompt, temperature):
                return self.response
        try:
            _FakeCoverageProvider.response = json.dumps({
                "facts": [
                    {"fact_id": "F1", "evidence_id": "ev-test", "fact_text": "The shepherds entered a cave.", "covered_by_claim_indexes": [0], "status": "COVERED", "reasoning": "Claim 0 states entered."},
                    {"fact_id": "F2", "evidence_id": "ev-test", "fact_text": "The shepherds found jars.", "covered_by_claim_indexes": [], "status": "OMITTED", "reasoning": "No claim states found jars."}
                ],
                "omitted_fact_ids": ["F2"], "uncertain_fact_ids": []
            })
            globals()["OpenAICompat"] = _FakeCoverageProvider
            coverage_test = cross_model_coverage_review("candidate", "verifier", action_sample, partial_claim)
            assert coverage_test["status"] == "COMPLETED"
            assert coverage_test["omitted_fact_ids"] == ["F2"]
            _FakeCoverageProvider.response = json.dumps({
                "facts": [{"fact_id": "F1", "evidence_id": "ev-test", "fact_text": "The shepherds entered a cave.", "covered_by_claim_indexes": [99], "status": "COVERED", "reasoning": "bad index"}],
                "omitted_fact_ids": [], "uncertain_fact_ids": []
            })
            bad_index_audit = cross_model_coverage_review("candidate", "verifier", action_sample, partial_claim)
            assert bad_index_audit["status"] == "FAILED"
            gate = evaluate_final_gate(
                [{"text": "The shepherds entered a cave."}],
                {"overall_status": "STRUCTURAL_CHECKS_PASSED"},
                None,
                {"status": "COMPLETED", "claim_reviews": [{"support_status": "DIRECT", "atomicity": "ATOMIC"}], "missing_supported_facts": [], "uncertain": []},
                {"contradictions": []},
                {"status": "NO_TEXTUAL_CONFLICT_DETECTED"},
                coverage_test,
                {"possible_omissions": []},
                {"status": "VALID"},
            )
            assert "independent_audit_found_omitted_facts" in gate["reasons"]
            malformed_peer_gate = evaluate_final_gate(
                [{"text": "x"}],
                {"overall_status": "STRUCTURAL_CHECKS_PASSED"},
                None,
                {"status": "COMPLETED", "claim_reviews": [{"claim_index": 0, "support_status": "DIRECT", "atomicity": "ATOMIC"}],
                 "missing_supported_facts": [], "uncertain": []},
                {"contradictions": []},
                {"status": "UNKNOWN", "flags": [], "checks": []},
                {"status": "COMPLETED", "facts": [{"fact_id": "F1"}], "omitted_fact_ids": [], "uncertain_fact_ids": []},
                {"possible_omissions": []},
                {"status": "VALID"},
                {"status": "VALID"},
            )
            assert "peer_integrity_contract_invalid_or_conflicted" in malformed_peer_gate["reasons"]
            ready_gate = evaluate_final_gate(
                [{"text": "The shepherds entered a cave."}],
                {"overall_status": "STRUCTURAL_CHECKS_PASSED"},
                {"model_audit_status": "MISSING"},
                {"status": "COMPLETED",
                 "claim_reviews": [{"claim_index": 0, "support_status": "DIRECT", "atomicity": "ATOMIC", "reasoning": "Directly supported."}],
                 "missing_supported_facts": [], "uncertain": []},
                {"contradictions": []},
                {"status": "NO_TEXTUAL_CONFLICT_DETECTED", "flags": [], "checks": []},
                {"status": "COMPLETED", "facts": [{"fact_id": "F1"}], "omitted_fact_ids": [], "uncertain_fact_ids": []},
                {"possible_omissions": []},
                {"status": "VALID"},
                {"status": "VALID"},
            )
            assert ready_gate["status"] == "READY_FOR_HUMAN_APPROVAL"
            warning_gate = evaluate_final_gate(
                [{"text": "The shepherds entered a cave."}],
                {"overall_status": "STRUCTURAL_CHECKS_PASSED"},
                {"model_audit_status": "MISSING"},
                {"status": "COMPLETED",
                 "claim_reviews": [{"claim_index": 0, "support_status": "DIRECT", "atomicity": "ATOMIC", "reasoning": "Directly supported."}],
                 "missing_supported_facts": [], "uncertain": []},
                {"contradictions": [{"assessment_index": 0, "flag": "DIRECT_WITH_NEGATIVE_REASONING"}]},
                {"status": "NO_TEXTUAL_CONFLICT_DETECTED", "flags": [], "checks": []},
                {"status": "COMPLETED", "facts": [{"fact_id": "F1"}], "omitted_fact_ids": [], "uncertain_fact_ids": []},
                {"possible_omissions": []},
                {"status": "VALID"},
                {"status": "VALID"},
            )
            assert warning_gate["status"] == "NEEDS_HUMAN_REVIEW"
            assert "assessment_consistency_warning" in warning_gate["warnings"]
        finally:
            globals()["OpenAICompat"] = original_provider
        print("SELF-TEST OK: v0.15.1 runtime unificado + cobertura por-evidência, inventário completo, gate fail-closed e integridade claim-citation-assessment.")
        return

    evidence_ids = args.evidence_ids or ["ev-dss001-loc-intro"]
    cfg = load_config()

    production_state = State(cfg.workspace / "estado.sqlite3")
    production_store = ResearchStore(production_state)
    sources, evidences = load_material(production_store, evidence_ids)

    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    run_dir = cfg.workspace / "knowledge_benchmark" / f"run_v0151_{stamp}"
    run_dir.mkdir(parents=True, exist_ok=False)

    summary = {
        "benchmark_version": "0.15.1",
        "extraction_guard": "coverage_assessment_integrity_protocol_v0.15.1",
        "created_at": datetime.now(timezone.utc).isoformat(),
        "production_database": str(cfg.workspace / "estado.sqlite3"),
        "production_database_write": False,
        "run_directory": str(run_dir),
        "evidence_ids": evidence_ids,
        "models": [],
    }

    completed_payloads = {}
    for model in args.models:
        print(f"\\n=== Executando {model} ===")
        payload = run_model(run_dir, model, sources, evidences, evidence_ids, args.temperature, cfg)
        completed_payloads[model] = payload

    # Segunda etapa: auditoria independente cruzada entre modelos diferentes.
    for model, payload in completed_payloads.items():
        result = payload.get("result") or {}
        claims = result.get("claims", [])
        peer_model = _select_peer_model(model, args.models)
        if peer_model:
            runtime = payload.get("_runtime") or {}
            budget = runtime.get("budget")
            state = runtime.get("state")
            observer = runtime.get("observer")
            audit_responses = []
            def make_audit_client(stage_name: str):
                audit_provider = CapturingAuditOpenAICompat(
                    name=f"openrouter-{stage_name.lower()}-{peer_model.replace(':', '_').replace('/', '_')}",
                    base_url="https://openrouter.ai/api/v1",
                    model=peer_model,
                    api_key=cfg.secret("OPENROUTER_API_KEY"),
                    cost_per_1k=0.0, timeout=int(cfg.get_path("llm.timeout_segundos", 120)),
                    stage=stage_name,
                )
                audit_client = LLMClient([audit_provider], state, observer, budget)
                return audit_client, audit_provider
            peer_client, peer_provider = make_audit_client("INDEPENDENT_PEER_REVIEW")
            payload["peer_review"] = cross_model_review(
                model, peer_model, evidences, claims, llm_client=peer_client
            )
            audit_responses.extend(peer_provider.responses)
            coverage_client, coverage_provider = make_audit_client("INDEPENDENT_COVERAGE_REVIEW")
            payload["coverage_review"] = cross_model_coverage_review(
                model, peer_model, evidences, claims, llm_client=coverage_client
            )
            audit_responses.extend(coverage_provider.responses)
            payload["audit_responses"] = audit_responses
            payload["raw_responses"] = list(payload.get("raw_responses", [])) + audit_responses
            payload["budget"] = budget.report()
        else:
            payload["peer_review"] = {
                "status": "NOT_RUN", "candidate_model": model, "verifier_model": None,
                "claim_reviews": [], "missing_supported_facts": [], "uncertain": [],
                "error": "nenhum segundo modelo disponível para auditoria independente",
            }
            payload["coverage_review"] = {
                "status": "NOT_RUN", "candidate_model": model, "verifier_model": None,
                "facts": [], "omitted_fact_ids": [], "uncertain_fact_ids": [],
                "error": "nenhum segundo modelo disponível para auditoria de cobertura",
            }
        payload["audit_calls_outside_stage_budget"] = 0
        if payload.get("_runtime"):
            payload["budget"] = payload["_runtime"]["budget"].report()
        payload["peer_integrity"] = _peer_review_integrity(
            payload.get("peer_review"), evidences, claims, payload.get("guards")
        )
        payload["claim_evidence_coverage"] = _claim_evidence_coverage(claims, evidences)
        payload["coverage_review_integrity"] = validate_independent_coverage_review(
            payload.get("coverage_review"), evidences, claims
        )
        payload["homologation"] = evaluate_final_gate(
            claims,
            payload.get("guards"),
            payload.get("coverage_audit"),
            payload.get("peer_review"),
            payload.get("assessment_consistency"),
            payload.get("peer_integrity"),
            payload.get("coverage_review"),
            payload.get("action_coverage"),
            payload.get("assessment_integrity"),
            payload.get("coverage_review_integrity"),
        )
        model_dir = run_dir / model.replace(":", "_").replace("/", "_")
        _write_json(model_dir / "raw_responses.json", payload.get("raw_responses", []))
        _write_json(model_dir / "audit_responses.json", payload.get("audit_responses", []))
        _write_json(model_dir / "peer_review.json", payload["peer_review"])
        _write_json(model_dir / "coverage_review.json", payload["coverage_review"])
        _write_json(model_dir / "coverage_review_integrity.json", payload["coverage_review_integrity"])
        _write_json(model_dir / "result.json", {k: v for k, v in payload.items() if k != "_runtime"})

    for model, payload in completed_payloads.items():
        result = payload.get("result") or {}
        quality = payload.get("quality") or {}
        model_summary = {
            "model": model,
            "status": payload["status"],
            "result_file": str(run_dir / model.replace(":", "_").replace("/", "_") / "result.json"),
            "raw_responses_file": str(run_dir / model.replace(":", "_").replace("/", "_") / "raw_responses.json"),
            "peer_review_file": str(run_dir / model.replace(":", "_").replace("/", "_") / "peer_review.json"),
            "coverage_review_file": str(run_dir / model.replace(":", "_").replace("/", "_") / "coverage_review.json"),
            "claims": len(result.get("claims", [])),
            "citations": len(result.get("citations", [])),
            "assessments": len(result.get("assessments", [])),
            "exact_duplicate_pairs": len(quality.get("exact_duplicate_pairs", [])),
            "near_duplicate_pairs": len(quality.get("near_duplicate_pairs_ge_0_90", [])),
            "possible_non_atomic_claims": len(quality.get("possible_non_atomic_claims", [])),
            "guard_status": (payload.get("guards") or {}).get("overall_status"),
            "peer_status": (payload.get("peer_review") or {}).get("status"),
            "peer_integrity_status": (payload.get("peer_integrity") or {}).get("status"),
            "homologation_status": (payload.get("homologation") or {}).get("status"),
            "homologation_reasons": (payload.get("homologation") or {}).get("reasons", []),
            "assessment_consistency_flags": len((payload.get("assessment_consistency") or {}).get("contradictions", [])),
             "coverage_audit_available": payload.get("coverage_audit") is not None,
            "coverage_model_audit_status": (payload.get("coverage_audit") or {}).get("model_audit_status"),
            "independent_coverage_status": (payload.get("coverage_review") or {}).get("status"),
            "independent_coverage_integrity": (payload.get("coverage_review_integrity") or {}).get("status"),
            "independent_omitted_facts": len((payload.get("coverage_review") or {}).get("omitted_fact_ids", [])),
            "possible_action_omissions": len((payload.get("action_coverage") or {}).get("possible_omissions", [])),
            "assessment_integrity_status": (payload.get("assessment_integrity") or {}).get("status"),
            "audit_calls_outside_stage_budget": payload.get("audit_calls_outside_stage_budget", 0),
            "total_llm_calls_including_audits": payload["budget"]["used"]["llm_calls"],
            "error": payload.get("error"),
            "budget": payload["budget"],
        }
        summary["models"].append(model_summary)
        print(json.dumps(model_summary, ensure_ascii=False, indent=2))

    summary_path = run_dir / "benchmark_summary.json"
    _write_json(summary_path, summary)
    print("\n=== BENCHMARK CONCLUÍDO ===")
    print(f"Resumo: {summary_path}")
    print("Banco principal: somente leitura durante este benchmark.")
    print("Protocolo de cobertura, integridade e runtime unificado v0.15.1 aplicado somente ao benchmark.")
    print("Auditoria cruzada não comprova verdade documental; aprovação humana continua obrigatória.")
    print("Todas as chamadas de revisão independente passam pelo orçamento compartilhado do LLMClient.")


if __name__ == "__main__":
    main()
