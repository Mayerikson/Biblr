#!/usr/bin/env python3
"""Radar 2: dez perguntas infantis novas por semana, com o sinal medido e a fonte de cada uma. Sem IA, sem chave e sem custo.

    python scripts/radar2.py --hoje --listar                       # assuntos ligados que rodam hoje; sem rede
    python scripts/radar2.py --assunto curiosidades-6-9 --saida PASTA --confirm-network [--memoria PASTA]
    python scripts/radar2.py --assunto curiosidades-6-9 --saida PASTA --memoria PASTA --marcar "vetar 1"      # ou "feito 1"; sem rede
    python scripts/radar2.py --assunto curiosidades-6-9 --saida PASTA --simular 4 --base radar2.json          # semanas seguintes; sem rede

A memória (historico.json) guarda o que já foi mostrado, feito ou vetado. Tema mostrado descansa; tema feito nunca volta.

Duas portas de entrada: páginas mais vistas da Wikipédia em português, que viram pergunta por modelo, e ideias do
Stack Exchange já reescritas em config/radar2/. Três fontes dão posição (Wikipédia, Stack Exchange e Google Trends);
o GDELT seria a quarta: falhou nos dois testes e está desligado. Cada fonte tem a sua fila, e só as posições são comparadas. Visita não é busca.
Fonte que não responde aparece como falha, nunca como zero. Regras de uso: docs/temas-e-fontes/RADAR.md.
"""
from __future__ import annotations

import argparse
import gzip
import html
import importlib.util
import json
import os
import re
import statistics
import sys
import time
import tomllib
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import quote, urlencode, urlsplit

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("radar", ROOT / "scripts" / "radar.py")
radar = importlib.util.module_from_spec(spec)
spec.loader.exec_module(radar)
sys.path.insert(0, str(ROOT))

from vbp import gdelt_observations, source_ingestion  # noqa: E402

market, trends, pais = radar.market, radar.trends, radar.market.pais
SE = "https://api.stackexchange.com/2.3"
FONTES = {"wikipedia": "Wikipédia (visitas)", "stackexchange": "Stack Exchange (perguntas)", "trends": "Google Trends (buscas em alta)", "gdelt": "GDELT (notícias)"}
OBRIGATORIAS = ("wikipedia", "stackexchange", "trends")   # o GDELT está em teste: avisa, mas não reprova a rodada
HOSTS = {"wikimedia.org": "wikipedia", "pt.wikipedia.org": "wikipedia", "en.wikipedia.org": "wikipedia", "api.stackexchange.com": "stackexchange",
         "trends.google.com": "trends", "api.gdeltproject.org": "gdelt"}
MAX_REQUESTS = 600


# ---------------------------------------------------------------- configuração
def config(path: Path | None = None) -> dict:
    path = path or ROOT / "config" / "radar2.toml"
    data = tomllib.loads(path.read_text(encoding="utf-8"))
    for key, subject in data["assuntos"].items():
        if not re.fullmatch(r"[a-z0-9-]{3,40}", key) or subject["frequencia"] not in ("diaria", "semanal"):
            raise ValueError(f"assunto {key}: nome ou frequência inválida")
        if subject["frequencia"] == "semanal" and subject.get("dia") not in range(1, 8):
            raise ValueError(f"assunto {key}: falta o dia, de 1 a 7")
        subject |= tomllib.loads((path.parent / "radar2" / f"{key}.toml").read_text(encoding="utf-8"))
        for key in ("mostrados", "modelos"):
            subject.setdefault(key, [])
    if not 30 <= data["descanso_dias"] <= 365 or not 3 <= data["dias"] <= 14 or not 1 <= data["youtube"]["dias_de_guarda"] <= 30:
        raise ValueError("limites do radar fora do seguro")
    data["_improprio"] = re.compile(r"(?<!\w)(?:" + "|".join(data["improprios"]) + r")(?!\w)", re.I)
    return data


def due(cfg: dict, today) -> list[str]:
    return [k for k, s in cfg["assuntos"].items() if s["ligado"] and (s["frequencia"] == "diaria" or s["dia"] == today.isoweekday())]


def blocked(cfg: dict, *texts: str | None) -> str | None:
    """Por que um tema não pode entrar. Artigo e descrição passam junto com a pergunta."""
    whole = " ".join(t for t in texts if t).casefold()
    if cfg["_improprio"].search(whole):
        return "impróprio, crime ou morte"
    if any(all(re.search(rf"(?<!\w){re.escape(part.casefold())}", whole) for part in group) for group in cfg["ja_feitos"]):
        return "já feito ou no calendário"
    return None


# ---------------------------------------------------------------- rede
class Patient:
    """Obedece ao limite por minuto da Wikimedia: espera e tenta de novo, com teto. Abre a resposta compactada do Stack Exchange."""

    def __init__(self, inner=None, sleep=time.sleep, budget: int = 480):
        self.inner, self.sleep, self.budget = inner or market.SafeWebFetcher(timeout=40, max_bytes=2 * 1024 * 1024), sleep, budget

    def fetch(self, url: str):
        for left in reversed(range(1 if HOSTS.get(urlsplit(url).hostname) == "gdelt" else 4)):   # a fonte em teste não faz as outras esperarem
            try:
                found = self.inner.fetch(url)
                break
            except (ValueError, OSError) as exc:
                if not left or not re.search(r"HTTP (429|503)|TIMEOUT|NETWORK", str(exc)) or self.budget < 61:
                    raise   # o gravador para a fonte que recusa
                self.budget -= 61
                self.sleep(61)   # os limites são por minuto
        data = gzip.decompress(found.data) if found.data[:2] == b"\x1f\x8b" else found.data
        return market.FetchResult(found.url, found.content_type, data)


