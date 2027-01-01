"""Busca de cenas em acervos com acesso oficial para programas: Wikimedia Commons, NASA, iNaturalist e Openverse.

Só entra domínio público, CC0 e CC BY. Mixkit fica fora: os termos proíbem baixar por robô. O computador compara imagem e
descrição; depois um modelo com visão olha cada escolhida. Sem cena boa, a imagem é gerada e marcada como gerada.
"""
from __future__ import annotations

import base64
import hashlib
import html
import io
import json
import re
import subprocess
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

from . import corpo, firme, revisor
from .texto import AGENT, ask, get_json

W, H = 1920, 1080
REDESENHOS = 2   # vezes que um desenho com corpo defeituoso é refeito
THIRD_PARTY = re.compile(r"courtesy|copyright|©|getty|\bESA\b|\bJAXA\b|shutterstock|all rights reserved", re.I)
BAD_TITLE = re.compile(r"\b(diagram|chart|map|logo|schematic|poster|stamp|coat of arms|flag|icon|painting|drawing|engraving|illustration|screenshot|interview|briefing|"
                       r"press conference|podcast|lecture|this week|episode|trailer|live)\b", re.I)
STYLE = "photorealistic documentary film still, natural light, true-to-life colors, sharp detail, wide 16:9 framing, no text"


def fetch(url: str, limit: int = 60_000_000) -> bytes:
    url = urllib.parse.quote(url.replace("http://", "https://"), safe=":/~%?=&+,()'!*;@$")
    with urllib.request.urlopen(urllib.request.Request(url, headers=AGENT), timeout=180) as reply:
        data = reply.read(limit + 1)
    if len(data) > limit:
        raise ValueError("arquivo grande demais")
    return data


def licence(meta: dict) -> tuple[str, str] | None:
    """Traduz a licença do Commons. Devolve (situação, nome) ou None quando não serve para vídeo monetizado."""
    name = re.sub(r"<[^>]+>", "", str(meta.get("LicenseShortName", {}).get("value", ""))).strip()
    limits = str(meta.get("Restrictions", {}).get("value", "")).lower()
    low = name.lower()
    if any(x in limits for x in ("personality", "trademark", "insignia")) or re.search(r"\b(sa|nc|nd)\b|gfdl|fair use|non-?free", low):
        return None
    if low.startswith("cc0"):
        return "CC0", name
    if "public domain" in low or low.startswith("pd"):
        return "PUBLIC_DOMAIN", name
    if re.fullmatch(r"cc[ -]by[ -][\d.]+.*", low):
        return "CC_BY", name
    return None


def direitos(name: str) -> str | None:
    """A situação de uma licença já lida na fonte. Pixabay: uso comercial dentro de uma obra nova, sem crédito obrigatório; proibido distribuir o clipe solto."""
    if name.strip() == "Pixabay Content License":
        return "LICENSED"
    found = licence({"LicenseShortName": {"value": name.replace("Domínio público", "Public domain")}})
    return found[0] if found else None


def clean(text: object) -> str:
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", str(text or "")))).strip()


class Busy(RuntimeError):
    """O acervo não respondeu à busca. É diferente de não ter filmagem."""


WAITS = (10, 25, 45)     # segundos entre tentativas quando o Commons avisa que a busca está ocupada
patience = {"resta": 1500.0}   # teto de espera por execução
falhas: list[str] = []         # o que a busca não conseguiu ler: vai para a folha, para falha nunca parecer falta de filmagem


def commons_pages(search: str, prop: str, limit: int) -> list[dict]:
    url = "https://commons.wikimedia.org/w/api.php?action=query&format=json&generator=search&gsrnamespace=6&gsrlimit=%d&gsrsearch=%s&prop=%s" % (limit, urllib.parse.quote(search), prop)
    for wait in (*WAITS, None):
        data = get_json(url)
        if "error" not in data:
            pages = (data.get("query") or {}).get("pages") or {}
            return sorted(pages.values(), key=lambda p: p.get("index", 0))
        code = str(data["error"].get("code", ""))
        if wait is None or "busy" not in code or patience["resta"] < wait:
            break
        patience["resta"] -= wait
        time.sleep(wait)
    raise Busy(code)


