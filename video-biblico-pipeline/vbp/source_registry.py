"""Governed, append-only catalog of editorial intelligence sources.

The registry describes source rights and operating constraints. It does not
activate providers, fetch data, or grant permission to use a source.
"""
from __future__ import annotations

import hashlib
import json
import re
import sqlite3
from datetime import datetime, timezone
from typing import Any, Mapping

SCHEMA_VERSION = "biblr.source_registry.v1"
SOURCE_ID = re.compile(r"^[a-z][a-z0-9-]{1,62}$")
LIFECYCLES = {
    "IMPLEMENTED", "CANDIDATE", "MANUAL_ONLY", "ISOLATED", "DISABLED", "REJECTED"
}
COST_STATUSES = {"FREE", "QUOTA_LIMITED_FREE", "UNKNOWN", "PAID"}
TERMS_STATUSES = {"DOCUMENTED", "OWNER_REVIEW_REQUIRED", "UNVERIFIED", "REJECTED"}
COMPOSITION_POLICIES = {
    "CROSS_SOURCE_ELIGIBLE", "ISOLATED", "MANUAL_ONLY", "NOT_APPROVED"
}
REQUIRED = {
    "schema_version", "source_id", "display_name", "source_type", "access_mode",
    "lifecycle", "cost_status", "terms_status", "attribution_required",
    "quota_policy", "retention_policy", "composition_policy", "capabilities",
    "limitations", "adapter",
}


class SourceRegistryError(ValueError):
    """Invalid source catalog record or registry operation."""


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def _text(value: Any, field: str, maximum: int = 1000) -> str:
    if not isinstance(value, str) or not value.strip() or len(value.strip()) > maximum:
        raise SourceRegistryError(f"{field} deve ser texto não vazio com até {maximum} caracteres")
    return value.strip()


def validate_source(record: Mapping[str, Any]) -> dict[str, Any]:
    if not isinstance(record, Mapping):
        raise SourceRegistryError("fonte deve ser um objeto")
    missing = REQUIRED - record.keys()
    if missing:
        raise SourceRegistryError(f"campos ausentes: {', '.join(sorted(missing))}")
    result = dict(record)
    if result["schema_version"] != SCHEMA_VERSION:
        raise SourceRegistryError("schema_version incompatível")
    source_id = _text(result["source_id"], "source_id", 64)
    if not SOURCE_ID.fullmatch(source_id):
        raise SourceRegistryError("source_id inválido")
    for field in ("display_name", "source_type", "access_mode", "quota_policy", "retention_policy"):
        result[field] = _text(result[field], field)
    if result["lifecycle"] not in LIFECYCLES:
        raise SourceRegistryError("lifecycle inválido")
    if result["cost_status"] not in COST_STATUSES:
        raise SourceRegistryError("cost_status inválido")
    if result["terms_status"] not in TERMS_STATUSES:
        raise SourceRegistryError("terms_status inválido")
    if result["composition_policy"] not in COMPOSITION_POLICIES:
        raise SourceRegistryError("composition_policy inválida")
    if type(result["attribution_required"]) is not bool:
        raise SourceRegistryError("attribution_required deve ser boolean")
    if result["adapter"] is not None and (
        not isinstance(result["adapter"], str) or not result["adapter"].strip()
    ):
        raise SourceRegistryError("adapter deve ser texto ou null")
    for field in ("capabilities", "limitations"):
        value = result[field]
        if (
            not isinstance(value, list) or not value
            or any(not isinstance(item, str) or not item.strip() for item in value)
        ):
            raise SourceRegistryError(f"{field} deve ser uma lista não vazia de textos")
        result[field] = [item.strip() for item in value]
    if result["lifecycle"] == "ISOLATED" and result["composition_policy"] != "ISOLATED":
        raise SourceRegistryError("fonte ISOLATED exige composition_policy ISOLATED")
    if result["composition_policy"] == "ISOLATED" and result["lifecycle"] not in {"ISOLATED", "DISABLED"}:
        raise SourceRegistryError("composition_policy ISOLATED exige lifecycle ISOLATED ou DISABLED")
    return result