def coverage(rows: list[dict]) -> dict[str, dict]:
    """Estado de cada fonte. Página sem dado (404) é ausência, não queda."""
    out = {}
    for name in FONTES:
        mine = [r for r in rows if HOSTS.get(urlsplit(r["url"]).hostname) == name]
        bad = [r for r in mine if r["status"] != "OK" and "HTTP 404" not in r["status"]]
        good = len(mine) - len(bad)
        out[name] = {"pedidos": len(mine), "falhas": len(bad), "estado": "não consultada" if not mine else "caiu" if not good else "respondeu pela metade" if bad else "respondeu",
                     "motivos": sorted({re.sub(r"\s+", " ", r["status"])[:80] for r in bad})[:3]}
    return out


# ---------------------------------------------------------------- Wikipédia
def popular(cfg: dict, source, now: datetime) -> tuple[list[str], dict[str, int]]:
    """Páginas mais vistas em português (7 dias) e, à parte, as que aparecem na lista do Brasil (3 dias)."""
    last, total, brazil = now.date() - timedelta(days=pais.DAY_LAG), {}, {}
    for back in range(cfg["dias"]):
        data = radar.ask(source, f"{radar.METRICS}/top/pt.wikipedia/all-access/{last - timedelta(days=back):%Y/%m/%d}")
        for row in ((data or {}).get("items") or [{}])[0].get("articles", []):
            title = row["article"].replace("_", " ")
            total[title] = total.get(title, 0) + row["views"]
    for back in range(3):
        day = last - timedelta(days=back)
        try:
            shot = pais.convert(source.fetch(pais.build_url("BR", day)).data, country="BR", day=day, captured_at=now)
        except (ValueError, OSError):
            continue
        for row in shot.articles:
            if row.project == "pt.wikipedia":
                brazil[row.title] = min(brazil.get(row.title, 9999), row.provider_rank)
    titles = [t for t in sorted(total, key=lambda t: -total[t]) if not re.search(r"^\w[\w ]*:|^Página principal$|^Lista d", t)]
    return titles[:cfg["paginas_lidas"]], brazil


def describe(source, titles: list[str]) -> dict[str, dict]:
    """Nome final, descrição curta e artigo em inglês. A chave é o título pedido."""
    out = {}
    for at in range(0, len(titles), 50):
        part = titles[at:at + 50]
        data = radar.ask(source, "https://pt.wikipedia.org/w/api.php?" + urlencode({"action": "query", "format": "json", "formatversion": "2", "redirects": "1",
                         "prop": "description|langlinks|pageprops", "ppprop": "disambiguation", "lllang": "en", "lllimit": "500", "titles": "|".join(part)}))
        query = (data or {}).get("query") or {}
        moved = {r["from"]: r["to"] for key in ("normalized", "redirects") for r in query.get(key, [])}
        pages = {p["title"]: p for p in query.get("pages", []) if not p.get("missing") and "disambiguation" not in p.get("pageprops", {})}
        for title in part:
            final = moved.get(moved.get(title, title), moved.get(title, title))
            if final in pages:
                out[title] = {"artigo": final, "descricao": pages[final].get("description") or "", "en": ((pages[final].get("langlinks") or [{}])[0]).get("title")}
    return out


def plain(title: str) -> str:
    return re.sub(r"\s*\(.*?\)$", "", title)


def gender(name: str, first: str) -> str | None:
    """"o" ou "a", pela primeira frase do artigo ou pelo fim da primeira palavra. Na dúvida, None: melhor ficar sem o tema que com português errado."""
    if mark := re.match(r"(O|A|Os|As)\s", first):
        return mark.group(1).lower()
    head = plain(name).split()[0].casefold()
    return "a" if re.search(r"(a|ção|são|dade|gem)$", head) else "o" if re.search(r"(o|l|r|me)$", head) else None


def phrase(model: str, name: str, article: str) -> str:
    the = f"{article} {name}"
    join = {"o": "do", "a": "da", "os": "dos", "as": "das"}[article], {"o": "no", "a": "na", "os": "nos", "as": "nas"}[article]
    for mark, text in (("{o}", the), ("{do}", f"{join[0]} {name}"), ("{no}", f"{join[1]} {name}")):
        model = model.replace(mark, text)
    return model[0].upper() + model[1:]


