#!/usr/bin/env python3
"""Busca ativa de canal: cruza, para cada mercado, dez anos de Wikipédia e o Google Trends do país, com peso, e mostra a prova do YouTube ao lado. Sem IA, R$ 0.

    python scripts/sugerir_canal.py --saida PASTA --confirm-network

Os números do YouTube vêm puros e NÃO entram na conta: nota própria com eles pede um aceite de termos que ainda não foi feito. Fonte que cai não vira zero.
Quem lê, sugere um canal e defende é o Claude, na central de aprendizado do AVP. Quem decide é o Founder. A pasta fica fora do Git.
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import os
import re
import statistics
import sys
import tomllib
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import quote, urlencode

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("tema_da_semana", ROOT / "scripts" / "tema_da_semana.py")
tema = importlib.util.module_from_spec(spec)
spec.loader.exec_module(tema)
yt, radar, radar2, trends = tema.yt, tema.quente.radar, tema.radar2, tema.quente.trends
SINAIS = {"tamanho": "Tamanho", "constancia": "Constância", "tendencia": "Tendência", "outros": "Outros idiomas", "em_alta": "Em alta hoje"}
MESES = ("jan", "fev", "mar", "abr", "mai", "jun", "jul", "ago", "set", "out", "nov", "dez")
PICO, SAZONAL, MUDOU = 2.0, 1.3, .3      # pico: o dobro do normal do ano. Sazonal: o mês passa 30% do normal em quase todo ano. Mudou: 30% em relação a antes


def config() -> tuple[dict, list[dict]]:
    cfg = tomllib.loads((ROOT / "config" / "canais_ideias.toml").read_text(encoding="utf-8"))
    opt, rows = cfg["videos"], cfg["canais"]
    if not 1 <= opt["dias_de_guarda"] <= 30 or not 1 <= opt["por_busca"] <= 50 or len(rows) * len(tema.LINGUAS) > opt["max_buscas"] or opt["max_buscas"] > 60:
        raise ValueError("config/canais_ideias.toml fora dos limites")
    if len({r["nome"] for r in rows}) != len(rows) or any(r["de"] not in ("Claude", "Founder") or not all(r.get(k) for k, _, _ in tema.LINGUAS) for r in rows):
        raise ValueError("ideia de canal incompleta ou repetida")
    cross = cfg["cruzamento"]
    if set(cross["pesos"]) != set(SINAIS) or sum(cross["pesos"].values()) != 100 or not 3 <= cross["anos"] <= 10 or any(m["idioma"] not in cross["idiomas"] or not m["trends"] for m in cross["mercados"]) or any(not r.get("artigos") or not re.compile(r["em_alta"]) for r in rows):
        raise ValueError("cruzamento incompleto ou pesos que não somam 100")
    return opt, rows, cross


# ---------------------------------------------------------------- fontes que permitem nota
def months(today: date, years: int) -> tuple[str, str]:
    """Os anos fechados mais recentes, mês a mês."""
    end = today.replace(day=1) - timedelta(days=1)
    return f"{end.year - years + end.month // 12}{end.month % 12 + 1:02d}0100", f"{end:%Y%m%d}00"


def wikipedia(source, rows: list[dict], langs: list[str], today: date, years: int) -> tuple[dict, int]:
    """{ideia: {idioma: visitas de cada mês}}. Só soma artigo com todos os meses; o que falta não conta."""
    titles, names, failed = list(dict.fromkeys(a for r in rows for a in r["artigos"])), {}, 0
    for lang in langs:
        if lang == "en":
            names["en"] = {t: t for t in titles}
            continue
        data = radar.ask(source, "https://en.wikipedia.org/w/api.php?" + urlencode({"action": "query", "format": "json", "formatversion": "2", "redirects": "1", "prop": "langlinks", "lllang": lang, "lllimit": "500", "titles": "|".join(titles)}))
        query = (data or {}).get("query") or {}
        failed += data is None
        back = {m["to"]: m["from"] for m in query.get("redirects", [])}
        names[lang] = {back.get(p["title"], p["title"]): p["langlinks"][0]["title"] for p in query.get("pages", []) if p.get("langlinks")}
    first, last = months(today, years)
    out = {r["nome"]: {} for r in rows}
    for row in rows:
        for lang in langs:
            for title in row["artigos"]:
                if title not in names[lang]:
                    continue
                data = radar.ask(source, f"https://wikimedia.org/api/rest_v1/metrics/pageviews/per-article/{lang}.wikipedia/all-access/user/{quote(names[lang][title].replace(' ', '_'), safe='')}/monthly/{first}/{last}")
                failed += data is None
                seen = [i["views"] for i in (data or {}).get("items", [])]
                if len(seen) == 12 * years:
                    old = out[row["nome"]].get(lang, [0] * len(seen))
                    out[row["nome"]][lang] = [a + b for a, b in zip(old, seen)]
    return out, failed


def shape(views: list[int], start: int) -> dict:
    """O que é normal, o que se repete todo ano e o que foi pico. Usa a mediana, que um mês fora da curva não puxa."""
    years = [views[i:i + 12] for i in range(0, len(views), 12)]
    base = [statistics.median(y) or 1 for y in years]
    share = [[y[m] / b for y, b in zip(years, base)] for m in range(12)]
    season = [(start + m) % 12 for m in range(12) if statistics.median(share[m]) >= SAZONAL and sum(x >= 1.15 for x in share[m]) >= .7 * len(years)]
    peaks = [(n, m) for n in range(len(years)) for m in range(12) if share[m][n] >= PICO and (start + m) % 12 not in season]
    now, before = statistics.median(views[-12:]), statistics.median(views[-48:-12])
    change = now / before - 1 if before else 0
    flat = [x for n, y in enumerate(years) for m, x in enumerate(y) if (n, m) not in peaks]
    steady = statistics.quantiles(flat, n=10)[0] / (statistics.median(flat) or 1)
    kind = "sazonal" if season else "vive de picos" if len(peaks) >= .05 * len(views) else "mudando" if abs(change) >= MUDOU else "constante"
    return {"normal": round(statistics.median(views[-36:])), "tendencia": round(100 * change), "constancia": steady * (1 - len(peaks) / len(views)), "tipo": kind,
            "meses": [MESES[m] for m in season], "picos": [n * 12 + m for n, m in peaks]}


def hot(rows: list[dict], lands: list[str], fetch) -> dict[str, dict[str, int]] | None:
    """{ideia: {país: quantas buscas em alta falam dela, no título ou na notícia}}. Nenhum país respondeu: None."""
    feeds = {}
    for land in lands:
        try:
            feeds[land] = [tema.html.unescape(i) for i in re.findall(r"<item>(.*?)</item>", fetch(land).decode("utf-8", "replace"), re.S)]
        except (ValueError, OSError):
            continue
    return {r["nome"]: {land: sum(bool(re.search(r["em_alta"], i, re.I)) for i in items) for land, items in feeds.items()} for r in rows} if feeds else None


def places(values: dict[str, float]) -> dict[str, float]:
    """Posição de 0 a 1 dentro da própria fonte; empate divide. Números de fontes diferentes nunca se somam."""
    n = len(values) - 1
    return {k: (sum(x < v for x in values.values()) + (sum(x == v for x in values.values()) - 1) / 2) / n if n > 0 else .5 for k, v in values.items()}


def market(rows: list[dict], weights: dict, lang: str, lands: list[str], shapes: dict, rising: dict | None) -> list[dict]:
    """A conta de um mercado: o idioma dele, o Google Trends do país dele e, com pouco peso, como a ideia vai nos outros idiomas."""
    mine = {k: v[lang] for k, v in shapes.items() if lang in v}
    others = {x: places({k: v[x]["normal"] for k, v in shapes.items() if x in v}) for x in {y for v in shapes.values() for y in v} - {lang}}
    heat = {k: sum(v[x] for x in lands if x in v) for k, v in (rising or {}).items() if any(x in v for x in lands)}
    signs = {"tamanho": places({k: v["normal"] for k, v in mine.items()}), "constancia": places({k: v["constancia"] for k, v in mine.items()}), "tendencia": places({k: v["tendencia"] for k, v in mine.items()}),
             "outros": places({k: statistics.mean(o[k] for o in others.values() if k in o) for k in shapes if any(k in o for o in others.values())}), "em_alta": places(heat)}
    out = []
    for r in rows:
        have = {s: signs[s][r["nome"]] for s in SINAIS if r["nome"] in signs[s]}
        known = sum(weights[s] for s in have)
        out.append({"tema": r["nome"], "de": r["de"], "sinais": {s: round(100 * v) for s, v in have.items()}, "nota": round(100 * sum(weights[s] * v for s, v in have.items()) / known) if known else None,
                    "conhecido": known, "forma": mine.get(r["nome"])})
    return sorted(out, key=lambda x: (x["nota"] is None, -(x["nota"] or 0)))


def table(data: dict) -> list[str]:
    w, first = data["pesos"], data["primeiro_mes"]
    when = lambda n: f"{MESES[(first[1] - 1 + n) % 12]}/{first[0] + (first[1] - 1 + n) // 12}"
    out = ["## Um mercado por vez, sem YouTube", "", "De 0 a 100, só entre estas ideias. Peso: " + ", ".join(f"{SINAIS[k].lower()} {v}" for k, v in w.items()) + ". É proposta, não medição.", ""]
    for m in data["mercados"]:
        out += [f"### {tema.esc(m['nome'])}", "", "| Ideia | De quem | Conta | Tipo de procura | Normal por mês | Tendência | Picos tirados da conta | " + " | ".join(SINAIS.values()) + " |", "| --- " * (7 + len(SINAIS)) + "|"]
        for r in m["conta"]:
            f = r["forma"]
            kind = "sem dado" if not f else f["tipo"] + (f": {', '.join(f['meses'])}" if f["meses"] else "")
            peaks = "-" if not f or not f["picos"] else ", ".join(when(n) for n in f["picos"][-5:]) + (f" e mais {len(f['picos']) - 5}" if len(f["picos"]) > 5 else "")
            out.append(f"| {tema.esc(r['tema'])} | {r['de']} | {'sem dado' if r['nota'] is None else r['nota']}{'' if r['conhecido'] in (0, 100) else ' (faltou fonte)'} | {kind} | {tema.dots(f['normal']) if f else '-'} | {format(f['tendencia'], '+d') + '%' if f else '-'} | {peaks} | "
                       + " | ".join(str(r["sinais"].get(s, "não respondeu")) for s in SINAIS) + " |")
        out.append("")
    return [*out, f"**Como ler:** *constante* quase não muda; *sazonal* sobe nos mesmos meses todo ano; *vive de picos* depende de acontecimento; *mudando* subiu ou caiu 30% ou mais contra os três anos anteriores. Normal é a mediana de três anos, que um mês fora da curva não puxa.", "",
            f"Fontes: visitas da Wikimedia (CC0), {data['anos']} anos, **por idioma e não por país**; [Google Trends](https://www.google.com/trends) do país, um dia só. Pedidos sem resposta: {data['falhas']}. A Wikipédia vem perdendo visitas em geral, então queda sozinha não condena a ideia. Cada uma é medida por até quatro artigos escolhidos à mão. Visita é interesse no assunto, não em vídeo.", ""]


def run(now: datetime, api, pause: float = 3.0, source=None, fetch=None) -> dict:
    opt, rows, rule = config()
    wiki, failed = wikipedia(source or radar2.Patient(), rows, rule["idiomas"], now.date(), rule["anos"])
    first = months(now.date(), rule["anos"])[0]
    shapes = {k: {lang: shape(v, int(first[4:6]) - 1) for lang, v in langs.items()} for k, langs in wiki.items()}
    rising = hot(rows, [x for m in rule["mercados"] for x in m["trends"]], fetch or trends.fetch_rss)
    themes = [{"tema": r["nome"], "de": r["de"], "buscas": {k: r[k] for k, _, _ in tema.LINGUAS}} for r in rows]
    spots = {m["idioma"]: m["youtube"] for m in rule["mercados"]}
    return {"schema": "biblr.sugerir-canal.v1", "data": now.date().isoformat(), "apagar_ate": (now.date() + timedelta(days=opt["dias_de_guarda"])).isoformat(), "anos": rule["anos"], "primeiro_mes": [int(first[:4]), int(first[4:6])],
            "pesos": rule["pesos"], "falhas": failed, "mercados": [{"nome": m["nome"], "conta": market(rows, rule["pesos"], m["idioma"], m["trends"], shapes, rising)} for m in rule["mercados"]],
            "cortes": opt, "temas": themes, "prova": tema.evidence(opt, themes, api, now, pause, tuple((k, spots.get(k, land), n) for k, land, n in tema.LINGUAS))}


def page(data: dict) -> str:
    opt, stop = data["cortes"], data["prova"]["parou_por"]
    out = [f"# Ideias de canal, {data['data']}", "", "O parecer fica na central de aprendizado.", "", *table(data), "## Prova em vídeo, ao lado", "", "Na ordem do arquivo, não de melhor para pior. **Não entrou na conta.**", ""]
    if stop:
        out += [f"> **ATENÇÃO:** a busca parou antes do fim ({tema.esc(stop)}). Ideia sem prova não é ideia ruim.", ""]
    for row in data["temas"]:
        out += [f"### {tema.esc(row['tema'])}", "", f"Ideia do {row['de']}.", "", *tema.proof(data, row["tema"])]
    return "\n".join([*out, "---", "", f"Fonte YouTube, lida em {data['data']}. **Apagar até {data['apagar_ate']}.** Só vídeos dos últimos {opt['dias']} dias, com {tema.dots(opt['minimo_visualizacoes'])} visualizações ou mais, "
                      f"em canais com até {tema.dots(opt['maximo_inscritos'])} inscritos; no máximo {opt['mostrar']} por idioma. Pode vir vídeo de outro assunto, anúncio pago não aparece e visualização não é lucro. "
                      "Sem IA, R$ 0. [Termos do YouTube](https://www.youtube.com/t/terms).", ""])


def main(argv=None, get=yt.http_get, source=None, fetch=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--saida", type=Path, required=True)
    parser.add_argument("--confirm-network", action="store_true")
    args = parser.parse_args(argv)
    try:
        folder, key = args.saida.resolve(), os.environ.get("YOUTUBE_API_KEY", "").strip()
        if not args.confirm_network or folder.exists() or yt.inside_git(folder) or not key:
            raise ValueError("use --confirm-network, uma pasta nova fora do Git e YOUTUBE_API_KEY")
        data = run(datetime.now(timezone.utc).replace(microsecond=0), yt.Api(key, config()[0]["max_buscas"], 80, get), 3.0 if get is yt.http_get else 0, source, fetch)
    except (ValueError, OSError, KeyError, TypeError) as exc:
        print(f"sugerir_canal: {type(exc).__name__}: {str(exc)[:200]}", file=sys.stderr)
        return 2
    folder.mkdir(parents=True)
    (folder / "canais.md").write_text(page(data), encoding="utf-8")
    # O log é público e dura mais que os dados do YouTube: só contagem.
    print(json.dumps({"ideias": len(data["temas"]), "sem_resposta": data["falhas"], "com_conta": sum(r["forma"] is not None for m in data["mercados"] for r in m["conta"]), "pedidos": data["prova"]["pedidos"], "parou_por": data["prova"]["parou_por"]}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