def commons(query: str, kind: str, limit: int = 40) -> list[dict]:
    prop = "videoinfo&viprop=url|size|mime|extmetadata|derivatives&viurlwidth=960" if kind == "video" else "imageinfo&iiprop=url|size|mime|extmetadata&iiurlwidth=960"
    base = f"{query} filetype:{'video' if kind == 'video' else 'bitmap'}"
    pages, busy, gaps = [], None, []
    for right in ("unrestricted", "attribution"):
        try:
            pages += commons_pages(f"{base} haslicense:{right}", prop, limit // 2)
        except Busy as exc:
            busy = exc
            gaps.append(f"{query}, Wikimedia ({kind}, licença {right}): {exc}")
    if not pages and busy:
        raise busy   # quem chamou registra a busca inteira
    falhas.extend(gaps)
    return commons_rows(pages or commons_pages(base, prop, 50), kind)   # sem o filtro da busca, a regra de licença abaixo decide sozinha


def commons_rows(pages, kind: str) -> list[dict]:
    """Só o que tem licença livre, título de filmagem e resolução boa."""
    out = []
    for page in pages:
        info = (page.get("videoinfo" if kind == "video" else "imageinfo") or [{}])[0]
        rights, meta = licence(info.get("extmetadata") or {}), info.get("extmetadata") or {}
        title = page.get("title", "").removeprefix("File:")
        if not rights or BAD_TITLE.search(title) or info.get("width", 0) < 1280 or info.get("height", 0) < 700 or info.get("width", 0) < info.get("height", 1) * 1.15:
            continue
        row = {"id": "commons:" + title, "tipo": kind, "titulo": title, "autor": clean((meta.get("Artist") or {}).get("value"))[:160], "situacao": rights[0], "licenca": rights[1],
               "pagina": info.get("descriptionurl", ""), "descricao": clean((meta.get("ImageDescription") or {}).get("value"))[:400], "miniatura": info.get("thumburl", "")}
        if kind == "video":
            files = [d for d in info.get("derivatives", []) if d.get("height") and "video" in d.get("type", "")]
            fit = sorted((d for d in files if d["height"] >= 700), key=lambda d: (abs(d["height"] - 1080), d.get("bandwidth", 0)))
            low = sorted((d for d in files if d["height"] <= 480), key=lambda d: -d["height"])
            fit = fit or [{"src": info.get("url")}]   # 1280x720 só existe como original: o acervo não faz cópia do mesmo tamanho
            if not fit[0]["src"] or not 4 <= float(info.get("duration") or 0) <= 1500:
                continue
            row |= {"arquivo": fit[0]["src"], "leve": (low or fit)[0]["src"], "minima": next((d["src"] for d in reversed(low) if d["height"] >= 240), (low or fit)[0]["src"]), "duracao": float(info["duration"])}
        else:
            row |= {"arquivo": re.sub(r"/960px-", "/3840px-", info["thumburl"]) if info["width"] > 3840 else info["url"]}
        out.append(row)
    return out


def nasa(query: str, kind: str, limit: int = 10) -> list[dict]:
    out = []
    items = get_json(f"https://images-api.nasa.gov/search?media_type={kind}&page_size={limit}&q=" + urllib.parse.quote(query))["collection"]["items"]
    for item in items:
        data = item["data"][0]
        words = f"{data.get('title', '')} {data.get('description', '')} {data.get('photographer', '')} {data.get('secondary_creator', '')}"
        if THIRD_PARTY.search(words) or BAD_TITLE.search(data.get("title", "")):
            continue
        files = [i["href"].replace("http://", "https://") for i in get_json("https://images-api.nasa.gov/asset/" + urllib.parse.quote(data["nasa_id"]))["collection"]["items"]]
        pick = lambda *ends: next((f for e in ends for f in files if f.endswith(e)), None)
        full = pick("~large.mp4", "~medium.mp4", "~orig.mp4") if kind == "video" else pick("~large.jpg", "~orig.jpg")
        if not full:
            continue
        row = {"id": "nasa:" + data["nasa_id"], "tipo": kind, "titulo": clean(data.get("title")), "autor": clean(data.get("photographer") or data.get("secondary_creator") or "NASA")[:160],
               "situacao": "PUBLIC_DOMAIN", "licenca": "NASA media, sem copyright em regra", "pagina": "https://images.nasa.gov/details/" + urllib.parse.quote(data["nasa_id"]),
               "descricao": clean(data.get("description"))[:400], "arquivo": full, "miniatura": pick("~small.jpg", "~thumb.jpg", "~medium.jpg", "~large.jpg") or ""}
        if kind == "video":
            row["leve"] = pick("~mobile.mp4", "~small.mp4", "~preview.mp4") or full
        out.append(row)
    return out


def openverse(query: str, kind: str, limit: int = 20) -> list[dict]:
    """Fotos livres do Flickr, museus e outros acervos. Só imagem; o Commons já é buscado direto."""
    if kind != "image":
        return []
    url = f"https://api.openverse.org/v1/images/?page_size={limit}&license=cc0,pdm,by&aspect_ratio=wide&size=large&excluded_source=wikimedia&q=" + urllib.parse.quote(query)
    names = {"cc0": ("CC0", "CC0"), "pdm": ("PUBLIC_DOMAIN", "Public Domain Mark"), "by": ("CC_BY", "CC BY")}
    out = []
    for item in get_json(url).get("results", []):
        rights = names.get(item.get("license", ""))
        if not rights or BAD_TITLE.search(item.get("title") or "") or item.get("mature") or (item.get("filetype") or "jpg") not in ("jpg", "jpeg", "png"):
            continue
        out.append({"id": "openverse:" + item["id"], "tipo": "image", "titulo": clean(item.get("title"))[:160] or "sem título", "autor": clean(item.get("creator"))[:160], "situacao": rights[0],
                    "licenca": f"{rights[1]} {item.get('license_version') or ''}".strip(), "pagina": item.get("foreign_landing_url") or item["url"], "descricao": "", "arquivo": item["url"],
                    "miniatura": item.get("thumbnail") or item["url"]})
    return out


def inaturalist(query: str, kind: str, limit: int = 30) -> list[dict]:
    """Fotos de seres vivos, identificadas por especialistas. Só CC0 e CC BY. Nome que não é de bicho ou planta não traz nada."""
    if kind != "image" or len(query.split()) > 2:
        return []
    url = f"https://api.inaturalist.org/v1/observations?per_page={limit}&photo_license=cc0,cc-by&quality_grade=research&order_by=votes&taxon_name=" + urllib.parse.quote(query)
    out = []
    for item in get_json(url).get("results", []):
        for photo in item.get("photos", [])[:1]:
            size, rights = photo.get("original_dimensions") or {}, {"cc0": ("CC0", "CC0"), "cc-by": ("CC_BY", "CC BY 4.0")}.get(photo.get("license_code") or "")
            if not rights or size.get("width", 0) < 1280 or size.get("width", 0) < size.get("height", 1) * 1.15:
                continue
            name = (item.get("taxon") or {}).get("name", query)
            out.append({"id": f"inaturalist:{photo['id']}", "tipo": "image", "titulo": name, "autor": clean(photo.get("attribution"))[:160], "situacao": rights[0], "licenca": rights[1],
                        "pagina": item.get("uri") or f"https://www.inaturalist.org/photos/{photo['id']}", "descricao": name, "arquivo": photo["url"].replace("/square.", "/original."),
                        "miniatura": photo["url"].replace("/square.", "/medium.")})
    return out


def shorter(query: str, words: int = 1) -> str:
    """Busca de reserva: só a primeira palavra forte, que costuma ser o assunto."""
    common = {"common", "close", "young", "wide", "large", "small", "giant", "natural", "underwater", "macro", "aerial", "deep", "view"}
    return " ".join([w for w in query.split() if len(w) > 3 and w.lower() not in common][:words]) or query


def web(source: str) -> list[str]:
    """Identificação do Biblr para os acervos. Arquivo local não aceita essa opção do FFmpeg."""
    return ["-user_agent", AGENT["User-Agent"]] if source.startswith("http") else []


def duration(url: str) -> float:
    try:
        return float(subprocess.run(["ffprobe", "-v", "error", *web(url), "-show_entries", "format=duration", "-of", "csv=p=0", url],
                                    capture_output=True, text=True, timeout=90).stdout.strip() or 0)
    except (ValueError, subprocess.TimeoutExpired):
        return 0.0


def frame(source: str, at: float, target: Path, width: int = 448) -> bool:
    try:
        subprocess.run(["ffmpeg", "-v", "error", "-y", *web(source), "-ss", f"{at:.2f}", "-i", source, "-frames:v", "1", "-vf", f"scale={width}:-2", str(target)],
                       capture_output=True, timeout=120)
    except subprocess.TimeoutExpired:
        return False
    return target.is_file() and target.stat().st_size > 900


# ---------------------------------------------------------------- comparação de imagem e texto
class Eyes:
    """SigLIP 2 (Apache 2.0): diz quanto uma imagem combina com uma frase. Roda em processador comum."""

    NEGATIVE = ["text, title card, logo or caption on screen", "a person talking to the camera, interview, close-up face", "a diagram, map, chart or drawing", "a blurry, dark or blank picture"]

    def __init__(self) -> None:
        import torch
        from transformers import AutoModel, AutoProcessor
        name = "google/siglip2-base-patch16-224"
        self.torch, self.model, self.processor = torch, AutoModel.from_pretrained(name).eval(), AutoProcessor.from_pretrained(name)

    def _unit(self, x):
        x = getattr(x, "pooler_output", x)
        return x / x.norm(dim=-1, keepdim=True)

    def texts(self, lines: list[str]):
        with self.torch.no_grad():
            return self._unit(self.model.get_text_features(**self.processor(text=lines, padding="max_length", max_length=64, truncation=True, return_tensors="pt")))

    def images(self, files: list[Path]):
        from PIL import Image
        with self.torch.no_grad():
            return self._unit(self.model.get_image_features(**self.processor(images=[Image.open(f).convert("RGB") for f in files], return_tensors="pt")))


def gather(script: dict, folder: Path, each: int = 8, general: int = 20, kinds: tuple = ("video", "image"), skip: frozenset = frozenset()) -> list[dict]:
    """Junta candidatas de todas as buscas, com uma miniatura por imagem e oito quadros por vídeo."""
    wanted: dict[str, list[int]] = {str(q): [] for q in script.get("buscas_gerais", [])}
    for n, part in enumerate(script["trechos"]):
        for query in part["buscas"][:2]:
            wanted.setdefault(query, []).append(n)
    for query in list(wanted):
        if general and len(query.split()) > 1:
            wanted.setdefault(shorter(query), [])
    pool: dict[str, dict] = {}
    closed: set[str] = set()
    for query, parts in wanted.items():
        for source in (commons, nasa, inaturalist, openverse):
            for kind in kinds:
                if source.__name__ in closed:
                    falhas.append(f"{query}, {source.__name__} ({kind}): não perguntado, o acervo pediu para parar")
                    continue
                try:
                    found = source(query, kind)
                except urllib.error.HTTPError as exc:
                    if exc.code == 429:   # o acervo pediu para parar: respeita e segue com os outros
                        closed.add(source.__name__)
                    falhas.append(f"{query}, {source.__name__} ({kind}): HTTP {exc.code}")
                    print("busca falhou:", query, source.__name__, exc.code, flush=True)
                    continue
                except Exception as exc:  # noqa: BLE001 - uma busca com erro não derruba as outras
                    falhas.append(f"{query}, {source.__name__} ({kind}): {exc if isinstance(exc, Busy) else type(exc).__name__}")
                    print("busca falhou:", query, source.__name__, kind, repr(exc)[:120], flush=True)
                    continue
                for row in [r for r in found if r["id"] not in skip][:each if parts else general]:
                    pool.setdefault(row["id"], row | {"trechos": []})["trechos"].extend(parts)
        print(f"{query}: {len(pool)} no total", flush=True)
    pool = dict(sorted(pool.items(), key=lambda kv: kv[1]["tipo"] != "video")[:260])
    folder.mkdir(parents=True, exist_ok=True)
    rows, lost = [], 0
    for n, row in enumerate(pool.values()):
        shots = []
        if row["tipo"] == "video":
            length = row.get("duracao") or duration(row["leve"])
            if not 4 <= length <= 1500:
                continue
            row["duracao"] = length
            points = [length * (k + .5) / 8 for k in range(8)] if length > 12 else [length * .3, length * .6]
            for at in points:
                target = folder / f"c{n:04d}-{at:.1f}.jpg"
                if frame(row["leve"], at, target):
                    shots.append({"em": round(at, 2), "arquivo": target.name})
        elif row["miniatura"]:
            try:
                target = folder / f"c{n:04d}.jpg"
                target.write_bytes(fetch(row["miniatura"], 8_000_000))
                shots.append({"em": 0, "arquivo": target.name})
            except Exception as exc:  # noqa: BLE001
                print("miniatura perdida:", row["id"][:70], type(exc).__name__, flush=True)
        if shots:
            row["quadros"] = shots
            rows.append(row)
        else:
            lost += 1
    if lost:
        falhas.append(f"{lost} de {len(pool)} candidatas sem miniatura")
    print(len(rows), "candidatas,", sum(r["tipo"] == "video" for r in rows), "vídeos", flush=True)
    return rows


def photos(script: dict, folder: Path, enough: int = 14) -> list[dict]:
    """Busca curta, só de fotos: para cada imagem, para no primeiro acervo que trouxer o bastante. Serve à prévia, que tem pressa."""
    patience["resta"], pool = min(patience["resta"], 20.0), {}
    folder.mkdir(parents=True, exist_ok=True)
    for n, part in enumerate(script["trechos"]):
        mine = 0
        for query in part["buscas"][:2]:
            for source in (openverse, commons):
                if mine >= enough:
                    break
                try:
                    found = source(query, "image")
                except Exception as exc:  # noqa: BLE001 - uma busca com erro não derruba as outras
                    print("busca falhou:", query, source.__name__, repr(exc)[:120], flush=True)
                    continue
                for row in found[:enough]:
                    mine += row["id"] not in pool
                    pool.setdefault(row["id"], row | {"trechos": []})["trechos"].append(n)
                print(f"{query}, {source.__name__}: {mine} para a imagem {n + 1}", flush=True)
    rows = []
    for n, row in enumerate(pool.values()):
        try:
            (folder / f"p{n:03d}.jpg").write_bytes(fetch(row["miniatura"], 8_000_000))
        except Exception:  # noqa: BLE001 - miniatura fora do ar
            continue
        rows.append(row | {"quadros": [{"em": 0, "arquivo": f"p{n:03d}.jpg"}]})
    return rows


def rank(script: dict, rows: list[dict], folder: Path, eyes: Eyes | None = None, keep: int = 5, floor: float = .045) -> list[list[dict]]:
    """Para cada trecho, as melhores candidatas; nenhuma cena fica com dois trechos."""
    eyes = eyes or Eyes()
    wanted = eyes.texts([p["mostrar"] for p in script["trechos"]])
    against = eyes.texts(Eyes.NEGATIVE)
    scored: list[tuple[float, int, int, dict]] = []
    for r, row in enumerate(rows):
        try:
            seen = eyes.images([folder / q["arquivo"] for q in row["quadros"]])
        except Exception:  # noqa: BLE001 - miniatura quebrada
            continue
        match, poor = seen @ wanted.T, (seen @ against.T).max(dim=1).values
        for n in range(len(script["trechos"])):
            value = match[:, n] - .5 * poor.clamp(min=0)
            best = int(value.argmax())
            scored.append((float(value[best]) + (.035 if row["tipo"] == "video" else 0) + (.005 if n in row["trechos"] else 0), n, r, row["quadros"][best]))
    out: list[list[dict]] = [[] for _ in script["trechos"]]
    taken: set[int] = set()

    def give(table: list, limit: int) -> None:
        for value, n, r, at in table:
            if value < floor or r in taken or len(out[n]) >= limit:
                continue
            taken.add(r)
            out[n].append({k: v for k, v in rows[r].items() if k not in ("quadros", "trechos")} | {"semelhanca": round(value, 4), "em": at["em"], "quadro": at["arquivo"]})
    scored.sort(key=lambda s: s[:3], reverse=True)
    top = {n: max((s[0] for s in scored if s[1] == n), default=0) for n in range(len(out))}
    # vídeo de verdade vem antes de foto, desde que combine quase tanto quanto a melhor candidata
    give([s for s in scored if rows[s[2]]["tipo"] == "video" and s[0] >= max(.08, top[s[1]] * .7)], 2)
    give(scored, keep + 1)
    return out


# ---------------------------------------------------------------- escolha final
def picture(path: Path) -> str:
    from PIL import Image
    small = io.BytesIO()
    with Image.open(path) as image:
        image = image.convert("RGB")
        image.thumbnail((768, 768))
        image.save(small, "JPEG", quality=88)
    return "data:image/jpeg;base64," + base64.b64encode(small.getvalue()).decode("ascii")


def approve(part: dict, theme: str, image: Path) -> dict:
    answer = ask(f"This picture may illustrate one moment of a documentary about \"{theme}\". The narrator says (Portuguese): \"{part['fala']}\". Planned picture: \"{part['mostrar']}\".\n"
                 "Judge the picture itself. Answer JSON only: {\"shows\": \"what is really visible, one short sentence\", \"fit\": 0 to 10, how well it illustrates the planned picture or the spoken line, "
                 "\"beauty\": 0 to 10, as a full-screen shot in a cinema documentary: be strict, a blurry, washed-out, cluttered or amateur snapshot is at most 4, \"text\": true if letters, captions, logos or watermarks are visible, \"face\": true if a person, a hand or a recognizable face is prominent and the planned picture does not ask for people, "
                 "\"wrong_subject\": true if it shows a different animal, object or place than planned}", 0, [picture(image)])
    return answer if isinstance(answer, dict) else {}


def accepted(view: dict) -> bool:
    try:
        return not view.get("reprovada") and float(view["fit"]) >= 7 and float(view["beauty"]) >= 6 and not any(view.get(k) is True for k in ("text", "face", "wrong_subject"))
    except (KeyError, TypeError, ValueError):
        return False


def steady(clip: Path) -> float:
    """Segundo do primeiro corte dentro do trecho baixado; sem corte, a duração inteira."""
    log = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(clip), "-vf", "select='gt(scene,0.25)',showinfo", "-f", "null", "-"], capture_output=True, text=True).stderr
    cuts = [float(x) for x in re.findall(r"pts_time:([\d.]+)", log)]
    return min([c for c in cuts if c > .1], default=duration(str(clip)))