def discover(cfg: dict, subject: dict, source, titles: list[str], known: dict) -> tuple[list[dict], dict[str, int]]:
    """Páginas vistas que viram pergunta. Só passa o que casa com um modelo; o resto é contado, sem listar nomes."""
    found, out = {}, {}
    for title in titles:
        page = known.get(title)
        if not page or page["artigo"] in {f["artigo"] for f in found.values()}:
            continue
        why = blocked(cfg, page["artigo"], page["descricao"], page["en"])
        model = next((m for m in subject["modelos"] if re.search(m["quando"], page["descricao"], re.I)), None)
        if why or not model:
            out[why or "não vira pergunta infantil"] = out.get(why or "não vira pergunta infantil", 0) + 1
            continue
        found[title] = page | {"modelo": model}
    rows = list(found.values())
    for at in range(0, len(rows), 20):   # a primeira frase diz se é "o" ou "a"
        data = radar.ask(source, "https://pt.wikipedia.org/w/api.php?" + urlencode({"action": "query", "format": "json", "formatversion": "2", "prop": "extracts",
                         "exintro": "1", "explaintext": "1", "exsentences": "1", "exlimit": "20", "titles": "|".join(r["artigo"] for r in rows[at:at + 20])}))
        first = {p["title"]: p.get("extract") or "" for p in ((data or {}).get("query") or {}).get("pages", [])}
        for row in rows[at:at + 20]:
            row["o"] = gender(row["artigo"], first.get(row["artigo"], ""))
    topics = []
    for row in rows:
        if not row["o"]:
            out["não vira pergunta infantil"] = out.get("não vira pergunta infantil", 0) + 1
            continue
        name = plain(row["artigo"])
        ask = phrase(row["modelo"]["pergunta"], name[0].lower() + name[1:] if row["modelo"].get("minuscula") else name, row["o"])
        if why := blocked(cfg, ask):
            out[why] = out.get(why, 0) + 1
            continue
        topics.append({"pergunta": ask, "artigo": row["artigo"], "en": row["en"], "area": row["modelo"]["area"], "clique": row["modelo"]["clique"], "ideia": None, "entrada": "modelo", "modelo": row["modelo"]["pergunta"]})
    return topics, out


def visits(cfg: dict, source, project: str, article: str, now: datetime) -> dict | None:
    size, last = cfg["dias"], now.date() - timedelta(days=pais.DAY_LAG)
    start, split = last - timedelta(days=4 * size - 1), f"{last - timedelta(days=size - 1):%Y%m%d}"
    data = radar.ask(source, f"{radar.METRICS}/per-article/{project}/all-access/user/{quote(article.replace(' ', '_'), safe='')}/daily/{start:%Y%m%d}/{last:%Y%m%d}")
    new = [i["views"] for i in (data or {}).get("items", []) if i["timestamp"][:8] >= split]
    old = [i["views"] for i in (data or {}).get("items", []) if i["timestamp"][:8] < split]
    if len(new) <= size // 2:
        return None
    now_day, before = statistics.median(new), statistics.median(old) if len(old) >= size else 0
    return {"por_dia": now_day, "mudanca": round((now_day / before - 1) * 100) if before >= 10 else None}


# ---------------------------------------------------------------- Stack Exchange
def clean(text: str) -> str:
    """Texto de terceiro na nossa página: sem marcação, sem menção e sem quebrar a tabela."""
    return re.sub(r"\s+", " ", re.sub(r"[|\[\]<>`*_@\\]", " ", html.unescape(text or ""))).strip()[:160]


def question(row: dict, site: str, now: datetime) -> dict:
    days = max(1, (now - datetime.fromtimestamp(row["creation_date"], timezone.utc)).days)
    return {"site": site, "id": row["question_id"], "titulo": clean(row["title"]), "autor": clean((row.get("owner") or {}).get("display_name") or "autor removido"),
            "licenca": clean(row.get("content_license") or "CC BY-SA"), "link": f"https://{site}.stackexchange.com/q/{int(row['question_id'])}",
            "votos": row["score"], "visitas": row["view_count"], "visitas_por_dia": round(row["view_count"] / days, 2)}


def stack(source, path: str, site: str, **params) -> list[dict]:
    data = radar.ask(source, f"{SE}/{path}?" + urlencode({"site": site, "pagesize": 100, "order": "desc", "sort": "votes"} | params))
    if (data or {}).get("backoff"):
        time.sleep(min(60, int(data["backoff"])))
    return (data or {}).get("items") or []


def simple(title: str) -> bool:
    """Peneira grossa para ideia nova: pergunta curta, sem número, sem sigla e sem palavra comprida."""
    words = re.findall(r"[^\W_]+", title)
    if re.match(r"(How|Why|Can|Do) (can|do|should|would|could)? ?(I|you|we)\b|How to\b", title) or re.search(r"\bmy\b", title):   # dúvida de dono ou de cozinheiro, não curiosidade
        return False
    return bool(re.match(r"(Why|How|Do|Does|Can|Is there|Are there)\b", title)) and title.endswith("?") and len(title) <= 75 and len(words) >= 4 and max(map(len, words)) <= 10 \
        and not any(re.search(r"\d|[^\W\d_][A-Z]", w) or (w[0].isupper() and w not in {"Earth", "Moon", "Sun", "Mars", "Jupiter", "Saturn", "Venus", "I"}) for w in words[1:])


def ideas(cfg: dict, subject: dict, source, now: datetime) -> tuple[dict, list[dict]]:
    """Números de hoje das ideias já reescritas e a lista de ideias que ainda esperam reescrita."""
    bank, piles, known = {}, [], {(q["site"], q["id"]) for q in subject["perguntas"]}
    for site in subject["sites"]:
        ids = [str(q["id"]) for q in subject["perguntas"] if q["site"] == site]
        if ids:
            bank |= {(site, r["question_id"]): question(r, site, now) for r in stack(source, "questions/" + ";".join(ids[:100]), site)}
        recent = stack(source, "questions", site, pagesize=50, fromdate=int((now - timedelta(days=120)).timestamp()))
        rows = {r["question_id"]: question(r, site, now) for r in recent[:50] + stack(source, "questions", site)}
        good = [q for q in rows.values() if (site, q["id"]) not in known and q["votos"] >= 2 and simple(q["titulo"]) and not blocked(cfg, q["titulo"])]
        new = {r["question_id"] for r in recent}
        piles.append([q for q in good if q["id"] in new][:1] + [q for q in good if q["id"] not in new])
    # uma de cada site por vez: votos de sites diferentes não se comparam
    return bank, [pile[n] for n in range(max(map(len, piles), default=0)) for pile in piles if n < len(pile)][:cfg["ideias_na_lista"]]


