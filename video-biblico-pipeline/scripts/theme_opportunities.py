#!/usr/bin/env python3
"""Decisão de oportunidade por tema, nos dois modos e com a mesma regra. Sem rede e sem gravar arquivo.

    python scripts/theme_opportunities.py recomendar --mercado br-youtube-horizontal --data 2026-12-25
    python scripts/theme_opportunities.py avaliar    --mercado br-youtube-horizontal --data 2026-12-25 --tema "Neemias"
    ... --youtube youtube.json    # quadro separado, só na tela; nunca entra na decisão

Reusa vbp.editorial_opportunity (nota e viabilidade) e os sinais guardados por market_signals.py. O que
acrescenta: liga a leitura da Wikipédia à dimensão `attention` e aplica uma regra de decisão explícita.
A regra é uma proposta, não foi calibrada com resultados. "produzir" não sai daqui: exige demanda medida.
"""
from __future__ import annotations

import argparse
import json
import re
import statistics
import sys
import tomllib
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from vbp.editorial_opportunity import assess_topic, review_production_feasibility  # noqa: E402
from vbp.intelligence_registry import normalize_alias  # noqa: E402

DATA = ROOT / "data" / "mercados"
CAMPOS = ("atlas", "sazonal", "diferenciacao", "custo", "risco", "pertinencia_youtube", "concorrencia")
ATLAS = ("boa", "parcial", "ruim")


def load(market: str, day: str, folder: Path = DATA) -> tuple[dict, dict]:
    if not re.fullmatch(r"[a-z0-9-]{3,60}", market) or date.fromisoformat(day).isoformat() != day:
        raise ValueError("mercado ou data inválidos")
    base = folder / market / day
    signals = json.loads((base / "sinais.json").read_text(encoding="utf-8"))
    reading = tomllib.loads((base / "leitura.toml").read_text(encoding="utf-8"))
    ids = [t["id"] for t in reading["temas"]]
    if reading["mercado"] != market or signals["mercado"] != market or len(set(ids)) != len(ids):
        raise ValueError("leitura de outro mercado ou com tema repetido")
    for theme in reading["temas"]:
        if any(field not in theme for field in CAMPOS) or theme["atlas"] not in ATLAS:
            raise ValueError(f"leitura incompleta: {theme['id']}")
    return signals, reading


def steady_views(theme: dict, months: list[str]) -> float | None:
    """Menor das medianas mensais fora da época. Uma alta de um mês só não conta como interesse constante."""
    by_month = (theme.get("wikipedia") or {}).get("mediana_diaria_por_mes", {})
    return min(by_month[m] for m in months) if all(m in by_month for m in months) else None


def decide(theme: dict | None, views: float | None, cut: float) -> tuple[str, str, str]:
    """(código do contrato editorial, decisão, motivo). A mesma função serve aos dois modos."""
    if theme is None:
        return "INSUFFICIENT_DATA", "não sei", "tema sem leitura editorial e sem sinal coletado"
    if theme["sazonal"]:
        return "WAIT_FOR_WINDOW", "não produzir agora", f"tema de época: {theme['sazonal']}"
    if theme["atlas"] == "ruim":
        return "DO_NOT_RECOMMEND", "não produzir", "a história não tem percurso ou lugar para o estilo Atlas"
    if views is None:
        return "INSUFFICIENT_DATA", "não sei", "nenhum sinal de interesse válido para este tema"
    if views < cut:
        return "RESEARCH_MORE", "não sei", "leitura constante abaixo do meio do grupo"
    if theme["atlas"] == "parcial":
        return "RESEARCH_MORE", "não sei", "há leitura, mas falta um recorte que funcione no mapa"
    return "TEST_SMALL", "testar", "leitura constante na metade de cima do grupo e história com percurso"


def evaluate(signals: dict, reading: dict) -> list[dict]:
    months, stored = reading["meses_fora_da_epoca"], {t["id"]: t for t in signals["temas"]}
    invalid = {t["id"] for t in reading["temas"] if t.get("sinal_invalido")}
    views = {k: v for k, t in stored.items() if (v := steady_views(t, months)) is not None and k not in invalid}
    cut = statistics.median(views.values())
    results = []
    for theme in reading["temas"]:
        value, article = views.get(theme["id"]), stored.get(theme["id"], {}).get("artigo")
        dimensions = {}
        if value is not None:  # posição dentro do grupo, 0 a 100; leitura é atenção, nunca `demand`
            below = sum(other < value for other in views.values())
            dimensions["attention"] = {
                "score": round(100 * below / (len(views) - 1), 1), "evidence_count": 1,
                "source_ids": [f"wikimedia.pageviews:{article}"], "provider_ids": ["wikimedia"],
                "source_policy": "cross_source_composable"}
        code, decision, reason = decide(theme, value, cut)
        results.append({
            "id": theme["id"], "nome": theme["nome"], "codigo": code, "decisao": decision, "motivo": reason,
            "leitura_constante": value, "corte_do_grupo": cut, "artigo": article, "meses": months,
            "coletado_em": signals["coletado_em"], "editorial": theme,
            "nota": assess_topic(theme["nome"], dimensions, evidence_confidence="D" if dimensions else "UNKNOWN"),
            "viabilidade": review_production_feasibility(theme["nome"], reading["viabilidade"])})
    order = ("testar", "não sei", "não produzir agora", "não produzir")
    return sorted(results, key=lambda r: (order.index(r["decisao"]), -(r["leitura_constante"] or 0), r["id"]))