def cortar(image, box: list[float]):
    """Fica só com a parte da imagem dentro das barras pretas. `box` diz esquerda, topo, direita e base, de 0 a 1."""
    return image.crop((round(box[0] * image.width), round(box[1] * image.height), round(box[2] * image.width), round(box[3] * image.height)))


def download(row: dict, target: Path, need: float) -> Path | None:
    """Baixa só o pedaço usado do vídeo, ou a imagem em alta. Vídeo com corte antes do tempo é recusado."""
    if row["tipo"] == "image":
        target = target.with_suffix(".jpg")
        target.write_bytes(fetch(row["arquivo"]))
        from PIL import Image
        if row.get("corte"):
            with Image.open(target) as image:
                clean_image = cortar(image.convert("RGB"), row["corte"])
            clean_image.save(target, "JPEG", quality=95)
        with Image.open(target) as image:
            return target if image.width >= 1000 and image.height >= 560 else None
    target = target.with_suffix(".mp4")
    x0, y0, x1, y1 = row.get("corte") or (0, 0, 1, 1)
    inside = f"crop=iw*{x1 - x0:.4f}:ih*{y1 - y0:.4f}:iw*{x0:.4f}:ih*{y0:.4f}," if row.get("corte") else ""
    room = max(0.0, float(row["duracao"]) - need - .3)
    starts = [row["inicio"]] if "inicio" in row else [round(min(room, max(0.0, row["em"] + shift)), 2) for shift in (-need / 2, -.2, -need)]   # segundo escolhido a olho não anda
    for start in dict.fromkeys(starts):
        subprocess.run(["ffmpeg", "-v", "error", "-y", *web(row["arquivo"]), "-ss", f"{start:.2f}", "-i", row["arquivo"], "-t", f"{need + .2:.2f}", "-an", "-vf",
                        f"{inside}scale={W}:{H}:force_original_aspect_ratio=increase:flags=lanczos,crop={W}:{H},fps=30", "-c:v", "libx264", "-preset", "veryfast", "-crf", "15", str(target)],
                       capture_output=True, timeout=600)
        if target.is_file() and target.stat().st_size > 20_000 and steady(target) >= need - .4:
            row["usado"] = [start, round(start + need, 2)]
            return target
    target.unlink(missing_ok=True)
    return None