# ---------------------------------------------------------------- Trends e GDELT
QUESTION_WORDS = {"o", "a", "os", "as", "que", "é", "por", "como", "hoje", "the", "a", "what", "is", "why", "how", "today", "do", "da", "de", "of"}


def rising(cfg: dict, source, topics: list[dict]) -> None:
    """Conta só a busca que é o próprio assunto: "lua hoje" vale, "lua de cristal" não."""
    lists = {}
    for geo in cfg["trends"]:
        try:
            lists[geo] = [r for r in trends.parse_rss(source.rss(geo), geo) if not blocked(cfg, r["title"])]
        except (ValueError, OSError):
            continue
    for topic in topics:
        topic["em_alta"] = []
        for geo, rows in lists.items():
            name = plain((topic["artigo"] if geo in ("BR", "PT") else topic["en"]) or "")
            if len(name) < 3:
                continue
            for row in rows:
                extra = set(re.findall(r"\w+", re.sub(radar.word(name), " ", row["title"], flags=re.I).casefold())) - QUESTION_WORDS
                if re.search(radar.word(name), row["title"], re.I) and not extra:
                    topic["em_alta"].append({"pais": geo, "busca": clean(row["title"]), "faixa": row["traffic_label"]})
        topic["trends_ok"] = bool(lists)


def news(cfg: dict, source, topics: list[dict], now: datetime) -> None:
    """Parte das notícias monitoradas que citam o assunto, por idioma. Cobertura de imprensa, não procura."""
    start, end = source_ingestion._date_window(14, now)
    for topic in topics:
        topic["noticias"] = {}
        for lang, tongue, locale, name in (("pt", "portuguese", "pt-BR", topic["artigo"]), ("en", "english", "en", topic["en"])):
            if not name:
                continue
            url = source_ingestion.build_gdelt_url(f'"{plain(name)}" sourcelang:{tongue}', start, end)
            try:
                found, _ = gdelt_observations.convert(source.fetch(url).data, request_url=url, locale=locale, collected_at=now)
            except (ValueError, OSError) as exc:
                if "JSON" in str(exc) and hasattr(source, "rows"):   # recusa em texto, com HTTP 200
                    source.rows[-1]["status"] = "ERRO: resposta fora do formato"
                continue
            add = lambda metric: sum(o["value"] for o in found["observations"] if o["metric"] == metric)
            if add("monitored_articles"):
                topic["noticias"][lang] = round(add("matching_articles") / add("monitored_articles") * 1e6, 1)


# ---------------------------------------------------------------- ordem
def place(topics: list[dict], read) -> dict[int, tuple[int, int]]:
    """Posição de cada tema na fila de uma fonte. Quem não tem dado não entra na fila."""
    have = sorted((i for i, t in enumerate(topics) if read(t) is not None), key=lambda i: (-read(topics[i]), topics[i]["pergunta"]))
    return {i: (n, len(have)) for n, i in enumerate(have, 1)}


def rank(cfg: dict, topics: list[dict], state: dict) -> list[dict]:
    """Primeiro quantas fontes independentes concordam; depois a posição do meio. Números de fontes diferentes nunca se somam."""
    queues = {"wikipedia": place(topics, lambda t: (t["pt"] or {}).get("por_dia")), "stackexchange": place(topics, lambda t: (t["ideia"] or {}).get("visitas_por_dia")),
              "gdelt": place(topics, lambda t: t.get("noticias", {}).get("pt"))}
    english = place(topics, lambda t: (t["ingles"] or {}).get("por_dia"))
    for i, topic in enumerate(topics):
        topic["posicoes"] = {name: list(queue[i]) for name, queue in queues.items() if i in queue}
        topic["posicao_ingles"] = list(english[i]) if i in english else None
        topic["concordam"] = [n for n, (at, size) in topic["posicoes"].items() if size >= 6 and at <= size * cfg["terco"]] + (["trends"] if topic["em_alta"] else [])
        main = [at / size for name, (at, size) in topic["posicoes"].items() if name != "gdelt"]   # em teste, o GDELT aparece mas não ordena
        topic["meio"] = round(statistics.median(main), 4) if main else 1.0
        votes = [n for n in topic["concordam"] if n != "gdelt"]
        down = any(state[n]["estado"] in ("caiu", "não consultada") for n in OBRIGATORIAS)
        topic["confianca"] = "baixa" if down or len(votes) < 2 else "alta" if len(votes) >= 3 else "média"
        topic["votos"] = len(votes)
    return sorted(topics, key=lambda t: (-t["votos"], t["meio"], t["pergunta"]))


def pick(cfg: dict, rows: list[dict], wanted: int = 10) -> list[dict]:
    """Os primeiros da fila, um por artigo e um por modelo, com teto por área. Se faltar tema, o teto de área cede."""
    got, areas, used = [], {}, set()
    for cap in (cfg["por_area"], wanted):
        for row in rows:
            keys = {row["artigo"], row.get("modelo") or row["artigo"]}
            if len(got) < wanted and areas.get(row["area"], 0) < cap and not keys & used:
                got.append(row)
                areas[row["area"]] = areas.get(row["area"], 0) + 1
                used |= keys
    return sorted(got, key=rows.index)


