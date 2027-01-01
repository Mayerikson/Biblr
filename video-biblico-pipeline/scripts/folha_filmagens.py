#!/usr/bin/env python3
"""Folha de quadros de um assunto, para alguém olhar e decidir. Sem IA: só busca, filtra a licença e monta as imagens.

    python scripts/folha_filmagens.py --saida PASTA --buscas "pt:coruja; owl head turning; Bubo bubo" --confirm-network

"categoria:Videos of owls" lê a categoria do Commons e as de dentro dela, sem usar a busca, que vive ocupada.
Serve para qualquer tema. "pt:" na frente avisa que a busca está em português; sem nada, é inglês ou nome científico.
Fontes: Wikimedia Commons, NASA, Internet Archive (só o que veio do Flickr), Pixabay (com PIXABAY_API_KEY) e Coverr (com COVERR_API_KEY; opcional).
Cada fonte responde sozinha. Se uma cair, a folha diz qual foi e segue com as outras: silêncio nunca vira zero.
"pagina:https://..." reabre uma filmagem do Commons, do Internet Archive ou do Pixabay, com até 60 quadros: serve para conferir de novo ou ver se ela ainda existe.
Com --amostra 10, conta tudo e abre só 10 vídeos, repartidos entre as fontes.

Sai: folha-NN.jpg (4 quadros por vídeo, para triagem), detalhe/NNN.jpg (até 30 quadros com o tempo), nitido/NNN.jpg (um quadro do arquivo bom),
filmagens.json e folha.md.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from vbp.motor import cenas  # noqa: E402
from vbp.motor.texto import AGENT, get_json  # noqa: E402

API = "https://commons.wikimedia.org/w/api.php?"
ESPERAS = (5, 10, 20, 40)     # segundos, quando o acervo diz que está ocupado
POR_BUSCA, MAXIMO = 300, 170       # resultados lidos por busca; vídeos na folha
MINIMO, LONGO = 5.0, 1500.0        # segundos de duração
GRANDE = 500_000_000               # maior arquivo baixado para tirar quadros
TETO = {"commons": 170, "archive": 60, "pixabay": 40, "nasa": 10, "coverr": 20}   # vídeos abertos por fonte: nada de baixar em massa
NOMES = {"commons": "Wikimedia Commons", "archive": "Internet Archive (Flickr)", "pixabay": "Pixabay", "nasa": "NASA", "coverr": "Coverr"}
VALIDADE = 24 * 3600               # o Pixabay pede para guardar a resposta por 24 horas
log = lambda *a: print(*a, file=sys.stderr, flush=True)


# ---------------------------------------------------------------- busca
def pedir(params: dict, get=get_json, sleep=time.sleep) -> dict:
    """Um pedido ao Commons. Ocupado, limite ou resposta pela metade: espera e tenta de novo; se continuar, erro."""
    problem = ""
    for wait in (*ESPERAS, None):
        try:
            data = get(API + urllib.parse.urlencode(params))
            notes = json.dumps(data.get("warnings") or {}).lower()
            if "error" not in data and "partial" not in notes and "timed out" not in notes:
                return data
            problem = str((data.get("error") or {}).get("code") or "resposta pela metade")
            if "error" in data and not any(w in problem for w in ("busy", "timeout", "maxlag", "ratelimited", "unavailable", "backend")):
                break
        except urllib.error.HTTPError as exc:
            problem = f"HTTP {exc.code}"
            if exc.code not in (429, 500, 502, 503, 504):
                break
        except (OSError, ValueError) as exc:
            problem = type(exc).__name__
        if wait is not None:
            log("  acervo:", problem, "- espera", wait, "s")
            sleep(wait)
    raise cenas.Busy(problem)


def procurar(query: str, get=get_json, sleep=time.sleep) -> tuple[dict, str | None]:
    """Todas as páginas de uma busca. Devolve o que veio e, se faltou algo, o quê."""
    if query.lower().startswith("categoria:"):
        return categoria(query[10:].strip(), get, sleep)
    return ler({"generator": "search", "gsrnamespace": 6, "gsrlimit": 25, "gsrsearch": f"{query} filetype:video"}, get, sleep)


def categoria(name: str, get, sleep, most: int = 40) -> tuple[dict, str | None]:
    """Os arquivos de uma categoria e das que estão dentro dela, até três níveis."""
    pages, line, seen, gaps = {}, [(name, 0)], {name}, []
    while line:
        here, depth = line.pop(0)
        found, gap = ler({"generator": "categorymembers", "gcmtitle": "Category:" + here, "gcmtype": "file", "gcmlimit": 25}, get, sleep)
        pages |= found
        if gap:
            gaps.append(f"{here}: {gap}")
        try:
            inside = pedir({"action": "query", "format": "json", "list": "categorymembers", "cmtitle": "Category:" + here, "cmtype": "subcat", "cmlimit": 100}, get, sleep)["query"]["categorymembers"] if depth < 3 else []
        except (cenas.Busy, KeyError) as exc:
            gaps.append(f"{here}: categorias de dentro não lidas ({exc})")
            if not found:
                break
            continue
        for title in (i["title"].split(":", 1)[1] for i in inside):
            if title not in seen and len(seen) < most:
                seen.add(title)
                line.append((title, depth + 1))
        if here == name and not found and not inside and not gap:
            return {}, "categoria vazia ou com outro nome"
        sleep(.5)
    return pages, "; ".join(gaps) or None


def ler(source: dict, get, sleep) -> tuple[dict, str | None]:
    base = {"action": "query", "format": "json", **source,
            "prop": "videoinfo", "viprop": "url|size|mime|extmetadata|derivatives|sha1", "viurlwidth": 640, "vilimit": 50}
    pages, more = {}, {}
    while True:
        try:
            data = pedir(base | more, get, sleep)
        except cenas.Busy as exc:
            return pages, f"parou com {len(pages)} resultados ({exc})"
        for key, page in ((data.get("query") or {}).get("pages") or {}).items():
            pages[key] = {**pages.get(key, {}), **page}
        more = data.get("continue") or {}
        if not more:
            break
        if len(pages) >= POR_BUSCA and "vicontinue" not in more:
            return pages, f"lidos só os {len(pages)} primeiros"
        sleep(1)
    pages = {k: p for k, p in pages.items() if not (p.get("videoinfo") and str(p["videoinfo"][0].get("mime", "")).startswith(("image", "audio")))}
    blank = sum(not p.get("videoinfo") for p in pages.values())
    return pages, f"{blank} resultado(s) sem os dados do vídeo" if blank else None


def ficha(page: dict) -> tuple[dict | None, str]:
    """A filmagem pronta para a folha, ou o motivo de ficar fora."""
    info = (page.get("videoinfo") or [{}])[0]
    meta, wide, tall, length = info.get("extmetadata") or {}, info.get("width") or 0, info.get("height") or 0, float(info.get("duration") or 0)
    title, rights = page.get("title", "").removeprefix("File:"), cenas.licence(info.get("extmetadata") or {})
    if not info:
        return None, "sem dados"
    if not rights:
        return None, "licença não serve"
    if wide < 1280 or tall < 700:
        return None, "menor que 1280x720"
    if wide < tall * 1.15:
        return None, "em pé"
    if not MINIMO <= length <= LONGO:
        return None, "duração fora de 5 s a 25 min"
    files = [d for d in info.get("derivatives", []) if d.get("height") and d.get("src") and "video" in d.get("type", "")]
    good = sorted((d for d in files if d["height"] >= 700), key=lambda d: (abs(d["height"] - 1080), d.get("bandwidth", 0)))
    low = sorted((d for d in files if 340 <= d["height"] <= 480), key=lambda d: d["height"]) or sorted((d for d in files if d["height"] < 700), key=lambda d: -d["height"])
    clean = lambda key: cenas.clean((meta.get(key) or {}).get("value"))
    return {"id": "commons:" + title, "titulo": title, "autor": clean("Artist")[:160], "licenca": rights[1], "pagina": info.get("descriptionurl", ""), "descricao": clean("ImageDescription")[:400],
            "categorias": clean("Categories")[:300], "duracao": round(length, 1), "tamanho": f"{wide}x{tall}", "sha1": info.get("sha1"), "arquivo": good[0]["src"] if good else info["url"],
            "leve": (low or good or [{"src": info["url"]}])[0]["src"], "so_original": not good, "titulo_barrado_no_motor": bool(cenas.BAD_TITLE.search(title)), "flickr": flickr(json.dumps(meta))}, ""


def flickr(text: str) -> str | None:
    """O número do vídeo no Flickr: o mesmo arquivo costuma estar no Commons e no Internet Archive."""
    found = re.search(r"flickr\.com/photos/[^/\s\"]+/(\d+)", text)
    return found[1] if found else None


def lingua(query: str) -> tuple[str, str]:
    return ("pt", query[3:].strip()) if query.lower().startswith("pt:") else ("en", query)


def medida(wide: int, tall: int, length: float) -> str:
    """O motivo de ficar fora pelo tamanho ou pela duração; vazio quando serve."""
    if wide < 1280 or tall < 700:
        return "menor que 1280x720"
    if wide < tall * 1.15:
        return "em pé"
    return "" if MINIMO <= length <= LONGO else "duração fora de 5 s a 25 min"


def linha(key: str, title: str, author: str, rights: str, page: str, good: str, light: str, wide: int, tall: int, length: float, about: str = "", photo: str | None = None) -> dict:
    return {"id": key, "titulo": title, "autor": author[:160], "licenca": rights, "pagina": page, "descricao": about[:400], "categorias": "", "duracao": round(length, 1), "tamanho": f"{wide}x{tall}",
            "sha1": key, "arquivo": good, "leve": light or good, "so_original": False, "titulo_barrado_no_motor": bool(cenas.BAD_TITLE.search(title)), "flickr": photo}


class Caiu(RuntimeError):
    """A fonte não respondeu. A mensagem nunca leva endereço, porque o endereço pode ter a chave."""


def tentar(url: str, get=get_json, sleep=time.sleep, waits=(10, 30)) -> dict:
    for wait in (*waits, None):
        try:
            return get(url)
        except urllib.error.HTTPError as exc:
            problem = f"HTTP {exc.code}"
            if exc.code not in (429, 500, 502, 503, 504):
                break
        except (OSError, ValueError) as exc:
            problem = type(exc).__name__
        if wait is not None:
            sleep(wait)
    raise Caiu(problem) from None


# Cada fonte devolve: vídeos que servem, motivos dos que ficaram fora, buscas que faltaram e quantos resultados leu.
def do_commons(queries, get, sleep):
    pages, missing, order, silent = {}, {}, list(queries), 0
    for again in (False, True):
        for query in order:
            if silent == 2:   # duas buscas seguidas sem nada: o acervo caiu, não vale esperar pelas outras
                missing[query] = "não perguntado, o acervo parou de responder"
                continue
            found, gap = procurar(lingua(query)[1], get, sleep)
            for key, page in found.items():
                if page.get("videoinfo") or key not in pages:
                    pages[key] = page
            missing.pop(query, None)
            if gap:
                missing[query] = gap
            silent = silent + 1 if gap and not found and not gap.startswith("categoria") else 0
            log(f"commons, {query}: {len(found)} resultados, {len(pages)} no total" + (f"; FALTOU: {gap}" if gap else ""))
            sleep(1)
        order = [q for q, gap in missing.items() if not gap.startswith(("lidos", "categoria vazia"))]
        if not order or again:
            break
        silent = 0
        sleep(60)
    rows, out, prints = [], {}, set()
    for page in pages.values():
        row, why = ficha(page)
        if row and row["sha1"] in prints:
            row, why = None, "arquivo idêntico"
        if not row:
            out[why] = out.get(why, 0) + 1
            continue
        prints.add(row["sha1"])
        rows.append(row)
    return rows, out, missing, len(pages)


def do_nasa(queries, get, sleep):
    rows, out, missing, seen = [], {}, {}, set()
    for query in [q for q in queries if lingua(q)[0] == "en" and ":" not in q][:3]:
        try:
            found = cenas.nasa(query, "video", 20)
        except Exception as exc:  # noqa: BLE001 - qualquer falha da NASA fica escrita e não apaga as outras fontes
            missing[query] = f"HTTP {exc.code}" if isinstance(exc, urllib.error.HTTPError) else type(exc).__name__
            continue
        for r in found:
            if r["id"] in seen:
                continue
            seen.add(r["id"])
            wide, tall, length = tamanho(r["arquivo"])
            if not wide:
                missing[r["titulo"][:60]] = "tamanho não lido"
            elif why := medida(wide, tall, length):
                out[why] = out.get(why, 0) + 1
            else:
                rows.append(linha(r["id"], r["titulo"], r["autor"], r["licenca"], r["pagina"], r["arquivo"], r["leve"], wide, tall, length, r["descricao"]))
        sleep(1)
    return rows, out, missing, len(seen)


def tamanho(url: str) -> tuple[int, int, float]:
    try:
        text = subprocess.run(["ffprobe", "-v", "error", *cenas.web(url), "-select_streams", "v:0", "-show_entries", "stream=width,height:stream_side_data=rotation:format=duration", "-of", "json", url], capture_output=True, text=True, timeout=90).stdout
        data = json.loads(text or "{}")
        stream = data["streams"][0]
        wide, tall = int(stream["width"]), int(stream["height"])
        if any(abs(int(x.get("rotation") or 0)) % 180 == 90 for x in stream.get("side_data_list") or []):
            wide, tall = tall, wide
        return wide, tall, float(data["format"]["duration"])
    except (ValueError, KeyError, IndexError, subprocess.SubprocessError):
        return 0, 0, 0.0


LIVRES = {"by": "CC BY", "zero": "CC0", "mark": "Domínio público"}


def licenca_archive(url: object) -> str | None:
    """Só CC BY, CC0 e domínio público. BY-NC, BY-SA e BY-ND não servem."""
    found = re.fullmatch(r"https?://creativecommons\.org/(?:licenses/(by)|publicdomain/(zero|mark))/([\d.]+)/?", str(url or "").strip())
    return f"{LIVRES[found[1] or found[2]]} {found[3]}" if found else None


def do_archive(queries, get, sleep, most: int = 150):
    """Só a coleção que veio do Flickr. A licença é lida outra vez na ficha de cada item, não na busca."""
    found, out, missing, rows = {}, {}, {}, []
    for query in [q for q in queries if ":" not in lingua(q)[1]]:
        words = '"' + lingua(query)[1].replace('"', "") + '"'
        ask = f"identifier:Flickr-* AND mediatype:movies AND (title:{words} OR subject:{words} OR description:{words})"
        try:
            reply = tentar("https://archive.org/advancedsearch.php?" + urllib.parse.urlencode({"q": ask, "fl[]": ["identifier", "licenseurl"], "rows": 500, "output": "json"}, doseq=True), get, sleep)["response"]
            found |= {d["identifier"]: d for d in reply["docs"]}
            if reply["numFound"] > len(reply["docs"]):
                missing[query] = f"lidos só os {len(reply['docs'])} primeiros de {reply['numFound']}"
        except (Caiu, KeyError, TypeError) as exc:
            missing[query] = str(exc) if isinstance(exc, Caiu) else "resposta sem dados"
        sleep(1)
    free = [k for k, d in found.items() if licenca_archive(d.get("licenseurl"))]
    if len(found) > len(free):
        out["licença não serve"] = len(found) - len(free)
    if len(free) > most:
        missing["fichas dos itens"] = f"lidas só {most} de {len(free)}"
    for key in free[:most]:
        try:
            data = tentar("https://archive.org/metadata/" + urllib.parse.quote(key), get, sleep, (10,))
        except Caiu as exc:
            missing[key] = str(exc)
            continue
        row, why = ficha_archive(key, data)
        if row:
            rows.append(row)
        else:
            out[why] = out.get(why, 0) + 1
        sleep(.3)
    return rows, out, missing, len(found)


def ficha_archive(key: str, data: dict) -> tuple[dict | None, str]:
    meta, number = data.get("metadata") or {}, lambda f, k: float(f.get(k) or 0)
    rights = licenca_archive(meta.get("licenseurl"))
    if not rights or not key.startswith("Flickr-"):
        return None, "licença não serve"
    if meta.get("identifier", key) != key or meta.get("mediatype", "movies") != "movies" or data.get("is_dark") or not meta.get("creator"):
        return None, "ficha trocada, fechada ou sem autor"
    files = [f for f in data.get("files") or [] if number(f, "height") and str(f.get("name", "")).lower().endswith((".mp4", ".mov", ".m4v", ".avi", ".ogv", ".mpg", ".webm", ".wmv"))]
    if not files:
        return None, "sem dados"
    best = max(files, key=lambda f: number(f, "height"))
    wide, tall, length = int(number(best, "width")), int(number(best, "height")), number(best, "length")
    if why := medida(wide, tall, length):
        return None, why
    small = min((f for f in files if number(f, "height") >= 340), key=lambda f: number(f, "height"))
    link = lambda f: f"https://archive.org/download/{key}/" + f["name"]
    text = lambda k: cenas.clean(" ".join(v) if isinstance(v := meta.get(k) or "", list) else v)
    return linha("archive:" + key, text("title"), text("creator"), rights, "https://archive.org/details/" + key, link(best), link(small), wide, tall, length, text("subject") + " " + text("description"), key[7:]), ""


def inteira(data: dict, key: str = "") -> dict:
    """Recusa resposta de erro, pela metade ou que repita a chave. Ela não é guardada nem vira zero."""
    hits = data.get("hits") if isinstance(data, dict) else None
    if not isinstance(hits, list) or data.get("error") or (data.get("totalHits", data.get("total", 0)) and not hits) or (key and key in urllib.parse.unquote_plus(json.dumps(data))):
        raise Caiu("resposta inválida")
    return data


def guardada(folder: Path | None, name: str, ask, now=time.time, key: str = "") -> dict:
    """A resposta com menos de 24 horas vem do disco. O nome e o conteúdo não têm a chave."""
    path = folder / (hashlib.sha256(name.encode()).hexdigest()[:24] + ".json") if folder else None
    if path and path.is_file():
        old = json.loads(path.read_text(encoding="utf-8"))
        if 0 <= now() - old["quando"] < VALIDADE:
            return inteira(old["resposta"])
    data = inteira(ask(), key)
    if path:
        folder.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps({"quando": now(), "resposta": data}), encoding="utf-8")
    return data


def do_pixabay(queries, get, sleep, key: str, store: Path | None = None):
    """No máximo quatro buscas por tema, uma página cada. Licença: uso comercial dentro do vídeo; proibido distribuir o clipe solto."""
    portuguese, english = ([q for q in queries if lingua(q)[0] == tongue and ":" not in lingua(q)[1]] for tongue in ("pt", "en"))
    chosen = (portuguese[:1] + english)[:4]
    hits, out, missing, rows = {}, {}, {}, []
    for query in chosen:
        tongue, words = lingua(query)
        params = {"q": words[:100], "lang": tongue, "video_type": "film", "safesearch": "true", "per_page": 50}
        try:
            data = guardada(store, json.dumps(params, sort_keys=True), lambda: tentar("https://pixabay.com/api/videos/?" + urllib.parse.urlencode(params | {"key": key}), get, sleep), key=key)
            hits |= {h["id"]: h for h in data["hits"]}
            if data.get("totalHits", 0) > len(data["hits"]):
                missing[query] = f"lidos só os {len(data['hits'])} primeiros de {data['totalHits']}"
        except (Caiu, KeyError, TypeError) as exc:
            missing[query] = str(exc) if isinstance(exc, Caiu) else "resposta sem dados"
        sleep(1)
    for h in hits.values():
        row, why = ficha_pixabay(h)
        if row:
            rows.append(row)
        else:
            out[why] = out.get(why, 0) + 1
    return rows, out, missing, len(hits)


def ficha_pixabay(h: dict) -> tuple[dict | None, str]:
    if h.get("isAiGenerated") or h.get("is_ai_generated"):
        return None, "feito por IA"
    if h.get("type", "film") != "film":
        return None, "animação"
    files = [v for v in (h.get("videos") or {}).values() if v.get("url") and v.get("height")]
    if not files:
        return None, "sem dados"
    top = max(files, key=lambda v: v["height"])
    if why := medida(top["width"], top["height"], float(h.get("duration") or 0)):
        return None, why
    good = min((v for v in files if v["height"] >= 700), key=lambda v: abs(v["height"] - 1080))
    small = min(files, key=lambda v: abs(v["height"] - 400))
    return linha(f"pixabay:{h['id']}", str(h.get("tags") or ""), str(h.get("user") or ""), "Pixabay Content License", str(h.get("pageURL") or ""), good["url"], small["url"], top["width"], top["height"], float(h["duration"])), ""


def do_coverr(queries, get, sleep, key: str):
    """Opcional. Formato da resposta ainda não provado com chave de verdade. O plano grátis exige o crédito "Videos by Coverr"."""
    rows, out, missing, seen = [], {}, {}, set()
    ask = get if get is not get_json else lambda url: json.loads(urllib.request.urlopen(urllib.request.Request(url, headers=AGENT | {"Authorization": "Bearer " + key}), timeout=60).read(8_000_000))
    for query in [q for q in queries if lingua(q)[0] == "en" and ":" not in q][:3]:
        try:
            for h in tentar("https://api.coverr.co/videos?" + urllib.parse.urlencode({"query": query, "page_size": 25, "urls": "true", "filter": "is_premium:false,is_vertical:false,is_ai_generated:false"}), ask, sleep)["hits"]:
                if h["id"] in seen:
                    continue
                seen.add(h["id"])
                if h.get("is_premium") or h.get("is_ai_generated"):
                    out["pago ou feito por IA"] = out.get("pago ou feito por IA", 0) + 1
                    continue
                wide, tall, length = int(h.get("max_width") or 0), int(h.get("max_height") or 0), float(h.get("duration") or 0)
                if why := medida(wide, tall, length):
                    out[why] = out.get(why, 0) + 1
                    continue
                rows.append(linha(f"coverr:{h['id']}", str(h.get("title") or ""), "Videos by Coverr", "Coverr License", f"https://coverr.co/videos/{h.get('slug') or h['id']}", h["urls"]["mp4"], h["urls"].get("mp4_preview") or "", wide, tall, length, str(h.get("description") or "")))
        except (Caiu, KeyError, TypeError, ValueError) as exc:
            missing[query] = str(exc) if isinstance(exc, Caiu) else "resposta fora do formato esperado"
        sleep(1)
    return rows, out, missing, len(seen)


def juntar(queries: list[str], get=get_json, sleep=time.sleep, keys: dict | None = None, store: Path | None = None, only: tuple = ()) -> tuple[list[dict], dict]:
    """Pergunta a cada fonte. Devolve os vídeos e, por fonte, o que respondeu e o que faltou."""
    keys = {"pixabay": os.environ.get("PIXABAY_API_KEY", "").strip(), "coverr": os.environ.get("COVERR_API_KEY", "").strip()} if keys is None else keys
    rows, sources, photos = [], {}, set()
    for name, ask in {"commons": do_commons, "archive": do_archive, "pixabay": lambda *a: do_pixabay(*a, keys["pixabay"], store), "nasa": do_nasa, "coverr": lambda *a: do_coverr(*a, keys["coverr"])}.items():
        if only and name not in only:
            continue
        if name in ("pixabay", "coverr") and not keys.get(name):
            sources[name] = {"situacao": "sem chave", "lidos": None, "servem": None, "fora": {}, "faltou": {}}
            continue
        try:
            found, out, missing, read = ask(queries, get, sleep)
        except Exception as exc:  # noqa: BLE001 - defeito numa fonte não derruba as outras; só o tipo, porque a mensagem pode ter a chave
            found, out, missing, read = [], {}, {"tudo": type(exc).__name__}, 0
        failed = {q: gap for q, gap in missing.items() if not gap.startswith(("lid", "tamanho", "categoria vazia"))}
        fresh = []
        for row in found:
            if row["flickr"] and row["flickr"] in photos:
                out["repetido de outra fonte"] = out.get("repetido de outra fonte", 0) + 1
                continue
            photos.add(row["flickr"])
            fresh.append(row | {"fonte": name})
        state = "respondeu" if not failed else "respondeu em parte" if read else "CAIU"
        sources[name] = {"situacao": state, "lidos": None if state == "CAIU" else read, "servem": None if failed and not fresh else len(fresh), "fora": out, "faltou": missing}
        log(f"{NOMES[name]}: {state}, {sources[name]['lidos']} lidos, {sources[name]['servem']} servem")
        rows += fresh
    return rows, sources


def reabrir(pages: list[str], get=get_json, sleep=time.sleep, key: str | None = None) -> tuple[list[dict], dict]:
    """Páginas escolhidas, uma a uma. A licença é conferida de novo."""
    key = os.environ.get("PIXABAY_API_KEY", "").strip() if key is None else key
    rows, sources = [], {}
    for link in pages:
        name = next((n for n, host in {"commons": "commons.wikimedia.org/wiki/File:", "archive": "archive.org/details/", "pixabay": "pixabay.com/"}.items() if host in link), None)
        if not name:
            raise ValueError("página de fonte que não conheço")
        source = sources.setdefault(name, {"situacao": "respondeu", "lidos": 0, "servem": 0, "fora": {}, "faltou": {}})
        try:
            if name == "commons":
                found, gap = ler({"titles": "File:" + urllib.parse.unquote(link.split("/File:", 1)[1])}, get, sleep)
                if gap or not found:
                    raise Caiu(gap or "página não achada")
                page = next(iter(found.values()))
                short = float(((page.get("videoinfo") or [{}])[0]).get("duration") or 0)
                if 2 <= short < MINIMO:   # curta: aberta só para olhar; a duração de verdade é lida no arquivo
                    page["videoinfo"][0]["duration"] = MINIMO
                row, why = ficha(page)
            elif name == "archive":
                item = link.rstrip("/").rsplit("/", 1)[1]
                row, why = ficha_archive(item, tentar("https://archive.org/metadata/" + urllib.parse.quote(item), get, sleep))
            else:
                number = re.search(r"(\d+)/?$", link)[1]
                if not key:
                    raise Caiu("sem chave")
                hits = inteira(tentar("https://pixabay.com/api/videos/?" + urllib.parse.urlencode({"id": number, "key": key}), get, sleep), key)["hits"]
                row, why = ficha_pixabay(hits[0]) if hits else (None, "página não achada")
        except (Caiu, KeyError, TypeError) as exc:
            source["faltou"][link] = str(exc) if isinstance(exc, Caiu) else "resposta sem dados"
            source["situacao"] = "respondeu em parte"
            continue
        source["lidos"] += 1
        if row:
            source["servem"] += 1
            rows.append(row | {"fonte": name, "conferir": True})
        else:
            source["fora"][f"{link}: {why}"] = 1
        sleep(1)
    for source in sources.values():
        if not source["lidos"]:
            source |= {"situacao": "CAIU", "lidos": None, "servem": None}
    return rows, sources


def escolher(rows: list[dict], sample: int = 0) -> list[dict]:
    """Quais abrir. Na amostra, um de cada fonte por vez; senão, até o teto de cada fonte."""
    groups = {name: [r for r in rows if r["fonte"] == name][:TETO[name]] for name in NOMES}
    if not sample:
        return [r for group in groups.values() for r in group][:MAXIMO]
    turns = [group[k] for k in range(sample) for group in groups.values() if k < len(group)]
    return turns[:sample]


def ordenar(rows: list[dict], queries: list[str]) -> list[dict]:
    """Primeiro os que citam uma busca inteira no título, depois na descrição ou categoria, depois o resto."""
    words = re.compile("|".join(rf"\b{re.escape(q)}\b" for q in (lingua(q)[1] for q in queries) if ":" not in q) or "$^", re.I)
    hit = lambda text: bool(words.search(text.replace("_", " ")))
    return sorted(rows, key=lambda r: 0 if hit(r["titulo"]) else 1 if hit(r["descricao"] + " " + r["categorias"]) else 2)


# ---------------------------------------------------------------- quadros
def baixar(url: str, target: Path, sleep=time.sleep) -> str | None:
    """Um arquivo por vez. Devolve o problema, ou None quando deu certo."""
    url = urllib.parse.quote(url.replace("http://", "https://"), safe=":/~%?=&+,()'!*;@$")
    problem = ""
    for wait in (*ESPERAS[:4], None):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=AGENT), timeout=180) as reply, target.open("wb") as file:
                size = 0
                while block := reply.read(1 << 20):
                    size += len(block)
                    if size > GRANDE:
                        return "arquivo grande demais"
                    file.write(block)
            sleep(1)
            return None
        except urllib.error.HTTPError as exc:
            problem = f"HTTP {exc.code}"
            if exc.code not in (429, 500, 502, 503, 504):
                break
            after = str(exc.headers.get("Retry-After") or "")
            wait = max(wait, min(int(after), 300)) if wait and after.isdigit() else wait
        except OSError as exc:
            problem = type(exc).__name__
        if wait is not None:
            sleep(wait)
    return problem


def movimento(source: Path) -> list[float]:
    """Quanto a imagem muda a cada meio segundo, de 0 a 255. Corte aparece como pico; imagem parada, perto de zero."""
    import numpy as np
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(source), "-vf", "fps=2,scale=96:54,format=gray", "-f", "rawvideo", "-"], capture_output=True, timeout=900).stdout
    shots = np.frombuffer(raw[:len(raw) // 5184 * 5184], np.uint8).reshape(-1, 5184).astype("int16")
    return [round(float(v), 1) for v in np.abs(np.diff(shots, axis=0)).mean(axis=1)] if len(shots) > 1 else []


def grade(shots: list[tuple[str, Path]], target: Path, line: int, size: tuple[int, int], title: str = "") -> None:
    from PIL import Image, ImageDraw
    wide, tall, top = size[0], size[1], 18 if title else 0
    whole = Image.new("RGB", (wide * line, top + tall * -(-len(shots) // line)), "white")
    pen = ImageDraw.Draw(whole)
    if title:
        pen.text((4, 3), title.encode("ascii", "replace").decode(), fill="black")
    for k, (label, path) in enumerate(shots):
        x, y = k % line * wide, top + k // line * tall
        with Image.open(path) as image:
            image = image.convert("RGB")
            image.thumbnail(size)
            whole.paste(image, (x, y))
        pen.rectangle((x, y, x + 8 + 6 * len(label), y + 13), fill="black")
        pen.text((x + 3, y + 1), label, fill="yellow")
    whole.save(target, "JPEG", quality=85)


def olhar(row: dict, folder: Path, get=baixar, sleep=time.sleep) -> str | None:
    """Tira os quadros de um vídeo e apaga o arquivo. Devolve o problema, ou None."""
    name, work = f"{row['n']:03d}", folder / "trabalho"
    work.mkdir(exist_ok=True)
    light = work / f"{name}.video"
    try:
        if problem := get(row["leve"], light):
            return problem
        length = row["duracao"] = round((0 if row.get("conferir") else row["duracao"]) or cenas.duration(str(light)), 1)
        if length < (2 if row.get("conferir") else MINIMO):
            return "curto demais"
        wide, tall, _ = tamanho(str(light))
        if wide and wide < tall * 1.15:   # celular gravado em pé: a ficha diz deitado, o arquivo não
            return "em pé no arquivo"
        most = 60 if row.get("conferir") else 30
        count = max(6, most if row.get("conferir") else min(most, int(length)))
        shots = []
        for k in range(count):
            at, path = length * (k + .5) / count, work / f"{name}-{k:02d}.jpg"
            if cenas.frame(str(light), at, path, 320):
                shots.append((f"{at:.1f}s" if row.get("conferir") else f"{at:.0f}s", path))
        if len(shots) < 4:
            return "quadros não saíram"
        row["movimento"] = movimento(light)
        grade(shots, folder / "detalhe" / f"{name}.jpg", 6, (320, 180), f"{name} {length:.0f}s {row['titulo'][:150]}")
        grade([(name, shots[int(len(shots) * p)][1]) for p in (.1, .35, .6, .85)], work / f"{name}.tira.jpg", 4, (236, 133))
        good = light if row["arquivo"] == row["leve"] else row["arquivo"]
        row["nitido"] = cenas.frame(str(good), length * .5, folder / "nitido" / f"{name}.jpg", 960)
        if good is not light:
            sleep(1)
        return None
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        return type(exc).__name__
    finally:
        light.unlink(missing_ok=True)


def montar(queries: list[str], folder: Path, sample: int = 0, store: Path | None = None, only: tuple = ()) -> dict:
    began = time.monotonic()
    for sub in ("detalhe", "nitido", "trabalho"):
        (folder / sub).mkdir(parents=True, exist_ok=True)
    pages = [q[7:].strip() for q in queries if q.startswith("pagina:")]
    found, sources = reabrir(pages) if pages else juntar(queries, store=store, only=only)
    rows = found if pages else escolher(ordenar(found, queries), sample)
    log(len(found), "vídeos servem no papel;", len(rows), "vão para a folha")
    data = {"buscas": queries, "fontes": sources, "servem": len(found), "videos": rows}
    save = lambda: (folder / "filmagens.json").write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    save()
    for n, row in enumerate(rows, 1):
        row["n"] = n
        if problem := olhar(row, folder):
            row["problema"] = problem
        log(f"[{time.monotonic() - began:5.0f} s] {n}/{len(rows)} {row['titulo'][:70]}" + (f"; PROBLEMA: {problem}" if problem else ""))
        save()
    strips = [p for r in rows if (p := folder / "trabalho" / f"{r['n']:03d}.tira.jpg").is_file()]
    for page, at in enumerate(range(0, len(strips), 28), 1):
        grade([(p.name[:3], p) for p in strips[at:at + 28]], folder / f"folha-{page:02d}.jpg", 2, (950, 137))
    for path in (folder / "trabalho").glob("*"):
        path.unlink()
    (folder / "trabalho").rmdir()
    save()
    bad = [r for r in rows if r.get("problema")]
    unknown = lambda value: "não sei" if value is None else value
    fallen = [NOMES[n] for n, f in sources.items() if f["situacao"] not in ("respondeu", "sem chave")]
    text = ["# Folha de quadros", "", f"**{len(strips)} vídeos abertos, de {len(found)} que servem no papel, à espera de quem olhe.** Nenhuma IA decidiu nada aqui.", "",
            f"**Fontes que falharam:** {', '.join(fallen) or 'nenhuma'}.", "",
            "| Fonte | Situação | Resultados lidos | Servem no papel | Abertos na folha | Fora, e por quê |", "| --- | --- | --- | --- | --- | --- |",
            *[f"| {NOMES[n]} | {f['situacao']} | {unknown(f['lidos'])} | {unknown(f['servem'])} | {sum(r['fonte'] == n and not r.get('problema') for r in rows)} | {'; '.join(f'{k}: {v}' for k, v in f['fora'].items()) or '-'} |" for n, f in sources.items()], "",
            "- **O que faltou:** " + ("; ".join(f"{NOMES[n]}, {q}: {gap}" for n, f in sources.items() for q, gap in f["faltou"].items()) or "nada") + ".",
            "- **Vídeos que não abriram:** " + ("; ".join(f"{r['titulo'][:60]} ({r['problema']})" for r in bad) or "nenhum") + ".", "",
            "| Nº | Fonte | Vídeo | Segundos | Licença |", "| --- | --- | --- | --- | --- |",
            *[f"| {r['n']} | {NOMES[r['fonte']]} | [{r['titulo'][:80].replace('|', '/').replace('[', '(').replace(']', ')')}](<{r['pagina']}>) | {r['duracao']:.0f} | {r['licenca']} |" for r in rows if not r.get("problema")], ""]
    (folder / "folha.md").write_text("\n".join(text), encoding="utf-8")
    return data


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--saida", type=Path, required=True)
    parser.add_argument("--buscas", required=True, help="separadas por ponto e vírgula; pt: na frente das que estão em português")
    parser.add_argument("--amostra", type=int, default=0, help="conta tudo e abre só este número de vídeos")
    parser.add_argument("--guardar", type=Path, help="pasta das respostas do Pixabay, válidas por 24 horas")
    parser.add_argument("--fontes", default="", help="só estas, separadas por vírgula: " + ", ".join(NOMES))
    parser.add_argument("--confirm-network", action="store_true")
    args = parser.parse_args(argv)
    queries = list(dict.fromkeys(q.strip() for q in args.buscas.split(";") if q.strip()))
    only = tuple(f.strip() for f in args.fontes.split(",") if f.strip())
    if 0 < sum(q.startswith("pagina:") for q in queries) < len(queries):
        log("folha: páginas e buscas vão em rodadas separadas")
        return 2
    if not queries or not set(only) <= set(NOMES) or args.amostra < 0 or len(queries) > 80 or not args.confirm_network or args.saida.exists():
        log("folha: informe de 1 a 80 buscas, fontes que existem, --confirm-network e uma pasta nova")
        return 2
    args.saida.mkdir(parents=True)
    data = montar(queries, args.saida, args.amostra, args.guardar, only)
    down = [NOMES[n] for n, f in data["fontes"].items() if f["situacao"] == "CAIU"]
    log(len(data["videos"]), "vídeos na folha; caiu:", ", ".join(down) or "nenhuma")
    if not any(f["situacao"].startswith("respondeu") for f in data["fontes"].values()):
        log("folha: nenhuma fonte respondeu; isto não é zero filmagem")
        return 3
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