def value(row: dict, view: dict) -> float:
    """Beleza pesa mais que encaixe, porque só chega aqui o que já combina. Vídeo real vale mais que foto."""
    return float(view["beauty"]) + .7 * float(view["fit"]) + (2 if row["tipo"] == "video" else 0)


def pick(script: dict, options: list[list[dict]], n: int, folder: Path, need: float, good=accepted) -> dict:
    """Olha as candidatas do trecho e fica com a melhor das que passam por `good`. Para antes se achar uma excelente."""
    part, seen, best, wanted = script["trechos"][n], [], None, revisor.assunto(script)
    folder.mkdir(parents=True, exist_ok=True)
    if options[n] and options[n][0].get("gerada") and options[n][0].get("aprovada"):   # o desenho que o Founder viu na folha é o que vai para o vídeo
        row = options[n][0]
        data, final = (folder.parent / row["arquivo"]).read_bytes(), folder / f"trecho-{n:02d}.png"
        if hashlib.sha256(data).hexdigest() != row["sha256"]:
            raise ValueError(f"o desenho da cena {n + 1} mudou depois da folha")
        final.write_bytes(data)
        return {**row["gerada"], "trecho": n, "arquivo": final.name, "sha256": row["sha256"], "aprovada": True, "olhadas": [{"id": row["id"], "aceita": True, "por": "Founder, no storyboard"}]}
    for k, row in enumerate(options[n]):
        file, name = None, f"trecho {n + 1} {{}} {row['id'][:70]}"
        if wrong := revisor.conferir_cena(wanted, row):   # nem baixa: o próprio arquivo diz que é outro animal
            seen.append({"id": row["id"], "recusa": wrong})
            print(name.format("recusa"), wrong, flush=True)
            continue
        try:
            file = download(row, folder / f"t{n:02d}-{k}", need)
            if not file:
                raise ValueError("corte no meio ou arquivo pequeno")
            if row.get("aprovada") or row.get("olhada_por"):   # alguém já olhou e escolheu esta cena: a IA não troca
                if row["tipo"] == "video":
                    row["firmeza"] = firme.estabilizar(file)
                    if row["firmeza"]["depois"] > firme.MAX_TREMIDO:
                        raise ValueError(f"tremida demais: {row['firmeza']['depois']}")
                best = (0, row, file)
                seen.append({"id": row["id"], "aceita": True, "por": "Founder, no storyboard" if row.get("aprovada") else row["olhada_por"]})
                break
            still = folder / f"t{n:02d}-{k}-olho.jpg"
            if row["tipo"] == "video" and not frame(str(file), need / 2, still, 896):
                raise ValueError("sem quadro")
            shown = still if row["tipo"] == "video" else file
            view, blind = approve(part, script["tema"], shown), None
            if good(view) and wanted:
                blind = revisor.olhar_cego(shown, ask, picture)
                if wrong := revisor.conferir_cena(wanted, row, view, blind):
                    view["wrong_subject"], view["revisor"] = True, wrong
            if good(view) and row["tipo"] == "video":
                row["firmeza"] = firme.estabilizar(file)
                if row["firmeza"]["depois"] > firme.MAX_TREMIDO:
                    raise ValueError(f"tremida demais: {row['firmeza']['depois']}")
            still.unlink(missing_ok=True)
        except Exception as exc:  # noqa: BLE001 - candidata ruim não para o vídeo
            seen.append({"id": row["id"], "recusa": f"{type(exc).__name__}: {exc}"[:160]})
            print(name.format("recusa"), seen[-1]["recusa"], flush=True)
            if file:
                file.unlink(missing_ok=True)
            continue
        ok = good(view)
        print(name.format("serve" if ok else "recusa"), view, flush=True)
        seen.append({"id": row["id"], "visto": view, "cego": blind, "aceita": ok})
        if ok and (best is None or value(row, view) > best[0]):
            if best:
                best[2].unlink(missing_ok=True)
            best = (value(row, view), row, file)
        else:
            file.unlink(missing_ok=True)
        if best and best[0] >= 16.5:
            break
    if not best:
        return {"trecho": n, "origem": "gerar", "olhadas": seen}
    _, row, file = best
    final = folder / f"trecho-{n:02d}{file.suffix}"
    file.replace(final)
    print(f"trecho {n + 1} ESCOLHIDA {row['id'][:70]} ({row['tipo']})", flush=True)
    return {**row, "baixado_de": row["arquivo"], "trecho": n, "origem": "acervo", "arquivo": final.name, "sha256": hashlib.sha256(final.read_bytes()).hexdigest(), "olhadas": seen}