# ---------------------------------------------------------------- memória
def week(day) -> str:
    return "{}-W{:02}".format(*day.isocalendar()[:2])


def memory(folder: Path | None) -> dict:
    """Sem pasta, é a primeira vez. Com pasta e sem arquivo legível, para: melhor ficar sem página que repetir tema."""
    if folder is None:
        return {"schema": "biblr.radar2.memoria.v1", "semanas": {}, "feitos": [], "vetados": []}
    past = json.loads((folder / "historico.json").read_text(encoding="utf-8"))
    if past.get("schema") != "biblr.radar2.memoria.v1" or not all(isinstance(past.get(k), t) for k, t in (("semanas", dict), ("feitos", list), ("vetados", list))):
        raise ValueError("memória do radar ilegível")
    return past


def rested(cfg: dict, subject: dict, past: dict, rows: list[dict], today) -> list[dict]:
    """Tira da fila o que foi feito, para sempre, e o que foi mostrado há menos de 90 dias. Assunto e modelo também descansam, para não voltar com outras palavras."""
    busy = set()
    for shown in [*past["semanas"].values(), *subject["mostrados"]]:
        if (today - date.fromisoformat(shown["data"])).days < cfg["descanso_dias"]:
            busy |= {t[k] for t in shown["temas"] for k in ("pergunta", "artigo", "modelo") if t.get(k)}
    return [r for r in rows if r["pergunta"] not in past["feitos"] and not {r["pergunta"], r["artigo"], r.get("modelo")} & busy]


def unseen(cfg: dict, subject: dict, past: dict) -> list[str]:
    """Perguntas escritas que nunca apareceram. As de modelo não contam, porque dependem do que for visto na semana."""
    shown = {t[k] for w in [*past["semanas"].values(), *subject["mostrados"]] for t in w["temas"] for k in ("pergunta", "artigo")} | set(past["feitos"])
    return [q["pergunta"] for q in subject["perguntas"] if not {q["pergunta"], q["artigo"]} & shown and not blocked(cfg, q["pergunta"])]


def remember(past: dict, rows: list[dict], today) -> None:
    past["semanas"][week(today)] = {"data": today.isoformat(), "temas": [{k: t[k] for k in ("pergunta", "artigo", "modelo") if t.get(k)} for t in rows]}


def best(rows: list[dict], past: dict) -> list[dict]:
    """Os três a recomendar, na ordem da fila: só pergunta escrita e relida, uma por área enquanto der. A de modelo precisa de leitura antes."""
    free = [r for r in rows if r["entrada"] == "ideia" and r["pergunta"] not in past["feitos"] + past["vetados"]]
    got = []
    for row in free:
        if row["area"] not in {g["area"] for g in got}:
            got.append(row)
    return (got + [r for r in free if r not in got])[:3]


def mark(past: dict, rows: list[dict], order: str) -> str:
    """"vetar 1" ou "feito 1", com o número da semana; ou a pergunta inteira, de qualquer semana."""
    found = re.fullmatch(r"\s*(vetar|feito)\s+(.+?)\s*", order, re.I)
    what = found.group(2) if found else ""
    if what.isdigit():
        ask = rows[int(what) - 1]["pergunta"] if 1 <= int(what) <= len(rows) else None
    else:
        ask = next((t["pergunta"] for w in past["semanas"].values() for t in w["temas"] if t["pergunta"].casefold() == what.casefold()), None)
    if not ask:
        raise ValueError('escreva "vetar 1" ou "feito 1", com o número do tema na página desta semana')
    pile = past["vetados" if found.group(1).lower() == "vetar" else "feitos"]
    if ask not in pile:
        pile.append(ask)
    return ask


# ---------------------------------------------------------------- página
number = lambda v: f"{v:,.0f}".replace(",", ".")


def origins(row: dict) -> str:
    out = []
    if row["brasil"] or any(h["pais"] == "BR" for h in row["em_alta"]):
        out.append("Brasil")
    if row["pt"]:
        out.append("língua portuguesa")
    if not out:
        out.append("só em inglês")
    return " e ".join(out) + ("; a ideia é só em inglês" if row["ideia"] and "só em inglês" not in out else "")


def compare(row: dict) -> str:
    here, there = row["posicoes"].get("wikipedia"), row["posicao_ingles"]
    if not here or not there:
        return "sem dado para comparar"
    gap = here[0] / here[1] - there[0] / there[1]
    return f"{here[0]}º em português, {there[0]}º em inglês: " + ("parecido" if abs(gap) < 0.15 else "mais forte em português" if gap < 0 else "mais forte em inglês")


def reason(row: dict) -> str:
    """O motivo, com o que foi medido. Sem nota inventada."""
    names = [FONTES[c].split(" (")[0] for c in row["concordam"] if c != "gdelt"]
    why = f"No terço de cima em {' e '.join(names)}" if names else "Nenhuma fonte o põe no terço de cima; é o melhor do que resta"
    if row["pt"]:
        why += f"; {number(row['pt']['por_dia'])} visitas por dia no assunto"
    return f"{row['clique'].rstrip('.')}{'' if row['clique'][-1] in '?!' else '.'} {why}. Confiança {row['confianca']}."


