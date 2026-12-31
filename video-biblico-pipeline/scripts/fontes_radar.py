"""Adaptadores do radar. Recebem um termo humano, devolvem candidatos, sem decidir o conteúdo."""
import hashlib
import json
import re
import time
import urllib.error
import urllib.parse
import urllib.request

from vbp.motor import cenas
from vbp.motor.texto import AGENT, get_json

PIX = "https://pixabay.com/service/terms/"
COVER = "https://coverr.co/license"
ARCHIVE = "https://archive.org/"
DIA = 24 * 3600


def hd(w, h):
    return w >= 1280 and h >= 720 and w > h


def motivo(exc):
    # Nunca usar str(exc), URLs, cabeçalhos ou corpo de resposta.
    if isinstance(exc, urllib.error.HTTPError):
        return f"HTTP {exc.code}"
    return type(exc).__name__


class SemRedirecionar(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


def privado(url, headers):
    req = urllib.request.Request(url, headers={**AGENT, **headers})
    with urllib.request.build_opener(SemRedirecionar()).open(req, timeout=25) as response:
        return json.loads(response.read(4_000_000))


def resposta(url, params, key, cache=None, *, get=privado):
    """A chave só entra no pedido em memória. Nunca cachear erros ou credenciais refletidas."""
    query = url + "?" + urllib.parse.urlencode(params)
    cached = False
    if cache is not None:
        cache.mkdir(mode=0o700, parents=True, exist_ok=True)
        path = cache / (hashlib.sha256(query.encode()).hexdigest() + ".json")
        for old in cache.glob("*.json"):
            if not 0 <= time.time() - old.stat().st_mtime < DIA:
                old.unlink(missing_ok=True)
        cached = path.is_file()
        if cached:
            data = json.loads(path.read_text(encoding="utf-8"))
        else:
            data = get(query + "&" + urllib.parse.urlencode({"key": key}), {})
    else:
        data = get(query, {"x-api-key": key})
    raw = json.dumps(data, ensure_ascii=False)
    if key in urllib.parse.unquote_plus(raw) or key in raw or not isinstance(data.get("hits"), list):
        raise ValueError
    if data.get("error") or not isinstance(data.get("total"), int) or (data["total"] and not data["hits"]):
        raise ValueError
    if cache is not None and not cached:
        tmp = path.with_suffix(".tmp")
        tmp.write_text(raw, encoding="utf-8")
        tmp.replace(path)
    return data


def candidato(uid, title, author, page, rights, url, size="", duration=0, preview=None):
    if not author or not page or not url:
        raise ValueError
    return dict(id=uid, titulo=cenas.clean(title)[:160], autor=cenas.clean(author)[:200], pagina=page,
                licenca=rights, arquivo=url, leve=preview or url, tamanho=size,
                duracao=duration, descricao="", categorias="")


def pixabay(term, lang, key, cache, *, get=privado):
    params = dict(q=term, lang=lang, video_type="film", safesearch="true", min_width=1280, min_height=720, per_page=40)
    data = resposta("https://pixabay.com/api/videos/", params, key, cache, get=get)
    for item in data["hits"]:
        if item["type"] != "film" or item.get("is_ai_generated") or item.get("isAI"):
            continue
        streams = [s for s in item["videos"].values() if s.get("url") and s.get("size", 1)]
        good = [s for s in streams if hd(s["width"], s["height"])]
        if not good:
            continue
        best = min(good, key=lambda s: s["width"])
        low = min(streams, key=lambda s: s["width"])
        uid = int(item["id"])
        yield candidato(f"pixabay:{uid}", item["tags"], item["user"], f"https://pixabay.com/videos/id-{uid}/",
                        "Pixabay Content License · " + PIX, best["url"], f"{best['width']}x{best['height']}",
                        item["duration"], low["url"])


def coverr(term, key, *, get=privado):
    params = dict(query=term, urls="true", page_size=20, filter="is_premium:false,is_vertical:false,is_ai_generated:false")
    for item in resposta("https://api.coverr.co/videos", params, key, get=get)["hits"]:
        # O filtro da API é obrigatório. A resposta documentada pode omitir esses dois campos.
        if item.get("is_premium", False) is not False or item.get("is_ai_generated", False) is not False:
            continue
        w, h = item["max_width"], item["max_height"]
        if hd(w, h):
            uid = urllib.parse.quote(item["id"], safe="")
            yield candidato(f"coverr:{uid}", item["title"], item.get("author") or "Coverr",
                            f"https://coverr.co/videos/{uid}", "Videos by Coverr (https://coverr.co) · " + COVER,
                            item["urls"]["mp4_download"], f"{w}x{h}", item["duration"])


def flickr_item(uid, get=get_json):
    if not re.fullmatch(r"Flickr-[A-Za-z0-9_.-]+", uid):
        return None
    info = get(ARCHIVE + "metadata/" + uid)
    meta = info["metadata"]
    if meta["identifier"] != uid or meta["mediatype"] != "movies" or info.get("is_dark"):
        return None
    # Só vale a licença na ficha individual, mesmo quando a busca diz outra coisa.
    rights = str(meta.get("licenseurl", "")).strip()
    if not re.fullmatch(r"https?://creativecommons\.org/(?:licenses/by/(?:1\.0|2\.0|2\.5|3\.0|4\.0)|publicdomain/(?:zero|mark)/1\.0)/?", rights):
        return None
    if re.search(r"all rights reserved|non[- ]?commercial|\b(?:nc|nd|sa)\b", str(meta.get("rights", "")), re.I):
        return None
    author = meta.get("creator")
    if isinstance(author, list):
        author = ", ".join(author)
    if not author:
        return None
    files = [f for f in info["files"] if not f.get("private") and f["name"].lower().endswith((".mp4", ".mov", ".webm", ".m4v", ".ogv", ".avi"))
             and "/" not in f["name"] and not f["name"].startswith("__ia_thumb")]
    if not files:
        return None
    file = max(files, key=lambda f: (f.get("source") == "original", int(f.get("size") or 0)))
    return candidato("archive:" + uid, meta["title"], author, ARCHIVE + "details/" + uid, rights,
                     ARCHIVE + f"download/{uid}/" + urllib.parse.quote(file["name"], safe=""))


def archive(terms, gaps, get=get_json):
    words = " OR ".join('"' + re.sub(r'["\\]', " ", t) + '"' for t in terms)
    licenses = "(licenseurl:http*by?2.0* OR licenseurl:http*by?3.0* OR licenseurl:http*by?4.0* OR licenseurl:http*publicdomain*)"
    params = {"q": f"identifier:Flickr-* AND mediatype:movies AND title:({words}) AND {licenses}", "fl[]": "identifier",
              "rows": 30, "output": "json"}
    result = get(ARCHIVE + "advancedsearch.php?" + urllib.parse.urlencode(params))["response"]
    if result["numFound"] > len(result["docs"]):
        gaps.append("busca truncada no Archive")
    rejected = 0
    for doc in result["docs"]:
        try:
            if row := flickr_item(doc["identifier"], get):
                yield row
            else:
                rejected += 1
        except Exception as exc:
            gaps.append("ficha individual · " + motivo(exc))
    print("Internet Archive · fichas:", len(result["docs"]), "recusadas:", rejected, flush=True)


def nasa(terms, gaps):
    for term in terms:
        try:
            for row in cenas.nasa(term, "video", 12):
                yield row | {"duracao": 0, "tamanho": "", "categorias": ""}
        except Exception as exc:
            gaps.append(motivo(exc))