def draw(script: dict, n: int, folder: Path, server: str = "http://127.0.0.1:7860", tries: int = 2, body=corpo.conferir) -> dict:
    """Sem cena real, desenha com o FLUX.2 klein local do Estúdio. Fica marcada como gerada.

    Desenho com corpo defeituoso é refeito, no máximo duas vezes. Desenho só feio continua com uma segunda chance, como antes.
    """
    part, target, views, kept = script["trechos"][n], folder / f"trecho-{n:02d}.png", [], None
    prompt = f"{part['mostrar']}. {STYLE}"
    for seed in range(1 + REDESENHOS):
        request = {"prompt": prompt, "steps": 4, "width": 1152, "height": 640, "cfg_scale": 1, "seed": 11 + n * 10 + seed}
        request = urllib.request.Request(server + "/sdapi/v1/txt2img", json.dumps(request).encode(), {"Content-Type": "application/json"})
        with urllib.request.urlopen(request, timeout=2400) as reply:
            data = base64.b64decode(json.loads(reply.read())["images"][0].split(",")[-1])
        target.write_bytes(data)
        view, checked = approve(part, script["tema"], target), body(target)
        views.append(view | {"corpo": {k: checked[k] for k in ("situacao", "motivos")}})
        print(f"trecho {n + 1} gerada {view} corpo: {checked['situacao']} {checked['motivos']}", flush=True)
        sound = checked["situacao"] != corpo.DEFEITO
        if sound or kept is None or not kept[3]:   # um desenho inteiro nunca é trocado por um defeituoso
            kept = (data, view, checked, sound)
        if sound and (accepted(view) or sum(v["corpo"]["situacao"] != corpo.DEFEITO for v in views) >= tries):
            break
    data, view, checked, sound = kept
    target.write_bytes(data)
    return {"trecho": n, "origem": "gerada", "tipo": "image", "arquivo": target.name, "sha256": hashlib.sha256(data).hexdigest(), "situacao": "GENERATED",
            "licenca": "imagem gerada; FLUX.2 klein 4B, Apache-2.0", "modelo": "FLUX.2-klein-4B Q4_0", "aprovada": sound and accepted(view), "vistas": [*views, view], "corpo": checked}