def page(cfg: dict, data: dict, past: dict) -> str:
    out = [f"# {data['nome']}: {len(data['temas'])} temas da semana de {data['data']}", ""]
    if data["novas"] < cfg["aviso_novas"]:
        out += [f"> **ATENÇÃO: restam {data['novas']} perguntas novas**, menos de {cfg['aviso_novas']}. A lista de ideias a reescrever está pronta, mais abaixo.", ""]
    if 0 < len(data["temas"]) < 10:
        out += [f"> **ATENÇÃO: só {len(data['temas'])} temas.** Os outros descansam ou já foram feitos. Não repetimos tema para completar dez.", ""]
    for name, state in data["fontes"].items():
        if state["estado"] in ("caiu", "respondeu pela metade", "não consultada"):
            out += [f"> **ATENÇÃO: {FONTES[name]} {state['estado']}** ({state['falhas']} de {state['pedidos']} pedidos sem resposta). O que falta aparece como falta, não como zero.", ""]
    todo = ["", "## Ideias a reescrever, ainda em inglês", "", f"Restam {data['novas']} perguntas novas no banco. Estas {len(data['ideias_novas'])} ideias ainda não foram usadas. Peneira automática: algumas não servem. Não copiar o texto: reescrever em português de criança e guardar no banco do assunto.", "",
                *[f"- [{q['titulo']}]({q['link']}), de {q['autor']}, {q['licenca']}" for q in data["ideias_novas"]]] if data["ideias_novas"] else []
    if not data["temas"]:
        return "\n".join(out + ["**Sem temas nesta semana.** Faltou dado ou pergunta descansada. Esta rodada não gasta a semana. Se uma fonte caiu, rode de novo; se acabaram as perguntas, reescreva ideias da lista.", *todo, ""])
    top = best(data["temas"], past)
    if top:
        out += [f"**Próximo tema: {top[0]['pergunta']}** Sem veto, é ele.", "", "## Os 3 recomendados", "",
                *[f"{n}. **{t['pergunta']}** (nº {data['temas'].index(t) + 1} da tabela) {reason(t)}" for n, t in enumerate(top, 1)], "",
                "Para vetar: Actions → Radar de temas → Run workflow → em **radar2_marcar**, escreva `vetar` e o número da tabela abaixo. Depois de publicar, escreva `feito` e o número: o tema não volta mais.", "", "## Os temas da semana", ""]
    else:
        out += ["**Sem próximo tema:** todos os recomendáveis foram feitos ou vetados.", ""]
    out += ["Visita na Wikipédia **não é busca** nem procura por vídeo. Ela mede o interesse no **assunto**, não na pergunta.", "",
            "| Nº | Pergunta | Sinal medido | Concordam | Português e inglês | Confiança |", "| --- | --- | --- | --- | --- | --- |"]
    for n, row in enumerate(data["temas"], 1):
        signal = [f"{number(row['pt']['por_dia'])} visitas por dia em “{clean(row['artigo'])}”"] if row["pt"] else ["sem dado em português"]
        if row["ideia"]:
            signal.append(f"ideia com {number(row['ideia']['visitas'])} visitas desde a criação")
        out.append(f"| {n} | **{row['pergunta']}**{' (feito)' if row['pergunta'] in past['feitos'] else ' (vetado)' if row['pergunta'] in past['vetados'] else ''} | {'; '.join(signal)} | {row['votos']} de 3: {', '.join(FONTES[c].split(' (')[0] for c in row['concordam'] if c != 'gdelt') or 'nenhuma'} | {compare(row)} | {row['confianca']} |")
    out += ["", "## Por que cada um", ""]
    for n, row in enumerate(data["temas"], 1):
        line = [f"{n}. **{row['pergunta']}** {row['clique']}{'' if row['clique'][-1] in '?!.' else '.'} Sinal: {origins(row)}."]
        if row["pt"] and row["pt"]["mudanca"] is not None:
            line.append(f"Visitas {row['pt']['mudanca']:+d}% frente às 3 semanas anteriores.")
        if row["brasil"]:
            line.append(f"Está na lista das mais vistas do Brasil ({row['brasil']}º).")
        if row["em_alta"]:
            line.append("Em alta no Google: " + "; ".join(f"{h['pais']}, “{h['busca']}”" for h in row["em_alta"][:3]) + ".")
        if row.get("noticias"):
            line.append("Notícias por milhão: " + ", ".join(f"{v:g} em {'português' if k == 'pt' else 'inglês'}" for k, v in row["noticias"].items()) + " (em teste, não conta).")
        if row["ideia"]:
            line.append(f"Ideia de [{row['ideia']['autor']}]({row['ideia']['link']}), Stack Exchange, {row['ideia']['licenca']}; texto nosso.")
        else:
            line.append("Pergunta montada por modelo a partir de página muito vista: leia antes de usar.")
        out.append(" ".join(line))
    out += todo
    out += ["", "## Cobertura", "", *[f"- **{FONTES[k]}:** {v['estado']}" + (f", {v['pedidos'] - v['falhas']} de {v['pedidos']} pedidos." if v["pedidos"] else ".") + (f" Motivo: {clean('; '.join(v['motivos']))}." if v["motivos"] else "") for k, v in data["fontes"].items()],
            f"- **Examinado:** {data['examinadas']} páginas muito vistas e {data['banco']} ideias reescritas; {data['candidatos']} temas entraram na fila.",
            f"- **Memória:** {data['descansando']} temas da fila descansam ou já foram feitos. Tema mostrado volta depois de {cfg['descanso_dias']} dias; feito, nunca. Ela fica neste rascunho: não apague.",
            f"- **Fora:** {'; '.join(f'{v} por {k}' if k != 'não vira pergunta infantil' else f'{v} que não viram pergunta infantil' for k, v in sorted(data['fora'].items())) or 'nenhum'}.",
            f"- **YouTube:** {data['youtube']}. Fica em arquivo separado e não entra na ordem nem na confiança.",
            f"- **Dados:** visitas de {data['janela']}; coleta em {data['coletado_em']}. Sem IA, R$ 0. Fatos não conferidos: conferir antes do roteiro.",
            "- **Fontes dos dados:** Wikimedia (CC0), Stack Exchange (CC BY-SA [3.0](https://creativecommons.org/licenses/by-sa/3.0/) e [4.0](https://creativecommons.org/licenses/by-sa/4.0/)), [Google Trends](https://www.google.com/trends) e [The GDELT Project](https://www.gdeltproject.org/).", ""]
    return "\n".join(out)


