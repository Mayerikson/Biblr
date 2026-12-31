#!/usr/bin/env python3
"""Radar de temas: o que está forte em outro idioma e fraco no nosso, e o contrário. Sem IA e sem custo.

    python scripts/radar.py --saida PASTA --confirm-network     # PASTA nova
    python scripts/radar.py --saida PASTA --numero 1 --execucao 52872556111 --radar radar.json   # escolher; sem rede
    python scripts/radar.py --saida PASTA --tema "Por que o céu fica vermelho?"                  # tema do Founder; sem rede

Compara a posição de cada tema na Wikipédia de cada idioma, vê o que está em alta em cada país, conta a filmagem livre
e sugere três temas seguros e uma aposta, com motivo e risco. Reusa o gravador de market_signals.py, a leitura do Google Trends, a busca do
motor no Wikimedia Commons e youtube_signals.py. Falta de dado aparece como falta, nunca como zero.

O YouTube é opcional (YOUTUBE_API_KEY). Fica em arquivo separado e não entra na escolha: a política da API proíbe
criar métricas com os dados dela e manda apagar em 30 dias.
"""
from __future__ import annotations

import argparse
import html
import importlib.util
import json
import os
import re
import statistics
import sys
import time
import tomllib
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import quote, urlencode

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


def _script(name: str):
    spec = importlib.util.spec_from_file_location(name, ROOT / "scripts" / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


youtube = _script("youtube_signals")
market = youtube.market_signals
trends = market.trend_intelligence

METRICS = "https://wikimedia.org/api/rest_v1/metrics/pageviews"
MAX_REQUESTS = 400


def config(path: Path | None = None) -> dict:
    data = tomllib.loads((path or ROOT / "config" / "radar.toml").read_text(encoding="utf-8"))
    data["lista"] = sorted(market.load_market(data["temas"])["temas"], key=lambda t: t["id"])
    if data["base"] not in data["idiomas"] or any(p["idioma"] not in data["idiomas"] for p in data["paises"]):
        raise ValueError("idioma sem configuração")
    if len(data["lista"]) > 50 or not 7 <= data["dias"] <= 60 or not 1 <= data["youtube"]["dias_de_guarda"] <= 30:
        raise ValueError("limites do radar fora do seguro")
    return data


def ask(source, url: str) -> dict | None:
    try:
        return json.loads(source.fetch(url).data)
    except (ValueError, OSError):
        return None   # a falha fica registrada pelo gravador


# ---------------------------------------------------------------- coleta
def titles(cfg: dict, source) -> dict[str, dict[str, dict]]:
    """Artigo de cada tema em cada idioma, pelas ligações que a própria Wikipédia mantém."""
    base, out = cfg["base"], {t["id"]: {} for t in cfg["lista"]}
    api = f"https://{cfg['idiomas'][base]['projeto']}.org/w/api.php?"
    first = market.resolve_titles({"temas": cfg["lista"]}, source.fetch(market.titles_url({"temas": cfg["lista"], "coleta": {"wikipedia": cfg["idiomas"][base]["projeto"]}})).data)
    owner = {title: key for key, title in first.items() if title}
    for key, title in first.items():
        if title:
            out[key][base] = {"artigo": title, "nome": title}
    for code, lang in cfg["idiomas"].items():
        if code == base or not owner:
            continue
        data = ask(source, api + urlencode({"action": "query", "format": "json", "formatversion": "2", "prop": "langlinks", "lllang": code, "lllimit": "500", "titles": "|".join(owner)}))
        for page in ((data or {}).get("query") or {}).get("pages", []):
            if page.get("langlinks") and page["title"] in owner:
                found = page["langlinks"][0]["title"]
                out[owner[page["title"]]][code] = {"artigo": found, "nome": found}
        rows = {row[code]["artigo"]: key for key, row in out.items() if code in row}
        data = ask(source, f"https://{lang['projeto']}.org/w/api.php?" + urlencode({"action": "query", "format": "json", "formatversion": "2", "prop": "pageprops", "ppprop": "disambiguation", "titles": "|".join(rows)})) if rows else None
        for page in ((data or {}).get("query") or {}).get("pages", []):
            if page.get("title") in rows and ("disambiguation" in page.get("pageprops", {}) or page.get("missing")):
                del out[rows[page["title"]]][code]   # "Elefante" em espanhol é uma lista de sentidos, não o animal
        if lang.get("variante"):   # escrita usada no país, por exemplo chinês tradicional
            back = {row[code]["artigo"]: row[code] for row in out.values() if code in row}
            data = ask(source, f"https://{lang['projeto']}.org/w/api.php?" + urlencode({"action": "query", "format": "json", "formatversion": "2", "prop": "info", "inprop": "varianttitles", "titles": "|".join(back)})) if back else None
            for page in ((data or {}).get("query") or {}).get("pages", []):
                if page.get("title") in back:
                    back[page["title"]]["nome"] = (page.get("varianttitles") or {}).get(lang["variante"], page["title"])
    return out


def attention(cfg: dict, source, names: dict, now: datetime) -> dict[str, dict[str, dict]]:
    """Visualizações por milhão naquele idioma, para um idioma grande não ganhar só pelo tamanho."""
    size, last = cfg["dias"], now.date() - timedelta(days=2)
    start = last - timedelta(days=2 * size - 1)
    split = (last - timedelta(days=size - 1)).strftime("%Y%m%d")
    out: dict[str, dict[str, dict]] = {}
    for code, lang in cfg["idiomas"].items():
        total = ask(source, f"{METRICS}/aggregate/{lang['projeto']}/all-access/user/daily/{start:%Y%m%d}00/{last:%Y%m%d}00")
        days = [i["views"] for i in (total or {}).get("items", []) if i["timestamp"][:8] >= split]
        if not days:
            continue
        whole, out[code] = statistics.median(days), {}
        for key, row in names.items():
            if code not in row:
                continue
            data = ask(source, f"{METRICS}/per-article/{lang['projeto']}/all-access/user/{quote(row[code]['artigo'].replace(' ', '_'), safe='')}/daily/{start:%Y%m%d}/{last:%Y%m%d}")
            new = [i["views"] for i in (data or {}).get("items", []) if i["timestamp"][:8] >= split]
            old = [i["views"] for i in (data or {}).get("items", []) if i["timestamp"][:8] < split]
            if len(new) < size // 2 or statistics.median(new) < 10:
                continue
            view = {"por_dia": statistics.median(new), "por_milhao": round(statistics.median(new) / whole * 1e6, 2), "mudanca": None}
            if len(old) >= size // 2 and statistics.median(old) >= 10:
                view["mudanca"] = round((statistics.median(new) / statistics.median(old) - 1) * 100)
            out[code][key] = view
        shifts = [v["mudanca"] for v in out[code].values() if v["mudanca"] is not None]
        for view in out[code].values():   # em dezembro quase tudo cai; o que interessa é mudar mais que os outros
            view["frente_aos_outros"] = round(view["mudanca"] - statistics.median(shifts)) if view["mudanca"] is not None else None
    return out


def word(name: str) -> str:
    """Chinês, japonês e coreano não separam palavras com espaço. Em katakana, アリ (formiga) não pode achar アリーナ (arena)."""
    if re.fullmatch(r"[ァ-ヶー]+", name):
        return rf"(?<![ァ-ヶー]){re.escape(name)}(?![ァ-ヶー])"
    if re.search(r"[\u3040-\u30ff\u3400-\u9fff\uac00-\ud7a3]", name):
        return re.escape(name)
    return rf"(?<!\w){re.escape(name)}(?:s|es)?(?!\w)"


def rising(cfg: dict, source, names: dict) -> tuple[dict[str, list], dict[str, str]]:
    """Buscas em alta no Google, por país, que citam um tema da lista."""
    hits, state = {}, {}
    for land in cfg["paises"]:
        try:
            rows = trends.parse_rss(source.rss(land["codigo"]), land["codigo"])
        except (ValueError, OSError) as exc:
            state[land["codigo"]] = f"sem resposta ({str(exc)[:60]})"
            continue
        state[land["codigo"]] = f"{len(rows)} buscas lidas"
        for key, row in names.items():
            name = (row.get(land["idioma"]) or {}).get("nome", "")
            if len(name) < 2:
                continue
            mark = word(name)
            for item in rows:
                if re.search(mark, item["title"], re.I):
                    hits.setdefault(key, []).append({"pais": land["codigo"], "busca": item["title"], "volume": item["traffic_label"]})
    return hits, state


# ---------------------------------------------------------------- escolha
def compare(cfg: dict, seen: dict, hits: dict) -> list[dict]:
    """Posição do tema lá e aqui, só entre os temas que os dois idiomas têm. Forte é o terço de cima; fraco, a metade de baixo."""
    base, rows = cfg["base"], []
    place = lambda views, keys: {k: n for n, k in enumerate(sorted(keys, key=lambda k: (-views[k]["por_milhao"], k)), 1)}
    for code in (c for c in seen if c != base):
        both = sorted(set(seen[code]) & set(seen.get(base, {})))
        if len(both) < 12:
            continue   # com poucos temas em comum, a posição não quer dizer nada
        there, here = place(seen[code], both), place(seen[base], both)
        for key in both:
            if key in cfg["ja_feitos"]:
                continue
            bet = cfg["idiomas"][code].get("grupo") == "aposta"
            for kind, strong, weak in ((("aposta", there, here),) if bet else (("trazer", there, here), ("levar", here, there))):
                if strong[key] <= len(both) / 3 and weak[key] > len(both) / 2:
                    rows.append({"tema": key, "tipo": kind, "idioma": code, "diferenca": weak[key] - strong[key], "comparados": len(both),
                                 "aqui": seen[base][key] | {"posicao": here[key]}, "la": seen[code][key] | {"posicao": there[key]}, "em_alta": hits.get(key, [])})
    # empate: primeiro quem também está em alta no Google, depois quem cresce mais no idioma forte
    grow = lambda r: (r["aqui"] if r["tipo"] == "levar" else r["la"])["frente_aos_outros"] or 0
    return sorted(rows, key=lambda r: (-r["diferenca"], -len(r["em_alta"]), -grow(r), r["tema"], r["idioma"]))


def choose(cfg: dict, rows: list[dict], footage) -> tuple[list[dict], dict[str, int | str]]:
    """Percorre a fila e fica com os primeiros que têm filmagem livre bastante. Um tema aparece uma vez."""
    themes, count, picked = {t["id"]: t for t in cfg["lista"]}, {}, []
    for kind, wanted in cfg["sugestoes"].items():
        got, line = 0, [r for r in rows if r["tipo"] == kind]
        for fresh, row in [(True, r) for r in line] + [(False, r) for r in line]:   # primeiro um idioma de cada
            if got == wanted:
                break
            key = row["tema"]
            if key in {p["tema"] for p in picked} or fresh and row["idioma"] in {p["idioma"] for p in picked if p["tipo"] == kind}:
                continue
            if key not in count:
                try:
                    count[key] = len({r["id"] for r in footage(themes[key]["acervo"], "video", 60)})
                except Exception as exc:  # noqa: BLE001 - acervo sem resposta não é o mesmo que zero vídeos
                    count[key] = f"sem resposta ({type(exc).__name__})"
            if isinstance(count[key], int) and count[key] >= cfg["minimo_filmagens"]:
                picked.append(row | {"nome": themes[key]["nome"], "filmagens": count[key], "riscos": risks(cfg, row, count[key])})
                got += 1
    return picked, count


def risks(cfg: dict, row: dict, footage: int) -> list[str]:
    out = []
    if footage < 2 * cfg["minimo_filmagens"]:
        out.append(f"Pouca filmagem livre: {footage}.")
    strong = row["aqui"] if row["tipo"] == "levar" else row["la"]
    if (strong["frente_aos_outros"] or 0) <= -20:
        out.append("Perdeu interesse mais do que os outros temas no último mês.")
    if (strong["mudanca"] or 0) >= 100:
        out.append("Subiu muito de repente. Pode ser notícia passageira.")
    weak = row["la"] if row["tipo"] == "levar" else row["aqui"]
    if weak["posicao"] >= row.get("comparados", 99) - 1:
        out.append("Ficou quase em último do lado fraco. Pode ser engano: confira se o animal tem outro artigo principal naquele idioma.")
    if row["tipo"] == "levar":
        out.append("Precisa de revisão de alguém fluente antes de publicar.")
    return out


# ---------------------------------------------------------------- página
def page(cfg: dict, data: dict) -> str:
    lands, langs = {p["codigo"]: p["nome"] for p in cfg["paises"]}, {k: v["nome"] for k, v in cfg["idiomas"].items()}
    change = lambda v: "sem comparação" if v["mudanca"] is None else f"{v['mudanca']:+d}% em relação às 4 semanas anteriores"
    out = [f"# Radar de temas, {data['data']}", ""]
    if not data["sugestoes"]:
        out += ["**Sem sugestão nesta semana.** Faltou dado ou nenhum tema passou nas regras. Veja a cobertura no fim.", ""]
    for n, row in enumerate(data["sugestoes"], 1):
        there = langs[row["idioma"]]
        head = f"Forte em {there}, fraco em {langs[cfg['base']]}: **fazer em {langs[cfg['base']]}**" if row["tipo"] != "levar" else f"Forte em {langs[cfg['base']]}, fraco em {there}: **testar uma versão em {there}**"
        out += [f"## {n}. {'Aposta: ' if row['tipo'] == 'aposta' else ''}{row['nome'][0].upper() + row['nome'][1:]}", "", head + ".", "",
                f"- **Lá ({there}):** {row['la']['posicao']}º entre {row['comparados']} temas. {change(row['la'])}.",
                f"- **Aqui ({langs[cfg['base']]}):** {row['aqui']['posicao']}º entre {row['comparados']} temas. {change(row['aqui'])}.",
                "- **Em alta no Google hoje:** " + ("; ".join(f"{lands[h['pais']]} (“{h['busca']}”, {h['volume'] or 'volume não informado'})" for h in row["em_alta"]) or "não apareceu") + ".",
                f"- **Filmagens livres:** {row['filmagens']}.",
                "- **Riscos:** " + (" ".join(row["riscos"]) or "nenhum sinal nos dados."), ""]
    if data["sugestoes"]:
        out += ["## Como testar", "",
                "Mesmo tema, mesma duração e mesmo estilo, uma versão por idioma. Mude uma coisa por vez. Leia CTR e retenção em 28 dias.",
                "Só compare depois de seis vídeos em cada lado: um vídeo só não prova nada.", ""]
        if data.get("execucao"):
            out += ["## Para escolher", "", f"GitHub → Actions → **Radar de temas** → Run workflow. Em **numero**, o da sugestão. Em **execucao**, `{data['execucao']}`.", ""]
    out += ["## O que os números não dizem", "",
            "- A posição mede leitura na Wikipédia por **idioma**, não por país, e não é procura por vídeo.",
            "- O Google mostra só as buscas em alta no momento. Não aparecer não quer dizer falta de interesse.",
            "- A ordem é uma proposta e ainda não foi conferida com resultados nossos.", "",
            "## Cobertura", "", *[f"- **{lands[c]}:** Google Trends, {s}." for c, s in data["trends"].items()],
            *[f"- **{langs[c]}:** {data['temas_comparados'].get(c, 0)} de {len(cfg['lista'])} temas com dado na Wikipédia." for c in cfg["idiomas"]],
            *([f"- **Sem resposta do acervo, fora da escolha:** {', '.join(quiet)}."] if (quiet := sorted(k for k, v in data["filmagens"].items() if not isinstance(v, int))) else []),
            f"- **YouTube:** {data['youtube']}.", f"- **Pedidos:** {data['pedidos']['ok']} com resposta, {data['pedidos']['falhas']} sem resposta, em {data['minutos']} minutos. Custo: R$ 0. Nenhuma IA usada.", ""]
    return "\n".join(out)


def videos(cfg: dict, picked: list[dict], names: dict, now: datetime, key: str, get=youtube.http_get, pause: float = 3.0) -> dict:
    """Vídeos recentes dos temas sugeridos, por país, como o YouTube devolve."""
    lands = cfg["paises"]
    api, opt = youtube.Api(key, 40, 20, get), cfg["youtube"]
    found, clips, channels, stop = [], {}, {}, None
    since = (now - timedelta(days=opt["dias_recentes"])).strftime("%Y-%m-%dT00:00:00Z")
    try:
        for row in picked:
            for land in (p for p in lands if p["idioma"] in (cfg["base"], row["idioma"])):
                name = names[row["tema"]].get(land["idioma"])
                if not name:
                    continue
                query = f"{name['nome']} {cfg['idiomas'][land['idioma']]['busca']}"
                lang = cfg["idiomas"][land["idioma"]].get("variante", land["idioma"])
                time.sleep(pause if get is youtube.http_get else 0)   # o YouTube recusa buscas em rajada
                items = api.call("search", part="id", type="video", fields="items(id/videoId)", maxResults=opt["videos"], regionCode=land["codigo"],
                                 relevanceLanguage="zh-Hant" if lang == "zh-tw" else lang, safeSearch="moderate", order="viewCount", publishedAfter=since, q=query)
                found.append({"tema": row["tema"], "pais": land["codigo"], "consulta": query, "videos": [i["id"]["videoId"] for i in items if i.get("id", {}).get("videoId")]})
        ids = list(dict.fromkeys(v for r in found for v in r["videos"]))
        for at in range(0, len(ids), 50):
            clips |= {r["id"]: r for r in api.call("videos", part="snippet,contentDetails,statistics", id=",".join(ids[at:at + 50]), maxResults=50, fields=youtube.VIDEO_FIELDS)}
        owners = list(dict.fromkeys(r["snippet"]["channelId"] for r in clips.values()))
        for at in range(0, len(owners), 50):
            channels |= {r["id"]: r for r in api.call("channels", part="snippet,statistics", id=",".join(owners[at:at + 50]), maxResults=50, fields=youtube.CHANNEL_FIELDS)}
    except youtube.Stop as exc:
        stop = str(exc)
    return {"coletado_em": now.isoformat(timespec="seconds"), "apagar_ate": (now + timedelta(days=opt["dias_de_guarda"])).date().isoformat(),
            "listas": found, "videos": clips, "canais": channels, "parou_por": stop}


def videos_page(cfg: dict, data: dict, picked: list[dict]) -> str:
    lands, names, cell = {p["codigo"]: p["nome"] for p in cfg["paises"]}, {r["tema"]: r["nome"] for r in picked}, lambda v: html.escape("não informado" if v is None else str(v))
    parts = []
    for row in data["listas"]:
        lines = []
        for key in row["videos"]:
            clip = data["videos"].get(key)
            if not clip or not re.fullmatch(r"[\w-]{6,20}", key):
                continue
            info, owner = clip["snippet"], data["canais"].get(clip["snippet"]["channelId"], {}).get("statistics", {})
            lines.append(f"<tr><td><a href='https://www.youtube.com/watch?v={key}'>{cell(info['title'])}</a></td><td>{cell(info['channelTitle'])}</td><td>{cell(info['publishedAt'][:10])}</td>"
                         f"<td>{cell(clip.get('statistics', {}).get('viewCount'))}</td><td>{cell(owner.get('subscriberCount'))}</td></tr>")
        parts.append(f"<h2>{cell(names[row['tema']])}: {cell(lands[row['pais']])}</h2><p>Busca: “{cell(row['consulta'])}”</p><table><tr><th>Vídeo</th><th>Canal</th><th>Publicado</th><th>Visualizações</th><th>Inscritos</th></tr>{''.join(lines)}</table>")
    return ("<!doctype html><html lang='pt-BR'><meta charset='utf-8'><meta name='viewport' content='width=device-width'><title>Vídeos do YouTube por país</title><style>body{font:16px sans-serif;max-width:1000px;margin:2em auto;padding:0 1em;color:#1d1d1f;background:#fff}"
            "table{border-collapse:collapse;width:100%}td,th{border-bottom:1px solid #ccc;padding:6px;text-align:left}</style><h1>Vídeos do YouTube por país</h1>"
            f"<p>Fonte: YouTube, coletado em {cell(data['coletado_em'])}. <b>Apague até {cell(data['apagar_ate'])}.</b> Mais vistos dos últimos {cfg['youtube']['dias_recentes']} dias, na ordem do YouTube. "
            f"Olhe se há canal com poucos inscritos e muitas visualizações. <a href='https://www.youtube.com/t/terms'>Termos do YouTube</a></p>{''.join(parts)}</html>")


# ---------------------------------------------------------------- tema escolhido, para o motor
def phrase(name: str) -> str:
    """O nome da lista vira a frase do formulário: maiúscula e, se for pergunta, interrogação."""
    text = name[0].upper() + name[1:]
    return text + "?" if re.match(r"(por que|como|o que|qual|quem|quando|onde)\b", text, re.I) and text[-1] not in "?!." else text


def handoff(cfg: dict, now: datetime, number: str = "", run_id: str = "", saved: dict | None = None, typed: str = "", real: bool = False) -> dict:
    """tema.json (biblr.tema.v1, docs/produto/README.md). O que não se sabe fica nulo."""
    number, typed = number.strip(), re.sub(r"\s+", " ", typed).strip()
    if bool(number) == bool(typed):
        raise ValueError("preencha o número da sugestão ou o tema, só um dos dois")
    market_file = market.load_market(cfg["temas"])
    place, known = market_file["mercado"], {t["id"]: t for t in cfg["lista"]}
    out = {"schema": "biblr.tema.v1", "tema": typed, "idioma": place["idioma"], "pais": place["pais"], "publico": None, "infantil": None, "motivo": None,
           "provas": [], "filmagens_livres": None, "risco": None, "origem": "digitado", "escolhido_em": now.isoformat(timespec="seconds") if real else None}
    if typed:
        if not 5 <= len(typed) <= 200:   # mesmo limite do formulário do motor
            raise ValueError("o tema precisa ter de 5 a 200 letras")
        same = lambda text: re.sub(r"\W+", " ", text.casefold()).strip()
        found = next((t for t in cfg["lista"] if same(t["nome"]) == same(typed)), None)
        return out | ({"publico": place["publico"]} if found else {})
    rows = (saved or {}).get("sugestoes")
    if not isinstance(rows, list):
        raise ValueError("a execução informada não tem a página do radar")
    if not re.fullmatch(r"[1-9]\d?", number) or int(number) > len(rows):
        raise ValueError(f"a execução {run_id} tem {len(rows)} sugestão(ões); não existe a de número {number}")
    row = rows[int(number) - 1]
    base, other = cfg["idiomas"][cfg["base"]], cfg["idiomas"][row["idioma"]]
    if row["tipo"] == "levar":
        raise ValueError(f"a sugestão {number} ({row['nome']}) é para fazer em {other['nome']}, e o motor só fala {base['nome']}. Para fazer em {base['nome']}, digite o tema no campo tema")
    names = saved["nomes"][row["tema"]]
    proofs = [f"https://{lang['projeto']}.org/wiki/{quote(names[code]['artigo'].replace(' ', '_'))}" for code, lang in ((row["idioma"], other), (cfg["base"], base))]
    if row["tema"] in known:
        proofs.append("https://commons.wikimedia.org/w/index.php?" + urlencode({"search": known[row["tema"]]["acervo"] + " filetype:video", "ns6": "1"}))
    return out | {"tema": phrase(row["nome"]), "publico": place["publico"], "provas": proofs, "filmagens_livres": row["filmagens"], "risco": " ".join(row["riscos"]) or None,
                  "motivo": f"Forte em {other['nome']} ({row['la']['posicao']}º de {row['comparados']} temas) e fraco em {base['nome']} ({row['aqui']['posicao']}º), por leitura na Wikipédia em {saved['data']}.",
                  "origem": f"radar, execução {run_id}, sugestão {number}"}


def handoff_page(cfg: dict, theme: dict) -> str:
    footage = theme["filmagens_livres"]
    out = ["# Tema para o motor", "", "```text", theme["tema"], "```", "",
           "1. Copie a frase acima.", "2. Abra o [Motor MVP 7](https://github.com/Mayerikson/Biblr/actions/workflows/motor-mvp7.yml) → Run workflow.",
           "3. Em **etapa**, deixe `previa`. Em **tema**, apague o exemplo e cole a frase. Não mude o resto.", "4. Run workflow. A prévia demora de 14 a 30 minutos.", "",
           f"- **Motivo:** {theme['motivo'] or 'escolha do Founder; o radar não mediu'}",
           f"- **Filmagens livres:** {'não conferidas' if footage is None else str(footage) + (', pela contagem do radar, que varia de uma rodada para outra' if theme['origem'].startswith('radar') else ', olhadas uma a uma pela IA local')}.",
           f"- **Risco:** {theme['risco'] or ('não avaliado' if footage is None else 'nenhum sinal nos dados')}",
           f"- **Origem:** {theme['origem']}."]
    if any(phrase(t["nome"]).rstrip("?") == theme["tema"].rstrip("?") for t in cfg["lista"] if t["id"] in cfg["ja_feitos"]):
        out.append("- **Atenção:** este tema já foi feito.")
    out += [f"- **Prova:** <{url}>" for url in theme["provas"]]
    if not theme["escolhido_em"]:
        out += ["", "**Ensaio:** rodou fora da `main`, então não vale como escolha e a data ficou vazia."]
    return "\n".join(out) + "\n"


# ---------------------------------------------------------------- execução
def run(cfg: dict, folder: Path, now: datetime, source=None, footage=None, key: str = "", get=youtube.http_get) -> dict:
    if source is None:
        source = market.Recorder(MAX_REQUESTS)
    if footage is None:
        from vbp.motor.cenas import commons, patience
        patience["resta"] = 480.0   # o motor aceita esperar 25 minutos pelo acervo; o radar, 8

        def footage(*args):
            time.sleep(2)
            return commons(*args)
    began, step = time.monotonic(), lambda what: print(f"[{time.monotonic() - began:5.0f} s] {what}: {len(source.rows)} pedidos", file=sys.stderr, flush=True)
    names = titles(cfg, source)
    step("nomes")
    seen = attention(cfg, source, names, now)
    step("Wikipédia")
    hits, state = rising(cfg, source, names)
    step("Google Trends")
    picked, count = choose(cfg, compare(cfg, seen, hits), footage)
    step("filmagens")
    data = {"versao": 1, "data": now.date().isoformat(), "sugestoes": picked, "trends": state,
            "temas_comparados": {k: len(v) for k, v in seen.items()}, "posicoes": seen, "nomes": names, "filmagens": count,
            "pedidos": {"ok": sum(r["status"] == "OK" for r in source.rows), "falhas": sum(r["status"] != "OK" for r in source.rows)},
            "minutos": round((time.monotonic() - began) / 60, 1), "execucao": os.environ.get("GITHUB_RUN_ID") or None,
            "falhas": sorted({f"{r['url'].split('/')[2]}: {r['status']}" for r in source.rows if r["status"] != "OK"})}
    folder.mkdir(parents=True)
    if key and picked:
        clips = videos(cfg, picked, names, now, key, get)
        (folder / "youtube").mkdir()
        (folder / "youtube" / "youtube.html").write_text(videos_page(cfg, clips, picked), encoding="utf-8")
        data["youtube"] = f"{sum(map(len, (r['videos'] for r in clips['listas'])))} vídeos em arquivo separado" + (f"; parou por {clips['parou_por']}" if clips["parou_por"] else "")
    else:
        data["youtube"] = "não consultado, falta a chave" if not key else "não consultado, sem tema sugerido"
    (folder / "radar.json").write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    (folder / "radar.md").write_text(page(cfg, data), encoding="utf-8")
    return data


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--saida", type=Path, required=True)
    parser.add_argument("--confirm-network", action="store_true")
    parser.add_argument("--numero", default="", help="número da sugestão escolhida")
    parser.add_argument("--execucao", default="", help="execução do radar em que a sugestão apareceu")
    parser.add_argument("--radar", type=Path, help="radar.json dessa execução")
    parser.add_argument("--tema", default="", help="tema do Founder, em vez de uma sugestão")
    parser.add_argument("--valendo", action="store_true", help="registra a data da escolha; sem isto é ensaio")
    args = parser.parse_args(argv)
    if args.numero.strip() or args.tema.strip():
        try:
            if args.saida.exists():
                raise ValueError("use uma pasta nova")
            cfg = config()
            saved = json.loads(args.radar.read_text(encoding="utf-8")) if args.radar else None
            theme = handoff(cfg, datetime.now(timezone.utc), args.numero, args.execucao, saved, args.tema, args.valendo)
        except (ValueError, OSError, KeyError) as exc:
            print(f"radar: {str(exc)[:300]}", file=sys.stderr)
            return 2
        args.saida.mkdir(parents=True)
        (args.saida / "tema.json").write_text(json.dumps(theme, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        (args.saida / "tema.md").write_text(handoff_page(cfg, theme), encoding="utf-8")
        print(theme["tema"])
        return 0
    if not args.confirm_network or args.saida.exists():
        print("radar: use --confirm-network e uma pasta nova", file=sys.stderr)
        return 2
    try:
        data = run(config(), args.saida, datetime.now(timezone.utc).replace(microsecond=0), key=os.environ.get("YOUTUBE_API_KEY", "").strip())
    except (ValueError, OSError, KeyError) as exc:
        print(f"radar: {type(exc).__name__}: {str(exc)[:200]}", file=sys.stderr)
        return 2
    print(json.dumps({"sugestoes": [(r["tipo"], r["tema"], r["idioma"]) for r in data["sugestoes"]], **data["pedidos"], "falhas_por_fonte": data["falhas"]}, ensure_ascii=False))
    return 0 if data["sugestoes"] else 3


if __name__ == "__main__":
    raise SystemExit(main())