def reservas(script: dict, options: list[list[dict]], n: int, kind: str) -> tuple[dict, list[dict]]:
    """Filmagem ou foto real do mesmo bicho que sobrou das outras cenas. Cada cena olha uma parte da lista, para duas não escolherem a mesma."""
    wanted = revisor.bichos(kind) & revisor.assunto(script)
    chosen, rows = {o[0]["id"] for o in options if o and (o[0].get("aprovada") or len(o) == 1)}, {}
    for row in (r for o in options for r in o):
        if wanted and not row.get("gerada") and row["id"] not in chosen and revisor.bichos(f"{row.get('titulo')} . {row.get('descricao')}") & wanted:
            rows.setdefault(row["id"], {k: v for k, v in row.items() if k != "aprovada"})
    found = sorted(rows.values(), key=lambda r: r["tipo"] != "video")
    part = script["trechos"][n] | {"mostrar": f"A real {kind}, whole animal, in any natural pose", "fala": f"(qualquer fala)"}
    return part, found[n % len(options)::len(options)][:5]


def cobrir(script: dict, options: list[list[dict]], n: int, folder: Path, need: float, drawn: dict) -> dict:
    """O desenho continuou com defeito: usa cena real do acervo. Sem nenhuma, devolve o desenho, e a montagem para até o Founder decidir."""
    if not corpo.defeito(drawn):
        return drawn
    part, rows = reservas(script, options, n, str((drawn["corpo"]["olhares"] or [{}])[0].get("kind") or ""))
    parts = [part if k == n else p for k, p in enumerate(script["trechos"])]
    real = pick({**script, "trechos": parts}, [rows if k == n else [] for k in range(len(options))], n, folder, need) if rows else {"origem": "gerar"}
    if real["origem"] == "gerar":
        return drawn
    if drawn["arquivo"] != real["arquivo"]:
        (folder / drawn["arquivo"]).unlink(missing_ok=True)
    return real | {"no_lugar_do_desenho": corpo.defeito(drawn)}