def find(results: list[dict], text: str) -> dict | None:
    """Só nome, id ou apelido exatos. Não adivinha tema parecido."""
    wanted = normalize_alias(text)
    hits = [r for r in results
            if wanted in {normalize_alias(n) for n in (r["id"], r["nome"], *r["editorial"].get("apelidos", []))}]
    return hits[0] if len(hits) == 1 else None


def number(value: float | None) -> str:
    return "sem dado" if value is None else f"{value:g}".replace(".", ",")


def card(result: dict | None, text: str) -> str:
    if result is None:
        _, decision, reason = decide(None, None, 0)
        return (f"## {text}\n\n**Decisão: {decision}** ({reason}).\n\nPara avaliar: acrescentar o tema a `leitura.toml` "
                "e ao perfil do mercado, e autorizar uma coleta. Falta de dado não é falta de interesse.")
    e, note = result["editorial"], result["nota"]
    signal = e.get("sinal_invalido") or (
        f"{number(result['leitura_constante'])} leituras por dia do artigo \"{result['artigo']}\"; meio do grupo: "
        f"{number(result['corte_do_grupo'])}. Fonte: Wikimedia, {' e '.join(result['meses'])}, coletado em {result['coletado_em'][:10]}"
        if result["leitura_constante"] is not None else "nenhum sinal coletado para este tema")
    score = note["opportunity_score"]
    return "\n".join([
        f"## {result['nome']}", "", f"**Decisão: {result['decisao']}** ({result['motivo']}).", "",
        f"- Demanda: não medida. Indício de interesse: {signal}.",
        f"- Concorrência (leitura de títulos, sem número): {e['concorrencia']}",
        f"- Diferenciação (hipótese): {e['diferenciacao']}",
        f"- Encaixe no Atlas: {e['atlas']}", f"- Custo: R$ 0; esforço: {e['custo']}", f"- Risco: {e['risco']}",
        f"- Pertinência dos vídeos lidos: {e['pertinencia_youtube']}",
        f"- Nota geral: {'não calculada' if score is None else score}; {note['weight_coverage']:.0%} do peso tem dado; "
        f"faltam {', '.join(note['required_dimensions_missing']) or 'nenhuma obrigatória'}",
        f"- Viabilidade: {result['viabilidade']['status']}"])


def youtube_table(path: Path, theme_id: str, today: date) -> str:
    """Linhas da API sem alteração, na ordem do YouTube. Não soma, não ordena e não grava."""
    raw = json.loads(path.read_text(encoding="utf-8"))
    if today > date.fromisoformat(raw["apagar_ou_renovar_ate"]):
        raise ValueError("dados do YouTube vencidos: apague o arquivo")
    cell = lambda text: re.sub(r"[|\r\n]+", " ", str(text))  # noqa: E731
    lines = [f"### Quadro separado — fonte: {raw['fonte']}", "",
             f"Coletado em {raw['coletado_em'][:10]}. Apagar até {raw['apagar_ou_renovar_ate']}. Não entra na decisão acima.", ""]
    lists = [item for item in raw["listas"] if item["tema"] == theme_id]
    for item in lists:
        lines += [f"Lista: {item['lista']}", "", "| Vídeo | Canal | Data | Visualizações | Link |", "|---|---|---|---:|---|"]
        for key in item["videos"]:
            if video := raw["videos"].get(key):
                s = video["snippet"]
                lines.append(f"| {cell(s['title'])} | {cell(s['channelTitle'])} | {s['publishedAt'][:10]} | "
                             f"{video['statistics'].get('viewCount', 'não informado')} | https://www.youtube.com/watch?v={key} |")
        lines.append("")
    return "\n".join(lines if lists else lines + ["Nenhuma busca foi feita para este tema."])


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("modo", choices=("recomendar", "avaliar"))
    parser.add_argument("--mercado", required=True)
    parser.add_argument("--data", required=True, help="pasta da coleta, AAAA-MM-DD")
    parser.add_argument("--tema", help="obrigatório em `avaliar`")
    parser.add_argument("--youtube", type=Path, help="youtube.json temporário; só mostra na tela")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    try:
        if (args.modo == "avaliar") != bool(args.tema and args.tema.strip()):
            raise ValueError("--tema vai com `avaliar`, e só com ele")
        signals, reading = load(args.mercado, args.data)
        results = evaluate(signals, reading)
        chosen = [find(results, args.tema)] if args.tema else results
        if args.json:
            if args.youtube:
                raise ValueError("--youtube não sai em --json, para os dados não serem guardados")
            print(json.dumps(chosen, ensure_ascii=False, indent=1))
            return 0
        print(f"Público: {signals['perfil']['publico']}, não medido por nenhuma fonte. Regra não calibrada; quem decide é o Founder.\n")
        if not args.tema:
            print("| Tema | Decisão | Leitura constante por dia | Atlas | Motivo |\n|---|---|---:|---|---|")
            for r in results:
                print(f"| {r['nome']} | {r['decisao']} | {number(r['leitura_constante'])} | {r['editorial']['atlas']} | {r['motivo']} |")
            print("\nCandidatos não validados: " + "; ".join(reading["candidatos_nao_validados"]) + ".\n")
            chosen = [r for r in results if r["decisao"] == "testar"]
        for r in chosen:
            print(card(r, args.tema or "") + "\n")
            if args.youtube and r:
                print(youtube_table(args.youtube, r["id"], date.today()) + "\n")
        return 0
    except (ValueError, OSError, KeyError) as exc:
        print(f"theme_opportunities: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
