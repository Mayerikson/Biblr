#!/usr/bin/env python3
"""Busca ativa de canal: cruza Wikipédia em vários idiomas e Google Trends em vários países, com peso, e mostra a prova do YouTube ao lado. Sem IA, R$ 0.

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
SINAIS = {"tamanho": "Tamanho", "crescendo": "Crescendo", "paises": "Vários idiomas", "em_alta": "Em alta hoje"}


def config() -> tuple[dict, list[dict]]:
    cfg = tomllib.loads((ROOT / "config" / "canais_ideias.toml").read_text(encoding="utf-8"))
    opt, rows = cfg["videos"], cfg["canais"]
    if not 1 <= opt["dias_de_guarda"] <= 30 or not 1 <= opt["por_busca"] <= 50 or len(rows) * len(tema.LINGUAS) > opt["max_buscas"] or opt["max_buscas"] > 60:
        raise ValueError("config/canais_ideias.toml fora dos limites")
    if len({r["nome"] for r in rows}) != len(rows) or any(r["de"] not in ("Claude", "Founder") or not all(r.get(k) for k, _, _ in tema.LINGUAS) for r in rows):
        raise ValueError("ideia de canal incompleta ou repetida")
    cross = cfg["cruzamento"]
    if set(cross["pesos"]) != set(SINAIS) or sum(cross["pesos"].values()) != 100 or any(not r.get("artigos") or not re.compile(r["em_alta"]) for r in rows):
        raise ValueError("cruzamento incompleto ou pesos que não somam 100")
    return opt, rows, cross


# ---------------------------------------------------------------- fontes que permitem nota
def months(today: date) -> tuple[str, str]:
    """Os 24 meses fechados mais recentes."""
    end = today.replace(day=1) - timedelta(days=1)
    return f"{end.year - 2 + end.month // 12}{end.month % 12 + 1:02d}0100", f"{end:%Y%m%d}00"


def wikipedia(source, rows: list[dict], langs: list[str], today: date) -> tuple[dict, int]:
    """{ideia: {idioma: [visitas do último ano, do ano anterior]}}. Só soma artigo com os 24 meses; o que falta não conta."""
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
    first, last = months(today)
    out = {r["nome"]: {} for r in rows}
    for row in rows:
        for lang in langs:
            for title in row["artigos"]:
                if title not in names[lang]:
                    continue
                url = f"https://wikimedia.org/api/rest_v1/metrics/pageviews/per-article/{lang}.wikipedia/all-access/user/{quote(names[lang][title].replace(' ', '_'), safe='')}/monthly/{first}/{last}"
                data = radar.ask(source, url)
                failed += data is None
                seen = [i["views"] for i in (data or {}).get("items", [])]
                if len(seen) == 24:
                    got = out[row["nome"]].setdefault(lang, [0, 0])
                    got[0], got[1] = got[0] + sum(seen[12:]), got[1] + sum(seen[:12])
    return out, failed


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


def cross(rows: list[dict], weights: dict, wiki: dict, rising: dict | None) -> list[dict]:
    total = {k: [sum(x[i] for x in v.values()) for i in (0, 1)] for k, v in wiki.items() if v}
    by_lang = {lang: places({k: v[lang][0] for k, v in wiki.items() if lang in v}) for lang in {x for v in wiki.values() for x in v}}
    signs = {"tamanho": places({k: v[0] for k, v in total.items()}), "crescendo": places({k: v[0] / v[1] for k, v in total.items() if v[1]}),
             "paises": places({k: sum(by_lang[x][k] >= .5 for x in by_lang if k in by_lang[x]) for k in total}),
             "em_alta": places({k: sum(n > 0 for n in v.values()) for k, v in rising.items()}) if rising else {}}
    out = []
    for r in rows:
        name, have = r["nome"], {s: signs[s][r["nome"]] for s in SINAIS if r["nome"] in signs[s]}
        known = sum(weights[s] for s in have)
        out.append({"tema": name, "de": r["de"], "sinais": {s: round(100 * v) for s, v in have.items()}, "nota": round(100 * sum(weights[s] * v for s, v in have.items()) / known) if known else None, "conhecido": known,
                    "visitas_mes": round(total[name][0] / 12) if name in total else None, "mudanca": round(100 * (total[name][0] / total[name][1] - 1)) if name in total and total[name][1] else None,
                    "por_idioma": {lang: [round(a / 12), round(100 * (a / b - 1)) if b else None] for lang, (a, b) in wiki.get(name, {}).items()}, "alta": {land: n for land, n in (rising or {}).get(name, {}).items() if n}})
    return sorted(out, key=lambda x: (x["nota"] is None, -(x["nota"] or 0)))


def table(data: dict) -> list[str]:
    c, w = data["cruzamento"], data["pesos"]
    out = [f"## Cruzamento das fontes, sem YouTube", "", f"De 0 a 100, só entre estas ideias. Peso: " + ", ".join(f"{SINAIS[k].lower()} {v}" for k, v in w.items()) + ". É proposta, não medição.", "",
           "| Ideia | De quem | Conta | " + " | ".join(SINAIS.values()) + " | Visitas por mês na Wikipédia | Em um ano |", "| --- " * (5 + len(SINAIS)) + "|"]
    for r in c:
        out.append(f"| {tema.esc(r['tema'])} | {r['de']} | {'sem dado' if r['nota'] is None else r['nota']}{'' if r['conhecido'] in (0, 100) else ' (faltou fonte)'} | " + " | ".join(str(r["sinais"].get(s, "não respondeu")) for s in SINAIS)
                   + f" | {'-' if r['visitas_mes'] is None else tema.dots(r['visitas_mes'])} | {'-' if r['mudanca'] is None else format(r['mudanca'], '+d') + '%'} |")
    out += ["", "**Por idioma:** visitas por mês e mudança em um ano.", "", "| Ideia | " + " | ".join(data["idiomas"]) + " | Em alta hoje em |", "| --- " * (2 + len(data["idiomas"])) + "|"]
    for r in c:
        cell = lambda x: "-" if x is None else f"{tema.dots(x[0])} ({'-' if x[1] is None else format(x[1], '+d') + '%'})"
        out.append(f"| {tema.esc(r['tema'])} | " + " | ".join(cell(r["por_idioma"].get(lang)) for lang in data["idiomas"]) + f" | {', '.join(r['alta']) or '-'} |")
    return [*out, "", f"Fontes: visitas da Wikimedia (CC0), 24 meses; [Google Trends](https://www.google.com/trends), um dia só. Pedidos sem resposta: {data['falhas']}. Cada ideia é medida por quatro artigos escolhidos à mão; outra escolha muda o resultado. Visita é interesse no assunto, não em vídeo.", ""]




def run(now: datetime, api, pause: float = 3.0, source=None, fetch=None) -> dict:
    opt, rows, rule = config()
    wiki, failed = wikipedia(source or radar2.Patient(), rows, rule["idiomas"], now.date())
    rising = hot(rows, rule["paises"], fetch or trends.fetch_rss)
    themes = [{"tema": r["nome"], "de": r["de"], "buscas": {k: r[k] for k, _, _ in tema.LINGUAS}} for r in rows]
    return {"schema": "biblr.sugerir-canal.v1", "data": now.date().isoformat(), "apagar_ate": (now.date() + timedelta(days=opt["dias_de_guarda"])).isoformat(),
            "pesos": rule["pesos"], "idiomas": rule["idiomas"], "falhas": failed, "cruzamento": cross(rows, rule["pesos"], wiki, rising), "cortes": opt, "temas": themes, "prova": tema.evidence(opt, themes, api, now, pause)}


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
    print(json.dumps({"ideias": len(data["temas"]), "sem_resposta": data["falhas"], "com_conta": sum(r["nota"] is not None for r in data["cruzamento"]), "pedidos": data["prova"]["pedidos"], "parou_por": data["prova"]["parou_por"]}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
