#!/usr/bin/env python3
"""Modo quente do radar, para qualquer assunto: sugere até 5 temas em alta ou avalia um tema digitado. Sem IA, sem chave e sem custo.

    python scripts/radar_quente.py --canal turma-do-polvo --saida PASTA --confirm-network                         # SUGERIR
    python scripts/radar_quente.py --canal turma-do-polvo --tema "eclipse do Sol" --saida PASTA --confirm-network  # AVALIAR

Desligado por canal: a ficha em config/quente/<canal>.toml nasce com quente = false, e só --ensaio roda assim mesmo.
A nota de 0 a 100 é estimativa e junta quatro partes: interesse subindo, combina com o canal, dá tempo e é seguro.
Parte sem dado fica "não sei" e sai da conta; nunca vira zero. Não usa dado do YouTube. Não agenda e não publica.
Reusa o leitor do Google Trends, as visitas da Wikipédia, o gravador e os filtros do Radar 2, sem mudá-los.
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import math
import re
import statistics
import sys
import tomllib
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
from pathlib import Path
from urllib.parse import quote, urlencode, urlsplit

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("radar2", ROOT / "scripts" / "radar2.py")
radar2 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(radar2)
radar, market, trends, pais, clean = radar2.radar, radar2.market, radar2.trends, radar2.pais, radar2.clean

PARTES = {"subindo": "Interesse subindo", "combina": "Combina com o canal", "tempo": "Dá tempo", "seguro": "É seguro"}
JANELA = {"hoje": 24, "esta semana": 168}     # horas; "qualquer época" não tem fim
MAX_REQUESTS = 250
VAZIAS = {"o", "a", "os", "as", "um", "uma", "de", "do", "da", "dos", "das", "no", "na", "e", "em", "que", "é", "por", "para", "como", "hoje", "the", "of", "an", "in", "is", "why", "how", "el", "la", "los", "las", "del", "en", "y"}


# ---------------------------------------------------------------- ficha
def load(canal: str, folder: Path | None = None) -> tuple[dict, dict]:
    folder = folder or ROOT / "config"
    regras = tomllib.loads((folder / "quente.toml").read_text(encoding="utf-8"))
    if not re.fullmatch(r"[a-z0-9-]{3,40}", canal) or not (folder / "quente" / f"{canal}.toml").is_file():
        raise ValueError("canal sem ficha em config/quente/")
    ficha = tomllib.loads((folder / "quente" / f"{canal}.toml").read_text(encoding="utf-8"))
    if sum(regras["pesos"].values()) != 100 or set(regras["pesos"]) != set(PARTES):
        raise ValueError("os pesos precisam somar 100")
    if type(ficha["quente"]) is not bool or ficha["publico"] not in ("infantil", "geral") or ficha["modo"] not in ("planejamento", "quente", "os dois"):
        raise ValueError(f"ficha {canal}: quente, publico ou modo inválido")
    if not ficha["paises"] or set(ficha["paises"]) - set(regras["idiomas"]) or ficha["idioma"] not in regras["idiomas"].values():
        raise ValueError(f"ficha {canal}: país ou idioma não aceito")
    if not ficha["combina"] or set(ficha["combina"]) - set(regras["areas"]) or not all(0 <= v <= 100 for v in ficha["combina"].values()):
        raise ValueError(f"ficha {canal}: área desconhecida ou nota fora de 0 a 100")
    regras["_delicado"] = words(regras["delicados"])
    for area in regras["areas"].values():
        area["_palavras"] = words(area["palavras"])
    regras["_radar2"] = radar2.config()
    return regras, ficha


def words(patterns: list[str]) -> re.Pattern:
    return re.compile(r"(?<!\w)(?:" + "|".join(patterns) + r")(?!\w)", re.I)


def area_of(regras: dict, text: str, least: int = 1) -> str | None:
    """A área com mais palavras diferentes no texto. Menos que o mínimo: não sei."""
    count = {key: len({m.casefold() for m in area["_palavras"].findall(text)}) for key, area in regras["areas"].items()}
    top = max(count, key=count.get)
    return top if count[top] >= least else None


def page_area(regras: dict, page: dict | None) -> str | None:
    """Nome e descrição do artigo mandam. As categorias só valem com duas palavras: "supermercado" está em "invenções americanas" e não é tecnologia."""
    return page and (area_of(regras, f"{page['artigo']} . {page['descricao']}") or area_of(regras, " . ".join(page["categorias"]), 2))


def main_words(text: str) -> set[str]:
    return set(re.findall(r"\w+", text.casefold())) - VAZIAS


# ---------------------------------------------------------------- fontes
def listen(raw: dict) -> market.Recorder:
    """O gravador de sempre. As manchetes ficam só na memória, para entender o assunto; na página saem o link e o nome do veículo."""
    def rss(geo):
        raw[geo] = trends.fetch_rss(geo)
        return raw[geo]
    return market.Recorder(MAX_REQUESTS, fetcher=radar2.Patient(), rss=rss)


def hot(ficha: dict, source, raw: dict) -> dict[str, list[dict]]:
    out = {}
    for geo in ficha["paises"]:
        try:
            reduced = source.rss(geo)
            out[geo] = trends.parse_rss(raw.get(geo, reduced), geo)
        except (ValueError, OSError):
            continue
    return out


def look(source, lang: str, titles: list[str]) -> dict[str, dict]:
    """Nome final, descrição e categorias de cada artigo. A chave é o título pedido."""
    out = {}
    for at in range(0, len(titles), 20):
        part = titles[at:at + 20]
        data = radar.ask(source, f"https://{lang}.wikipedia.org/w/api.php?" + urlencode({"action": "query", "format": "json", "formatversion": "2", "redirects": "1",
                         "prop": "description|categories|pageprops|langlinks", "clshow": "!hidden", "cllimit": "500", "ppprop": "disambiguation",
                         "lllang": "en" if lang == "pt" else "pt", "lllimit": "500", "titles": "|".join(part)}))
        query = (data or {}).get("query") or {}
        moved = {r["from"]: r["to"] for key in ("normalized", "redirects") for r in query.get(key, [])}
        pages = {p["title"]: p for p in query.get("pages", []) if not p.get("missing") and not p.get("invalid") and "disambiguation" not in p.get("pageprops", {})}
        for title in part:
            final = moved.get(moved.get(title, title), moved.get(title, title))
            if final in pages:
                page = pages[final]
                out[title] = {"idioma": lang, "artigo": final, "descricao": page.get("description") or "", "outro": ((page.get("langlinks") or [{}])[0]).get("title"),
                              "categorias": [c["title"].split(":", 1)[-1] for c in page.get("categories", [])]}
    return out


def article(source, lang: str, theme: str) -> dict | None:
    """O artigo do tema: o de mesmo nome ou, na busca da Wikipédia, o primeiro que tem todas as palavras do tema. Sem certeza, nenhum."""
    title = theme[0].upper() + theme[1:]
    if not re.search(r"[|\[\]{}<>#]", title):
        if page := look(source, lang, [title]).get(title):
            return page
    data = radar.ask(source, f"https://{lang}.wikipedia.org/w/api.php?" + urlencode({"action": "query", "format": "json", "formatversion": "2", "list": "search", "srlimit": "5", "srprop": "", "srsearch": theme}))
    need = {w[:5] for w in main_words(theme)}
    for row in ((data or {}).get("query") or {}).get("search", []):
        have = main_words(row["title"])
        if need and len(have) <= len(need) + 1 and all(any(h.startswith(n) for h in have) for n in need):
            return look(source, lang, [row["title"]]).get(row["title"])
    return None


def jumps(regras: dict, ficha: dict, source, now: datetime) -> list[dict]:
    """Páginas que mais subiram em cada país: último dia da lista contra 3 e 7 dias antes. Fora da lista antiga, vale o piso dela, que é o máximo que podia ter."""
    last, found = now.date() - timedelta(days=pais.DAY_LAG), []
    for geo in ficha["paises"]:
        project, days = f"{regras['idiomas'][geo]}.wikipedia", []
        for back in (0, 3, 7):
            day = last - timedelta(days=back)
            try:
                rows = pais.convert(source.fetch(pais.build_url(geo, day)).data, country=geo, day=day, captured_at=now).articles
            except (ValueError, OSError):
                continue
            if rows:
                days.append((back, {r.title: r.views_ceil for r in rows if r.project == project}, min(r.views_ceil for r in rows)))
        if len(days) < 2 or days[0][0]:
            continue
        grown = {t: v / statistics.median(old.get(t, floor) for _, old, floor in days[1:]) for t, v in days[0][1].items() if not re.search(r"^[^\W\d]+:\S|^(Página principal|Main Page)$|^Lista |^List of ", t)}
        found += [{"pais": geo, "idioma": regras["idiomas"][geo], "titulo": t} for t in sorted(grown, key=grown.get, reverse=True)[:regras["saltos_por_pais"]] if grown[t] >= 1.5]
    return found


def coverage(rows: list[dict]) -> dict[str, dict]:
    out = {}
    for name, host in (("Google Trends", "trends.google.com"), ("Wikipédia", "wikipedia.org"), ("Visitas da Wikimedia", "wikimedia.org")):
        mine = [r for r in rows if (urlsplit(r["url"]).hostname or "").endswith(host)]
        bad = [r for r in mine if r["status"] != "OK" and "HTTP 404" not in r["status"]]
        out[name] = {"pedidos": len(mine), "falhas": len(bad), "estado": "não consultada" if not mine else "caiu" if len(bad) == len(mine) else "respondeu pela metade" if bad else "respondeu"}
    return out


# ---------------------------------------------------------------- as quatro partes
def rising(ficha: dict, source, page: dict | None, hits: list[dict], now: datetime) -> dict:
    """Wikipédia: 50 é estável, 75 é o dobro, 25 é a metade, pela mediana de 3 dias contra os 9 anteriores. Google Trends: de 80 a 100. Vale o maior."""
    marks, proof = [], []
    if page:
        for lang, name in ((page["idioma"], page["artigo"]), ("en" if page["idioma"] == "pt" else "pt", page["outro"])):
            seen = radar2.visits({"dias": 3}, source, f"{lang}.wikipedia", name, now) if name else None
            if seen and seen["mudanca"] is not None:
                marks.append(max(0, min(100, round(50 + 25 * math.log2(max(0.01, 1 + seen["mudanca"] / 100))))))
                proof.append({"texto": f"Wikipédia em {lang}, “{clean(name)}”: {radar2.number(seen['por_dia'])} visitas por dia, {seen['mudanca']:+d}%", "link": f"https://{lang}.wikipedia.org/wiki/{quote(name.replace(' ', '_'), safe='')}"})
    if hits:
        size = max((int(re.sub(r"\D", "", h["traffic_label"] or "") or 0) for h in hits), default=0)
        marks.append(min(100, 80 + 5 * (len({h["geo"] for h in hits}) - 1) + (10 if size >= 10000 else 5 if size >= 1000 else 0)))
        for hit in hits[:3]:
            news = next(iter(hit["news"]), None)
            proof.append({"texto": f"Em alta no Google, {hit['geo']}: “{clean(hit['title'])}”, {clean(hit['traffic_label'] or 'volume não informado')} buscas", "link": f"https://trends.google.com/trending?geo={hit['geo']}"})
            if news:
                proof.append({"texto": f"Notícia em {clean(news['source'] or urlsplit(news['url']).hostname)}", "link": quote(news["url"], safe=":/?&=%#+,;~@!$*'")})
    return {"nota": max(marks) if marks else None, "porque": "; ".join(p["texto"] for p in proof if not p["texto"].startswith("Notícia")) or "nenhuma fonte trouxe dado deste tema", "prova": proof}


def started(hits: list[dict], now: datetime) -> float:
    """Há quantas horas o tema está em alta. Sem hora legível, conta como agora."""
    ages = [0.0]
    for hit in hits:
        try:
            ages.append((now - parsedate_to_datetime(hit["published_at"])).total_seconds() / 3600)
        except (TypeError, ValueError):
            continue
    return max(ages)


def judge(regras: dict, ficha: dict, source, theme: str, page: dict | None, hits: list[dict], now: datetime) -> dict:
    """Nota, partes, prazo, resposta e motivo de um tema. As regras de recusa valem mais que a conta."""
    heads = " . ".join(n["title"] for h in hits for n in h["news"])
    own, press, wiki = area_of(regras, theme), area_of(regras, heads), page_area(regras, page)
    # Manchete sozinha engana: "globo" trouxe notícia de futebol e a foto de família de uma atriz virou "feriado".
    sure = own or wiki or (press if not page and ficha["publico"] == "geral" else None)
    readings = {a for a in (own, press, wiki) if a} if sure else set()
    fits = {a: ficha["combina"].get(a, regras["fora_do_canal"]) for a in readings}
    names = " e ".join(sorted(regras["areas"][a]["nome"] for a in readings))
    part = {"subindo": rising(ficha, source, page, hits, now)}

    mixed = len(fits) > 1 and min(fits.values()) <= 30 < max(fits.values())   # "marte" pode ser o planeta ou um jogador
    if not fits:
        part["combina"] = {"nota": None, "porque": "só as manchetes dão pista do assunto, e isso não basta" if press else "não reconheci o assunto"}
    elif mixed:
        part["combina"] = {"nota": None, "porque": f"o artigo e as notícias falam de coisas diferentes: {names}"}
    else:
        part["combina"] = {"nota": min(fits.values()), "porque": f"assunto: {names}"}

    up, brief = part["subindo"]["nota"], any(regras["areas"][a]["dura"] == "dia" for a in readings)
    if mixed:
        when = None   # sem saber do que se trata, não dá para saber quanto dura
    elif up is not None and up >= regras["subindo_minimo"]:
        when = "hoje" if brief else "esta semana" if readings else None
    else:
        when = "qualquer época" if readings and (up is not None or not brief) else None
    need, left = ficha.get("horas_para_publicar"), JANELA.get(when)
    late = bool(brief and when == "hoje" and not hits)   # só a Wikipédia viu, e ela chega com dois dias de atraso
    if left:
        left = max(0, left - (started(hits, now) if hits else 24 * pais.DAY_LAG))
    if when == "qualquer época":
        part["tempo"] = {"nota": 100, "porque": "o tema não depende de data"}
    elif late:
        part["tempo"] = {"nota": None, "porque": "subiu há uns dois dias; não sei se ainda é notícia"}
    elif when is None or need is None:
        part["tempo"] = {"nota": None, "porque": "a ficha não diz quanto o canal demora" if when else "não sei até quando o tema dura"}
    else:
        part["tempo"] = {"nota": 100 if need <= left / 2 else 60 if need <= left else 0, "porque": f"o canal leva {need} h e restam cerca de {left:.0f} h"}

    text = [theme, page["artigo"] if page else "", page["descricao"] if page else "", heads]
    child = ficha["publico"] == "infantil"
    banned = child and radar2.blocked(regras["_radar2"], *text) == "impróprio, crime ou morte"
    touchy = not child and regras["_delicado"].search(" . ".join(text))
    if banned or touchy:
        part["seguro"] = {"nota": 0 if banned else 20, "porque": "palavra imprópria para criança no tema, no artigo ou nas notícias" if banned else "assunto delicado no tema, no artigo ou nas notícias"}
    elif readings:
        worst = min((regras["areas"][a] for a in readings), key=lambda a: a["seguro"])
        part["seguro"] = {"nota": worst["seguro"], "porque": worst["aviso"]}
    else:
        part["seguro"] = {"nota": None, "porque": "não reconheci o assunto"}

    known = {k: p["nota"] for k, p in part.items() if p["nota"] is not None}
    score = round(sum(v * regras["pesos"][k] for k, v in known.items()) / sum(regras["pesos"][k] for k in known)) if "combina" in known and "seguro" in known else None
    done = ficha["ja_feitos_do_radar2"] and radar2.blocked(regras["_radar2"], theme, page["artigo"] if page else None) == "já feito ou no calendário"
    fit, no, wait = part["combina"]["nota"], None, None
    if banned:
        no = "não serve para criança"
    elif done:
        no = "já foi feito ou está no calendário"
    elif fit is not None and fit <= 30:
        no = f"não é assunto deste canal ({names})"
    elif part["tempo"]["nota"] == 0:
        no = "não dá tempo: " + part["tempo"]["porque"]
    elif score is not None and score < regras["nao_faca"]:
        no = "nota baixa"
    elif score is None:
        wait = "falta saber: " + "; ".join(part[k]["porque"] for k in ("combina", "seguro") if part[k]["nota"] is None)
    elif touchy:
        wait = "assunto delicado: leia a notícia antes"
    elif late:
        wait = part["tempo"]["porque"]
    elif ficha["modo"] == "quente" and (up is None or up < regras["subindo_minimo"]):
        wait = "este canal vive do que está em alta, e " + ("não sei se o interesse está subindo" if up is None else "o interesse não está subindo")
    elif score < regras["faca"]:
        wait = "nota média"
    answer = "não faça" if no else "espere" if wait else "faça"
    limit = 30 if no else regras["faca"] - 1 if wait else 100   # a nota não pode desmentir a resposta
    return {"tema": theme, "resposta": answer, "motivo": no or wait or f"combina com o canal, {'o interesse está subindo' if up is not None and up >= regras['subindo_minimo'] else 'serve em qualquer época'} e não vi risco grave",
            "nota": None if score is None else min(score, limit), "conta": score, "partes": {k: {"nota": p["nota"], "porque": p["porque"]} for k, p in part.items()},
            "prazo": when or "não sei", "prova": part["subindo"]["prova"], "areas": sorted(readings), "artigo": page["artigo"] if page else None}


# ---------------------------------------------------------------- as duas funções
def same(theme: str, rows: dict[str, list[dict]], *names: str | None) -> list[dict]:
    """Buscas em alta que são o próprio tema: as mesmas palavras, sem outras além das vazias."""
    wanted = [w for w in (main_words(n) for n in (theme, *names) if n) if w]
    return [r for found in rows.values() for r in found if main_words(r["title"]) in wanted]


def evaluate(regras: dict, ficha: dict, source, raw: dict, theme: str, now: datetime) -> dict:
    page = article(source, ficha["idioma"], theme)
    return judge(regras, ficha, source, theme, page, same(theme, hot(ficha, source, raw), *([radar2.plain(page["artigo"]), page["outro"]] if page else [])), now)


def suggest(regras: dict, ficha: dict, source, raw: dict, now: datetime) -> tuple[list[dict], int]:
    """Duas entradas: buscas em alta do Google e páginas da Wikipédia que saltaram em cada país. Só fica o que é "faça" e está subindo."""
    lists, todo, seen = hot(ficha, source, raw), [], set()
    fits = lambda text: (a := area_of(regras, text)) is None or ficha["combina"].get(a, 0) > 30
    for geo, rows in lists.items():
        for row in rows:
            key = frozenset(main_words(row["title"]))
            if key and key not in seen and fits(" . ".join([row["title"], *(n["title"] for n in row["news"])])):   # fora do canal, nem consulta o artigo
                seen.add(key)
                todo.append((clean(row["title"]), article(source, regras["idiomas"][geo], row["title"]), same(row["title"], lists)))
    grown = jumps(regras, ficha, source, now)
    for lang in sorted({g["idioma"] for g in grown}):
        pages = look(source, lang, list(dict.fromkeys(g["titulo"] for g in grown if g["idioma"] == lang)))
        good = [p for p in pages.values() if (a := page_area(regras, p)) and ficha["combina"].get(a, 0) > 30]
        todo += [(radar2.plain(p["artigo"]), p, same(p["artigo"], lists)) for p in good[:20]]
    rows, used = [], set()
    for row in sorted((judge(regras, ficha, source, *item, now) for item in todo), key=lambda r: (-(r["nota"] or 0), r["tema"])):
        keys = {row["tema"].casefold(), (row["artigo"] or row["tema"]).casefold(), *(p["link"] for p in row["prova"] if "wikipedia.org" in p["link"])}
        if row["resposta"] == "faça" and (row["partes"]["subindo"]["nota"] or 0) >= regras["subindo_minimo"] and not keys & used:
            rows.append(row)
            used |= keys
    return rows[:regras["sugestoes"]], sum(map(len, lists.values())) + len(grown)


# ---------------------------------------------------------------- página
value = lambda v: "não sei" if v is None else str(v)


def card(row: dict, regras: dict) -> list[str]:
    have = sum(p["nota"] is not None for p in row["partes"].values())
    partial = f", com só {have} das 4 partes medidas" if row["nota"] is not None and have < 4 else ""
    capped = f" (a conta deu {row['conta']}; baixei por causa do motivo)" if row["nota"] != row["conta"] else ""
    return [f"**{row['resposta'].upper()}. Nota {value(row['nota'])}{'' if row['nota'] is None else ' de 100'}**{partial}{capped}. Prazo: **{row['prazo']}**.", "", f"Motivo: {row['motivo']}.", "",
            "| Parte | Nota | Por quê |", "| --- | --- | --- |", *[f"| {PARTES[k]} (peso {regras['pesos'][k]}) | {value(p['nota'])} | {clean_cell(p['porque'])} |" for k, p in row["partes"].items()], "",
            "Prova: " + ("; ".join(f"[{p['texto']}]({p['link']})" for p in row["prova"]) or "não sei, nenhuma fonte trouxe dado") + ".", ""]


clean_cell = lambda text: text.replace("|", " ")


def page_md(regras: dict, data: dict) -> str:
    out = [f"# {data['nome']}: " + (f"avaliar “{data['temas'][0]['tema']}”" if data["funcao"] == "avaliar" else "o que está em alta"), ""]
    if data["ensaio"]:
        out += ["> **ENSAIO:** o modo quente está desligado neste canal.", ""]
    bad = {n: s for n, s in data["fontes"].items() if s["estado"] in ("caiu", "respondeu pela metade")}
    out += [line for n, s in bad.items() for line in (f"> **ATENÇÃO: {n} {s['estado']}** ({s['falhas']} de {s['pedidos']} pedidos sem resposta). O que falta aparece como “não sei”.", "")]
    if data["funcao"] == "avaliar":
        out += card(data["temas"][0], regras)
    elif not data["temas"]:
        out += ["**Não sei se hoje tem:** uma fonte caiu. Rode de novo." if any(s["estado"] == "caiu" for s in bad.values()) else "**Hoje não tem.** Nada do que está em alta serve para este canal com segurança e a tempo.", ""]
    for n, row in enumerate(data["temas"] if data["funcao"] == "sugerir" else [], 1):
        out += [f"## {n}. {row['tema']}", "", *card(row, regras)]
    return "\n".join(out + ["---", "", "A nota é **estimativa**, com pesos propostos e nunca testados em vídeo publicado. Não é chance de sucesso. Parte com “não sei” sai da conta. Visita na Wikipédia não é busca nem procura por vídeo.", "",
                     f"Examinados: {data['examinados']}. Coleta: {data['coletado_em']}; visitas até {data['visitas_ate']}. Fontes: [Google Trends](https://www.google.com/trends) e Wikimedia (CC0). Sem IA, sem YouTube, R$ 0. Fatos não conferidos.", ""])


def run(regras: dict, ficha: dict, folder: Path, now: datetime, theme: str | None = None, source=None, raw: dict | None = None) -> dict:
    raw = {} if raw is None else raw
    source = source or listen(raw)
    rows, count = ([evaluate(regras, ficha, source, raw, theme, now)], 1) if theme else suggest(regras, ficha, source, raw, now)
    data = {"schema": "biblr.radar-quente.v1", "nome": ficha["nome"], "funcao": "avaliar" if theme else "sugerir", "ensaio": not ficha["quente"], "estimativa": True, "temas": rows, "examinados": count,
            "fontes": coverage(source.rows), "coletado_em": now.isoformat(timespec="minutes"), "visitas_ate": f"{now.date() - timedelta(days=pais.DAY_LAG)}"}
    folder.mkdir(parents=True)
    (folder / "quente.json").write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    (folder / "quente.md").write_text(page_md(regras, data), encoding="utf-8")
    return data


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--canal", required=True)
    parser.add_argument("--tema", default="", help="vazio: sugerir")
    parser.add_argument("--saida", type=Path, required=True)
    parser.add_argument("--ensaio", action="store_true", help="roda mesmo com o modo quente desligado na ficha")
    parser.add_argument("--confirm-network", action="store_true")
    args = parser.parse_args(argv)
    try:
        regras, ficha = load(args.canal)
        theme = clean(args.tema)
        if args.tema.strip() and (len(args.tema) > 120 or not main_words(theme)):
            raise ValueError("escreva o tema em até 120 letras")
        if not ficha["quente"] and not args.ensaio:
            raise ValueError("o modo quente está desligado neste canal; marque ensaio para testar")
        if args.saida.exists() or not args.confirm_network:
            raise ValueError("use uma pasta nova e --confirm-network")
        data = run(regras, ficha, args.saida, datetime.now(timezone.utc).replace(microsecond=0), theme or None)
    except (ValueError, OSError, KeyError) as exc:
        print(f"radar_quente: {type(exc).__name__}: {str(exc)[:200]}", file=sys.stderr)
        return 2
    print(json.dumps({"canal": args.canal, "temas": [{k: t[k] for k in ("tema", "resposta", "nota", "prazo", "motivo")} for t in data["temas"]], "fontes": {k: v["estado"] for k, v in data["fontes"].items()}}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