SCHEMA = """
CREATE TABLE IF NOT EXISTS source_registry_revisions (
    source_id TEXT NOT NULL,
    revision INTEGER NOT NULL CHECK (revision > 0),
    record_json TEXT NOT NULL,
    record_sha256 TEXT NOT NULL,
    recorded_at TEXT NOT NULL,
    PRIMARY KEY(source_id, revision)
);
CREATE TRIGGER IF NOT EXISTS source_registry_no_update
BEFORE UPDATE ON source_registry_revisions
BEGIN SELECT RAISE(ABORT, 'source registry revisions are append-only'); END;
CREATE TRIGGER IF NOT EXISTS source_registry_no_delete
BEFORE DELETE ON source_registry_revisions
BEGIN SELECT RAISE(ABORT, 'source registry revisions are append-only'); END;
"""


DEFAULT_SOURCES = [
    {
        "schema_version": SCHEMA_VERSION, "source_id": "google-trends-rss",
        "display_name": "Google Trends Trending Now RSS", "source_type": "SEARCH_TREND",
        "access_mode": "PUBLIC_RSS", "lifecycle": "IMPLEMENTED", "cost_status": "FREE",
        "terms_status": "OWNER_REVIEW_REQUIRED", "attribution_required": False,
        "quota_policy": "Respeitar respostas HTTP, limites e indisponibilidade do provedor; sem paralelismo agressivo.",
        "retention_policy": "Snapshots e proveniência preservados no banco Biblr existente; revisão de termos antes de uso comercial ampliado.",
        "composition_policy": "CROSS_SOURCE_ELIGIBLE",
        "capabilities": ["Tendências atuais por mercado", "Sinal de presença em Trending Now"],
        "limitations": ["Lista limitada; ausência não significa demanda zero", "Não mede audiência de vídeos", "O score existente é preliminar e não é previsão"],
        "adapter": "vbp.trend_intelligence",
    },
    {
        "schema_version": SCHEMA_VERSION, "source_id": "google-trends-csv",
        "display_name": "Google Trends CSV exportado pelo proprietário", "source_type": "SEARCH_TREND",
        "access_mode": "OWNER_SUPPLIED_EXPORT", "lifecycle": "IMPLEMENTED", "cost_status": "FREE",
        "terms_status": "OWNER_REVIEW_REQUIRED", "attribution_required": False,
        "quota_policy": "Sem chamadas de API; importação local limitada e validada.",
        "retention_policy": "Guardar hash do arquivo e observações verificadas no banco existente.",
        "composition_policy": "CROSS_SOURCE_ELIGIBLE",
        "capabilities": ["Série histórica relativa por termo e mercado", "Análise sazonal quando há cobertura suficiente"],
        "limitations": ["Índices relativos não comparáveis entre exportações independentes", "Requer exportação manual do proprietário"],
        "adapter": "vbp.trend_intelligence.import_history_csv",
    },
    {
        "schema_version": SCHEMA_VERSION, "source_id": "curated-rss-alerts",
        "display_name": "Feeds RSS/Atom selecionados pelo proprietário", "source_type": "NEWS_EVENTS",
        "access_mode": "OWNER_CURATED_FEED", "lifecycle": "IMPLEMENTED", "cost_status": "UNKNOWN",
        "terms_status": "OWNER_REVIEW_REQUIRED", "attribution_required": True,
        "quota_policy": "Respeitar limites do host, robots/políticas aplicáveis e respostas Retry-After; coleta exige confirmação explícita de rede.",
        "retention_policy": "Metadados e hashes no banco; artigo integral só após ingestão explícita e revisão.",
        "composition_policy": "MANUAL_ONLY",
        "capabilities": ["Descoberta de novas menções em feeds curados", "Importação seletiva para Research Store"],
        "limitations": ["Feed pode mudar, exigir autenticação ou ter licença própria", "Menção em notícia não comprova demanda ou audiência"],
        "adapter": "vbp.alert_intelligence",
    },
    {
        "schema_version": SCHEMA_VERSION, "source_id": "gdelt-doc-api",
        "display_name": "GDELT DOC 2.0 API", "source_type": "NEWS_EVENTS",
        "access_mode": "PUBLIC_API", "lifecycle": "CANDIDATE", "cost_status": "FREE",
        "terms_status": "DOCUMENTED", "attribution_required": True,
        "quota_policy": "Throttling conservador e serializado; limitar a uma requisição a cada 5 segundos, tratar 429/Retry-After e cachear respostas.",
        "retention_policy": "Não armazenar conteúdo integral de artigos; manter metadados, URL, timestamps, consulta, hash e citação do GDELT.",
        "composition_policy": "CROSS_SOURCE_ELIGIBLE",
        "capabilities": ["Cobertura noticiosa internacional", "Artigos, timelines de volume e tom"],
        "limitations": ["Cobertura noticiosa não é volume de busca nem audiência", "DOC API não fornece texto integral", "Limites e disponibilidade variam"],
        "adapter": None,
    },
    {
        "schema_version": SCHEMA_VERSION, "source_id": "wikimedia-pageviews",
        "display_name": "Wikimedia Pageviews API", "source_type": "KNOWLEDGE_ATTENTION",
        "access_mode": "PUBLIC_API", "lifecycle": "CANDIDATE", "cost_status": "FREE",
        "terms_status": "DOCUMENTED", "attribution_required": True,
        "quota_policy": "User-Agent identificável com contato; no máximo 3 requisições concorrentes; obedecer Retry-After; limites de 2026 são dinâmicos.",
        "retention_policy": "Registrar projeto, página, intervalo, unidade, coleta, hash e atribuição; não inferir pessoas ou audiência geral.",
        "composition_policy": "CROSS_SOURCE_ELIGIBLE",
        "capabilities": ["Séries de visualizações de páginas Wikimedia", "Mudanças de atenção a entidades e conceitos"],
        "limitations": ["Mede pageviews Wikimedia, não interesse de todo o público", "Não mede intenção de assistir a vídeo", "Aplicar limites globais por usuário"],
        "adapter": None,
    },
    {
        "schema_version": SCHEMA_VERSION, "source_id": "youtube-data-api",
        "display_name": "YouTube Data/Analytics API", "source_type": "PLATFORM_ANALYTICS",
        "access_mode": "API_AUTHORIZED_OR_PUBLIC", "lifecycle": "ISOLATED", "cost_status": "QUOTA_LIMITED_FREE",
        "terms_status": "DOCUMENTED", "attribution_required": False,
        "quota_policy": "Quota por método e autorização; revalidar limites antes de cada integração.",
        "retention_policy": "Aplicar regras específicas de retenção, autorização e refresh do YouTube API Services.",
        "composition_policy": "ISOLATED",
        "capabilities": ["Métricas do próprio canal quando autorizadas", "Análise de conteúdo da plataforma dentro dos termos"],
        "limitations": ["Não combinar dados API com outras fontes em score cross-source", "Não criar rankings/estimativas proibidas", "Dados públicos e autorizados têm regras de retenção diferentes"],
        "adapter": None,
    },
    {
        "schema_version": SCHEMA_VERSION, "source_id": "tiktok-creative-center",
        "display_name": "TikTok Creative Center", "source_type": "PLATFORM_TREND",
        "access_mode": "MANUAL_PUBLIC_RESEARCH", "lifecycle": "MANUAL_ONLY", "cost_status": "UNKNOWN",
        "terms_status": "OWNER_REVIEW_REQUIRED", "attribution_required": True,
        "quota_policy": "Sem automação ou scraping; acesso manual apenas até existir API/termos oficiais aprovados.",
        "retention_policy": "Notas manuais com data, mercado, URL e captura autorizada; não armazenar dados pessoais.",
        "composition_policy": "MANUAL_ONLY",
        "capabilities": ["Pesquisa observacional de tendências e criativos públicos"],
        "limitations": ["Não presumir API pública ou permissão de scraping", "Não inferir vendas ou audiência a partir de tendências"],
        "adapter": None,
    },
]