# ---------------------------------------------------------------- execução
def run(cfg: dict, key: str, folder: Path, now: datetime, source=None, past: dict | None = None, token: str = "", get=radar.youtube.http_get) -> dict:
    subject = cfg["assuntos"][key]
    if not subject["ligado"]:
        raise ValueError(f"o assunto {key} está desligado em config/radar2.toml")
    past = memory(None) if past is None else past
    source = source or market.Recorder(MAX_REQUESTS, fetcher=Patient())
    began, step = time.monotonic(), lambda what: print(f"[{time.monotonic() - began:5.0f} s] {what}: {len(source.rows)} pedidos", file=sys.stderr, flush=True)
    titles, brazil = popular(cfg, source, now)
    known = describe(source, titles)
    topics, out = discover(cfg, subject, source, titles, known)
    step("páginas muito vistas")
    bank, fresh = ideas(cfg, subject, source, now)
    pages = describe(source, sorted({q["artigo"] for q in subject["perguntas"]}))
    for q in subject["perguntas"]:
        why = blocked(cfg, q["pergunta"])
        if why:
            out[why] = out.get(why, 0) + 1
            continue
        found = pages.get(q["artigo"], {"artigo": q["artigo"], "en": None})
        topics = [t for t in topics if t["artigo"] != found["artigo"]]   # a pergunta escrita à mão vale mais que o modelo
        topics.append({"pergunta": q["pergunta"], "artigo": found["artigo"], "en": found["en"], "area": q["area"], "clique": q["clique"],
                       "ideia": bank.get((q["site"], q["id"])), "entrada": "ideia"})
    step("Stack Exchange")
    seen: dict = {}
    for topic in topics:
        for project, name in (("pt.wikipedia", topic["artigo"]), ("en.wikipedia", topic["en"])):
            if (project, name) not in seen:
                seen[project, name] = visits(cfg, source, project, name, now) if name else None
        topic["pt"], topic["ingles"], topic["brasil"] = seen["pt.wikipedia", topic["artigo"]], seen["en.wikipedia", topic["en"]], brazil.get(topic["artigo"])
    step("visitas")
    rising(cfg, source, topics)
    topics = [t for t in topics if t["pt"] or t["ideia"] or t["em_alta"]]   # sem nenhum sinal, não há o que mostrar
    if cfg["gdelt_temas"]:
        news(cfg, source, pick(cfg, rank(cfg, topics, coverage(source.rows)), cfg["gdelt_temas"]), now)
        step("GDELT")
    state = coverage(source.rows)
    if not cfg["gdelt_temas"]:
        state["gdelt"]["estado"] = "desligada"
    queue = rank(cfg, topics, state) if state["wikipedia"]["estado"] != "caiu" or state["stackexchange"]["estado"] != "caiu" else []
    free = rested(cfg, subject, past, queue, now.date())
    picked = pick(cfg, free)
    if picked:   # semana sem página não gasta nada
        remember(past, picked, now.date())
    last = now.date() - timedelta(days=pais.DAY_LAG)
    data = {"schema": "biblr.radar2.v2", "assunto": key, "nome": subject["nome"], "data": now.date().isoformat(), "coletado_em": now.isoformat(timespec="minutes"),
            "janela": f"{last - timedelta(days=cfg['dias'] - 1)} a {last}", "temas": picked, "ideias_novas": fresh, "fontes": state, "examinadas": len(known), "banco": len(subject["perguntas"]),
            "candidatos": len(topics), "descansando": len(queue) - len(free), "novas": len(unseen(cfg, subject, past)), "fora": out, "execucao": os.environ.get("GITHUB_RUN_ID"), "minutos": round((time.monotonic() - began) / 60, 1),
            "fila": queue}
    folder.mkdir(parents=True)
    data["youtube"] = beside(cfg, picked, folder, now, token, get)
    save(cfg, data, past, folder)
    return data


def save(cfg: dict, data: dict, past: dict, folder: Path) -> None:
    folder.mkdir(parents=True, exist_ok=True)
    top = best(data["temas"], past)
    data["recomendados"], data["proximo"] = [t["pergunta"] for t in top], top[0]["pergunta"] if top else None
    for name, value in (("radar2.json", data), ("historico.json", past)):
        (folder / name).write_text(json.dumps(value, ensure_ascii=False, indent=1), encoding="utf-8")
    (folder / "radar2.md").write_text(page(cfg, data, past), encoding="utf-8")


