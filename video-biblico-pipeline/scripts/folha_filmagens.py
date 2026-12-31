#!/usr/bin/env python3
"""Folha de quadros de um assunto, para alguém olhar e decidir. Sem IA: só busca, filtra a licença e monta as imagens.

    python scripts/folha_filmagens.py --saida PASTA --buscas "owl head turning; Bubo bubo" --confirm-network

Wikimedia, NASA, Pixabay, Internet Archive (Flickr) e Coverr opcional.
Sai: folha-NN.jpg, detalhe/NNN.jpg, filmagens.json e folha.md. Sem vídeo.
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
from concurrent.futures import ThreadPoolExecutor, as_completed
from itertools import zip_longest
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
from scripts import fontes_radar as fontes  # noqa: E402
from vbp.motor import cenas  # noqa: E402
from vbp.motor.texto import AGENT, get_json  # noqa: E402

API = "https://commons.wikimedia.org/w/api.php?"
ESPERAS = (5,)     # segundos, quando o acervo diz que está ocupado
POR_BUSCA = 100
LONGO = 1500.0        # segundos de duração
GRANDE = 120_000_000               # maior arquivo baixado para tirar quadros
log = lambda *a: print(*a, file=sys.stderr, flush=True)


# ---------------------------------------------------------------- busca
def pedir(params: dict, get=get_json, sleep=time.sleep) -> dict:
    """Um pedido ao Commons. Ocupado, limite ou resposta pela metade: espera e tenta de novo; se continuar, erro."""
    problem = ""
    for wait in (*ESPERAS, None):
        try:
            data = get(API + urllib.parse.urlencode(params))
            notes = json.dumps(data.get("warnings") or {}).lower()
            if "error" not in data and ("query" in data or "batchcomplete" in data) and "partial" not in notes and "timed out" not in notes:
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
    """Busca paginada até o limite declarado. Devolve o que veio e, se faltou algo, o quê."""
    base = {"action": "query", "format": "json", "generator": "search", "gsrnamespace": 6, "gsrlimit": 25, "gsrsearch": f"{query} filetype:video",
            "prop": "videoinfo", "viprop": "url|size|mime|extmetadata|derivatives|sha1", "viurlwidth": 640, "vilimit": 50}
    pages, more = {}, {}
    cursors = set()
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
        cursor = json.dumps(more, sort_keys=True)
        if cursor in cursors:
            return pages, "paginação repetida"
        cursors.add(cursor)
        if len(pages) >= POR_BUSCA and "vicontinue" not in more:
            return pages, f"lidos só os {len(pages)} primeiros"
        sleep(1)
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
    if wide < 1280 or tall < 720:
        return None, "menor que 1280x720"
    if wide <= tall:
        return None, "em pé"
    if length > LONGO:
        return None, "mais de 25 min"
    files = [d for d in info.get("derivatives", []) if d.get("height") and d.get("src") and "video" in d.get("type", "")]
    good = sorted((d for d in files if d["height"] >= 720 and d.get("width", wide) >= 1280), key=lambda d: (abs(d["height"] - 1080), d.get("bandwidth", 0)))
    low = sorted((d for d in files if 340 <= d["height"] <= 480), key=lambda d: d["height"]) or sorted((d for d in files if d["height"] < 720), key=lambda d: -d["height"])
    clean = lambda key: cenas.clean((meta.get(key) or {}).get("value"))
    return {"id": "commons:" + title, "titulo": title, "autor": clean("Artist")[:160], "licenca": rights[1], "pagina": info.get("descriptionurl", ""), "descricao": clean("ImageDescription")[:400],
            "categorias": clean("Categories")[:300], "duracao": round(length, 1), "tamanho": f"{wide}x{tall}", "sha1": info.get("sha1"), "arquivo": good[0]["src"] if good else info["url"],
            "leve": (low or good or [{"src": info["url"]}])[0]["src"], "so_original": not good, "titulo_barrado_no_motor": bool(cenas.BAD_TITLE.search(title))}, ""


def commons(queries, gaps, get=get_json, sleep=time.sleep):
    """Une as páginas por ID, sem descartar respostas anteriores quando uma busca falha."""
    pages = {}
    for query in queries:
        found, gap = procurar(query, get, sleep)
        for key, page in found.items():
            if page.get("videoinfo") or key not in pages:
                pages[key] = page
        if gap:
            gaps.append(gap)
        sleep(1)
    for page in pages.values():
        try:
            row, _ = ficha(page)
            if row:
                yield row
        except (ValueError, TypeError, KeyError) as exc:
            gaps.append("ficha individual · " + fontes.motivo(exc))


def coletar(source, request):
    rows, gaps, seen = [], [], set()
    try:
        for row in request(gaps):
            uid = row.get("sha1") or row["id"]
            if uid not in seen and row["autor"] and row["pagina"]:
                rows.append(row | {"fonte": source})
                seen.add(uid)
    except Exception as exc:
        gaps.append(fontes.motivo(exc))
    status = "parcial" if gaps and rows else "falhou" if gaps else "ok"
    return rows, {"estado": status, "achadas": len(rows) if rows or not gaps else None, "avisos": gaps}


def juntar(queries, lang, cache, coverr=False, somente=None):
    """Uma busca no Pixabay por tema, sem paginação, mesmo quando há sinônimos."""
    pix = os.environ.pop("PIXABAY_API_KEY", "").strip()
    cov = os.environ.pop("COVERR_API_KEY", "").strip()
    sources = {
        "Wikimedia": lambda g: commons(queries, g),
        "NASA": lambda g: fontes.nasa(queries[:2], g),
        "Internet Archive": lambda g: fontes.archive(queries, g),
    }
    status = {}
    if pix:
        sources["Pixabay"] = lambda g: fontes.pixabay(queries[0], lang, pix, cache)
    else:
        status["Pixabay"] = {"estado": "sem chave", "achadas": None}
    if coverr and cov:
        sources["Coverr"] = lambda g: fontes.coverr(queries[0], cov)
    else:
        status["Coverr"] = {"estado": "sem chave" if coverr else "desligado", "achadas": None}
    if somente:
        sources = {k: v for k, v in sources.items() if k == somente}
        status = {k: v for k, v in status.items() if k == somente}
    for name, info in status.items():
        log(name, info["estado"])
    rows = []
    with ThreadPoolExecutor(max_workers=5) as pool:
        jobs = {pool.submit(coletar, name, request): name for name, request in sources.items()}
        for future in as_completed(jobs):
            source = jobs[future]
            found, status[source] = future.result()
            rows.extend(found)
            log(source, status[source])
    return rows, status


def amostra(rows, queries, limit):
    """Intercala fontes. O limite do Pixabay conta tentativas, incluindo prévias que falham."""
    groups = []
    for name, cap in (("Pixabay", 10), ("Wikimedia", 20), ("Internet Archive", 6), ("NASA", 3), ("Coverr", 3)):
        group = ordenar([r for r in rows if r["fonte"] == name], queries)
        groups.append(group[:cap])
    return [r for batch in zip_longest(*groups) for r in batch if r][:limit]


def ordenar(rows: list[dict], queries: list[str]) -> list[dict]:
    """Primeiro os que citam uma busca inteira no título, depois na descrição ou categoria, depois o resto."""
    words = re.compile("|".join(rf"\b{re.escape(q)}\b" for q in queries if ":" not in q) or "$^", re.I)
    hit = lambda text: bool(words.search(text.replace("_", " ")))
    return sorted(rows, key=lambda r: 0 if hit(r["titulo"]) else 1 if hit(r["descricao"] + " " + r["categorias"]) else 2)


# ---------------------------------------------------------------- quadros
def baixar(url: str, target: Path, sleep=time.sleep) -> str | None:
    """Um arquivo por vez. Devolve o problema, ou None quando deu certo."""
    url = urllib.parse.quote(url.replace("http://", "https://"), safe=":/~%?=&+,()'!*;@$")
    problem = ""
    for wait in (*ESPERAS, None):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=AGENT), timeout=30) as reply, target.open("wb") as file:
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
            wait = max(wait, min(int(after), 20)) if wait and after.isdigit() else wait
        except (OSError, ValueError) as exc:
            problem = type(exc).__name__
        if wait is not None:
            sleep(wait)
    return problem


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
        if not label:
            continue
        pen.rectangle((x, y, x + 8 + 6 * len(label), y + 13), fill="black")
        pen.text((x + 3, y + 1), label, fill="yellow")
    whole.save(target, "JPEG", quality=85)


def medir(path):
    cmd = ["ffprobe", "-v", "error", "-protocol_whitelist", "file,pipe", "-select_streams", "v:0",
           "-show_entries", "stream=width,height:stream_side_data=rotation:format=duration", "-of", "json", str(path)]
    data = json.loads(subprocess.run(cmd, capture_output=True, check=True, timeout=25).stdout)
    video = data["streams"][0]
    w, h = video["width"], video["height"]
    if any(int(s.get("rotation", 0)) % 180 for s in video.get("side_data_list", [])):
        w, h = h, w
    return w, h, float(data["format"]["duration"])


def olhar(row, folder, get=baixar):
    """Somente quadros locais. No Pixabay usamos a menor prévia e a resolução HD da API."""
    name, work = f"{row['n']:03d}", folder / "trabalho"
    light = work / f"{name}.video"
    try:
        preview = row["fonte"] == "Pixabay"
        url = row["leve"] if preview else row["arquivo"]
        host = urllib.parse.urlsplit(url).hostname or ""
        if urllib.parse.urlsplit(url).scheme not in ("http", "https"):
            return "protocolo inesperado"
        if not any(host == d or host.endswith("." + d) for d in ("wikimedia.org", "nasa.gov", "archive.org", "pixabay.com", "coverr.co")):
            return "endereço de mídia inesperado"
        if problem := get(url, light):
            return problem
        w, h, length = medir(light)
        row["duracao"] = round(length, 2)
        row["medida"] = "API (prévia)" if preview else "ffprobe"
        if not preview:
            row["tamanho"] = f"{w}x{h}"
        if w <= h or not fontes.hd(*map(int, row["tamanho"].split("x"))):
            return "fora do corte horizontal HD"
        if not 0 < length <= LONGO:
            return "duração fora do limite"
        count = max(8, min(24, int(length * 2)))
        shots = []
        for k in range(count):
            at, path = length * (k + .5) / count, work / f"{name}-{k:02d}.jpg"
            if cenas.frame(str(light), at, path, 320):
                shots.append((f"{at:.1f}s", path))
        if len(shots) < 4:
            return "quadros não saíram"
        title = f"{name}   {row['fonte']}   {row['tamanho']}   {row['titulo'][:115]}"
        grade(shots, folder / "detalhe" / f"{name}.jpg", 6, (320, 180), title)
        grade([(name, shots[int(len(shots) * p)][1]) for p in (.05, .32, .62, .94)], work / f"{name}.tira.jpg", 4, (236, 133), title)
    except Exception as exc:
        return fontes.motivo(exc)
    finally:
        light.unlink(missing_ok=True)


def montar(queries, folder, lang, cache, limit, coverr, seen=(), somente=None):
    (folder / "detalhe").mkdir(parents=True)
    work = folder / "trabalho"
    work.mkdir()
    rows, status = juntar(queries, lang, cache, coverr, somente)
    sample = amostra([r for r in rows if r["id"] not in seen], queries, limit)
    strips = []
    for n, row in enumerate(sample, 1):
        row["n"] = n
        problem = olhar(row, folder)
        if problem:
            row["problema"] = problem
            if problem != "fora do corte horizontal HD":
                status[row["fonte"]].setdefault("falhas_de_leitura", []).append(n)
        else:
            strips.append(("", work / f"{n:03d}.tira.jpg"))
        log(n, row["fonte"], problem or "quadros prontos")
    for page, at in enumerate(range(0, len(strips), 14), 1):
        grade(strips[at:at + 14], folder / f"folha-{page:02d}.jpg", 1, (950, 156))
    shutil.rmtree(work)

    # Só dados de crédito e conferência. URLs de entrega e tokens nunca vão para a folha.
    fields = {"n", "fonte", "id", "titulo", "autor", "pagina", "licenca", "duracao", "tamanho", "medida", "problema"}
    for name, entry in status.items():
        selected = [r for r in sample if r["fonte"] == name]
        entry["tentadas"] = len(selected)
        opened = sum("problema" not in r for r in selected)
        entry["folha"] = opened or None
    data = {"buscas": queries, "fontes": status, "ids": [r["id"] for r in rows], "videos": [{k: v for k, v in r.items() if k in fields} for r in sample]}
    (folder / "filmagens.json").write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    summary = f"{len(strips)} sequências para revisão visual." if strips else "Sem quadros para conferir. Consulte o estado das fontes."
    lines = ["# Folha de quadros", "", summary, ""]
    for name, entry in sorted(status.items()):
        count = entry["achadas"]
        value = "sem medição" if count is None else f"{count} candidatas"
        notes = list(entry.get("avisos", []))
        if entry.get("falhas_de_leitura"):
            notes.append("falha de leitura nos itens " + ", ".join(map(str, entry["falhas_de_leitura"])))
        lines.append(f"- {name} — {entry['estado']} · {value}. " + ", ".join(notes))
    lines += ["", "| Nº | Fonte | Autor | Resolução | Licença | Leitura |", "|---|---|---|---|---|---|"]
    for row in sample:
        author = re.sub(r"[|<>\[\]]", " ", row["autor"])
        lines.append(f"| {row['n']} | [{row['fonte']}](<{row['pagina']}>) | {author} | {row['tamanho']} "
                     f"| {row['licenca']} | {row.get('problema', 'conferir')} |")
    (folder / "folha.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    return data


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--saida", type=Path, required=True)
    parser.add_argument("--buscas", required=True, help="tema e termos alternativos separados por ponto e vírgula")
    parser.add_argument("--idioma", choices=("pt", "en"), default="en", help="idioma do primeiro termo")
    parser.add_argument("--cache", type=Path, default=Path.home() / ".cache/biblr-pixabay")
    parser.add_argument("--limite", type=int, default=10)
    parser.add_argument("--anterior", type=Path, help="filmagens.json da mesma pauta para pular itens já vistos")
    parser.add_argument("--fonte", choices=("Pixabay", "Wikimedia", "NASA", "Internet Archive", "Coverr"),
                        help="medir só esta fonte, por exemplo quando a chave chegar depois")
    parser.add_argument("--coverr", action="store_true")
    parser.add_argument("--confirm-network", action="store_true")
    args = parser.parse_args(argv)
    queries = list(dict.fromkeys(q.strip() for q in args.buscas.split(";") if q.strip()))
    if not (1 <= len(queries) <= 4 and all(len(q) <= 100 for q in queries) and 1 <= args.limite <= 36
            and args.confirm_network and not args.saida.exists() and not args.cache.resolve().is_relative_to(args.saida.resolve())):
        parser.error("informe 1 a 4 termos, limite de 1 a 36, --confirm-network, saída nova e cache separado")
    if args.fonte == "Coverr" and not args.coverr:
        parser.error("Coverr requer também --coverr")
    seen = set()
    if args.anterior:
        previous = json.loads(args.anterior.read_text(encoding="utf-8"))
        seen = {v["id"] for v in previous["videos"] if not v.get("problema")}
    data = montar(queries, args.saida, args.idioma, args.cache, args.limite, args.coverr, seen, args.fonte)
    return 0 if any(s["achadas"] is not None for s in data["fontes"].values()) else 1


if __name__ == "__main__":
    raise SystemExit(main())