def initialize(state) -> None:
    with state.conn() as conn:
        conn.executescript(SCHEMA)


def register_source(state, record: Mapping[str, Any]) -> dict[str, Any]:
    clean = validate_source(record)
    payload = json.dumps(clean, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    digest = hashlib.sha256(payload.encode("utf-8")).hexdigest()
    initialize(state)
    with state.conn() as conn:
        conn.execute("BEGIN IMMEDIATE")
        latest = conn.execute(
            "SELECT revision, record_sha256 FROM source_registry_revisions WHERE source_id=? ORDER BY revision DESC LIMIT 1",
            (clean["source_id"],),
        ).fetchone()
        if latest and latest["record_sha256"] == digest:
            return {"source_id": clean["source_id"], "revision": latest["revision"], "created": False}
        revision = (latest["revision"] + 1) if latest else 1
        conn.execute(
            "INSERT INTO source_registry_revisions VALUES (?, ?, ?, ?, ?)",
            (clean["source_id"], revision, payload, digest, _now()),
        )
    return {"source_id": clean["source_id"], "revision": revision, "created": True}


def seed_defaults(state) -> dict[str, int]:
    result = {"created": 0, "unchanged": 0, "revised": 0}
    for record in DEFAULT_SOURCES:
        prior = get_source(state, record["source_id"])
        saved = register_source(state, record)
        if not saved["created"]:
            result["unchanged"] += 1
        elif prior:
            result["revised"] += 1
        else:
            result["created"] += 1
    return result


def get_source(state, source_id: str) -> dict[str, Any] | None:
    if not isinstance(source_id, str) or not SOURCE_ID.fullmatch(source_id):
        raise SourceRegistryError("source_id inválido")
    initialize(state)
    with state.conn() as conn:
        row = conn.execute(
            """SELECT record_json, revision, record_sha256, recorded_at
               FROM source_registry_revisions WHERE source_id=?
               ORDER BY revision DESC LIMIT 1""",
            (source_id,),
        ).fetchone()
    if row is None:
        return None
    return {
        **json.loads(row["record_json"]),
        "revision": row["revision"],
        "record_sha256": row["record_sha256"],
        "recorded_at": row["recorded_at"],
    }


def list_sources(state, *, lifecycle: str | None = None) -> list[dict[str, Any]]:
    if lifecycle is not None and lifecycle not in LIFECYCLES:
        raise SourceRegistryError("lifecycle inválido")
    initialize(state)
    query = """
        SELECT r.record_json, r.revision, r.record_sha256, r.recorded_at
        FROM source_registry_revisions r
        JOIN (
            SELECT source_id, MAX(revision) AS revision
            FROM source_registry_revisions GROUP BY source_id
        ) latest ON latest.source_id=r.source_id AND latest.revision=r.revision
        ORDER BY r.source_id
    """
    with state.conn() as conn:
        rows = conn.execute(query).fetchall()
    items = [
        {**json.loads(row["record_json"]), "revision": row["revision"],
         "record_sha256": row["record_sha256"], "recorded_at": row["recorded_at"]}
        for row in rows
    ]
    return [item for item in items if lifecycle is None or item["lifecycle"] == lifecycle]


def source_history(state, source_id: str) -> list[dict[str, Any]]:
    if not isinstance(source_id, str) or not SOURCE_ID.fullmatch(source_id):
        raise SourceRegistryError("source_id inválido")
    initialize(state)
    with state.conn() as conn:
        rows = conn.execute(
            """SELECT revision, record_json, record_sha256, recorded_at
               FROM source_registry_revisions WHERE source_id=? ORDER BY revision""",
            (source_id,),
        ).fetchall()
    return [
        {"revision": row["revision"], "record": json.loads(row["record_json"]),
         "record_sha256": row["record_sha256"], "recorded_at": row["recorded_at"]}
        for row in rows
    ]