def simulate(cfg: dict, key: str, data: dict, past: dict, weeks: int) -> str:
    """As próximas semanas, com a mesma escolha e a mesma memória da rodada de verdade. Os sinais ficam parados nos da base."""
    subject, day, out, seen = cfg["assuntos"][key], date.fromisoformat(data["data"]), [], []
    day += timedelta(days=-day.weekday() % 7)   # a primeira segunda
    for n in range(weeks):
        today = day + timedelta(days=7 * n)
        rows = pick(cfg, rested(cfg, subject, past, data["fila"], today))
        remember(past, rows, today)
        top = best(rows, past)
        seen += rows
        out += [f"### Semana {n + 1}, {today:%d/%m/%Y}", "", *[f"{i}. {r['pergunta']}" + (f" **(recomendado {top.index(r) + 1})**" if r in top else "") + (" (modelo)" if r["entrada"] == "modelo" else "") for i, r in enumerate(rows, 1)],
                "", f"Restam {len(unseen(cfg, subject, past))} perguntas novas.", ""]
    asks, pages = {r["pergunta"] for r in seen}, {r["artigo"] for r in seen}
    return "\n".join([f"{len(seen)} temas em {weeks} semanas; {len(seen) - len(asks)} perguntas repetidas e {len(seen) - len(pages)} assuntos repetidos.", "",
                      f"Sinais parados nos da coleta de {data['data']}. Numa semana real, a ordem muda.", "", *out])


def beside(cfg: dict, picked: list[dict], folder: Path, now: datetime, token: str, get) -> str:
    """Vídeos do YouTube ao lado, na pasta deles, como no radar semanal. Roda depois da escolha: não pode influir nela."""
    if not token or not picked:
        return "não consultado, falta a chave" if not token else "não consultado, sem tema"
    shape = {"base": "pt", "paises": [{"codigo": "BR", "nome": "Brasil", "idioma": "pt"}], "idiomas": {"pt": {"busca": "para crianças"}}, "youtube": cfg["youtube"]}
    rows = [{"tema": str(n), "nome": r["pergunta"], "idioma": "pt"} for n, r in enumerate(picked, 1)]
    clips = radar.videos(shape, rows, {r["tema"]: {"pt": {"nome": r["nome"]}} for r in rows}, now, token, get)
    (folder / "youtube").mkdir()
    (folder / "youtube" / "youtube.html").write_text(radar.videos_page(shape, clips, rows), encoding="utf-8")
    return f"{sum(len(r['videos']) for r in clips['listas'])} vídeos" + (f"; parou por {clips['parou_por']}" if clips["parou_por"] else "")


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--hoje", action="store_true")
    parser.add_argument("--listar", action="store_true")
    parser.add_argument("--assunto")
    parser.add_argument("--saida", type=Path)
    parser.add_argument("--memoria", type=Path)
    parser.add_argument("--marcar")
    parser.add_argument("--simular", type=int, choices=range(1, 14))
    parser.add_argument("--base", type=Path)
    parser.add_argument("--confirm-network", action="store_true")
    args = parser.parse_args(argv)
    now = datetime.now(timezone.utc).replace(microsecond=0)
    try:
        cfg = config()
        if args.listar:
            print(json.dumps(due(cfg, now.date()) if args.hoje else [k for k, s in cfg["assuntos"].items() if s["ligado"]]))
            return 0
        if not args.saida or args.saida.exists() or args.assunto not in cfg["assuntos"]:
            raise ValueError("use --assunto conhecido e uma pasta nova")
        past = memory(args.memoria)
        if args.simular:
            text = simulate(cfg, args.assunto, json.loads(args.base.read_text(encoding="utf-8")), past, args.simular)
            args.saida.mkdir(parents=True)
            (args.saida / "simulacao.md").write_text(text, encoding="utf-8")
            print(text)
            return 0
        if args.marcar or week(now.date()) in past["semanas"]:   # a semana já tem página: reescreve a mesma, sem gastar tema novo
            if not past["semanas"]:
                raise ValueError("ainda não há página para marcar")
            data = json.loads((args.memoria / "radar2.json").read_text(encoding="utf-8"))
            if args.marcar:
                print(f"marcado: {mark(past, data['temas'], args.marcar)}")
            save(cfg, data, past, args.saida)
            print(f"::notice title=Radar 2::Página da semana {week(date.fromisoformat(data['data']))} reescrita, sem temas novos")
            return 0
        if not args.confirm_network:
            raise ValueError("falta --confirm-network")
        data = run(cfg, args.assunto, args.saida, now, past=past, token=os.environ.get("YOUTUBE_API_KEY", "").strip())
    except (ValueError, OSError, KeyError) as exc:
        print(f"radar2: {type(exc).__name__}: {str(exc)[:200]}", file=sys.stderr)
        return 2
    down = [FONTES[n] for n, s in data["fontes"].items() if s["estado"] in ("caiu", "não consultada") and n in OBRIGATORIAS]
    for name, state in data["fontes"].items():
        if state["estado"] not in ("respondeu", "desligada"):
            print(f"::warning title=Radar 2::{FONTES[name]}: {state['estado']}, {state['falhas']} de {state['pedidos']} pedidos sem resposta")
    if data["novas"] < cfg["aviso_novas"]:
        print(f"::warning title=Radar 2::Restam {data['novas']} perguntas novas. A lista de ideias a reescrever está na página")
    print(json.dumps({"proximo": data["proximo"], "temas": [t["pergunta"] for t in data["temas"]], "fontes": {k: v["estado"] for k, v in data["fontes"].items()}}, ensure_ascii=False))
    return 3 if down or len(data["temas"]) < 10 else 0   # a página sai; a execução fica vermelha e o GitHub avisa por e-mail


if __name__ == "__main__":
    raise SystemExit(main())
