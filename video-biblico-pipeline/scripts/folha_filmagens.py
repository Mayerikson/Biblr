#!/usr/bin/env python3
"""Folha de quadros de um assunto, para alguém olhar e decidir. Sem IA: só busca, filtra a licença e monta as imagens.

    python scripts/folha_filmagens.py --saida PASTA --buscas "owl head turning; Bubo bubo" --confirm-network

Procura no Wikimedia Commons até a última página de cada busca e na NASA. A regra de licença é a do motor (domínio público, CC0 e CC BY).
Aceita também vídeo que só existe no arquivo original de 1280x720. O que o acervo não respondeu fica escrito: silêncio nunca vira zero.

Sai: folha-NN.jpg (4 quadros por vídeo, para triagem), detalhe/NNN.jpg (até 30 quadros com o tempo), nitido/NNN.jpg (um quadro do arquivo bom),
filmagens.json e folha.md.
"""
from __future__ import annotations

import argparse
import json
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
ESPERAS = (10, 20, 40, 60, 90)     # segundos, quando o acervo diz que está ocupado
POR_BUSCA, MAXIMO = 300, 170       # resultados lidos por busca; vídeos na folha
MINIMO, LONGO = 5.0, 1500.0        # segundos de duração
GRANDE = 500_000_000               # maior arquivo baixado para tirar quadros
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
    base = {"action": "query", "format": "json", "generator": "search", "gsrnamespace": 6, "gsrlimit": 25, "gsrsearch": f"{query} filetype:video",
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
    if wide < tall * 1.15:
        return None, "em pé"
    if not MINIMO <= length <= LONGO:
        return None, "duração fora de 5 s a 25 min"
    files = [d for d in info.get("derivatives", []) if d.get("height") and d.get("src") and "video" in d.get("type", "")]
    good = sorted((d for d in files if d["height"] >= 720), key=lambda d: (abs(d["height"] - 1080), d.get("bandwidth", 0)))
    low = sorted((d for d in files if 340 <= d["height"] <= 480), key=lambda d: d["height"]) or sorted((d for d in files if d["height"] < 720), key=lambda d: -d["height"])
    clean = lambda key: cenas.clean((meta.get(key) or {}).get("value"))
    return {"id": "commons:" + title, "titulo": title, "autor": clean("Artist")[:160], "licenca": rights[1], "pagina": info.get("descriptionurl", ""), "descricao": clean("ImageDescription")[:400],
            "categorias": clean("Categories")[:300], "duracao": round(length, 1), "tamanho": f"{wide}x{tall}", "sha1": info.get("sha1"), "arquivo": good[0]["src"] if good else info["url"],
            "leve": (low or good or [{"src": info["url"]}])[0]["src"], "so_original": not good, "titulo_barrado_no_motor": bool(cenas.BAD_TITLE.search(title))}, ""


def juntar(queries: list[str], get=get_json, sleep=time.sleep, nasa=cenas.nasa) -> tuple[list[dict], dict, dict]:
    """Junta todas as buscas, sem repetir arquivo. As que falharam são refeitas no fim."""
    pages, missing, order = {}, {}, list(queries)
    for again in (False, True):
        for query in order:
            found, gap = procurar(query, get, sleep)
            for key, page in found.items():
                if page.get("videoinfo") or key not in pages:
                    pages[key] = page
            missing.pop(query, None)
            if gap:
                missing[query] = gap
            log(f"{query}: {len(found)} resultados, {len(pages)} no total" + (f"; FALTOU: {gap}" if gap else ""))
            sleep(1)
        order = [q for q, gap in missing.items() if not gap.startswith("lidos")]
        if not order or again:
            break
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
    try:
        rows += [r | {"duracao": 0, "tamanho": "", "sha1": r["id"], "so_original": False, "categorias": "", "titulo_barrado_no_motor": False} for r in nasa("owl" if any("owl" in q for q in queries) else queries[0], "video", 20)]
    except Exception as exc:  # noqa: BLE001 - a NASA fora do ar não apaga o Commons
        missing["NASA"] = type(exc).__name__
    return rows, out, missing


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
        length = row["duracao"] = round(row["duracao"] or cenas.duration(str(light)), 1)
        if length < MINIMO:
            return "menos de 5 segundos"
        count = max(6, min(30, int(length)))
        shots = []
        for k in range(count):
            at, path = length * (k + .5) / count, work / f"{name}-{k:02d}.jpg"
            if cenas.frame(str(light), at, path, 320):
                shots.append((f"{at:.0f}s", path))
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


def montar(queries: list[str], folder: Path) -> dict:
    began = time.monotonic()
    for sub in ("detalhe", "nitido"):
        (folder / sub).mkdir(parents=True, exist_ok=True)
    rows, out, missing = juntar(queries)
    rows, left = ordenar(rows, queries)[:MAXIMO], max(0, len(rows) - MAXIMO)
    log(len(rows), "vídeos com licença livre para a folha;", left, "fora por excesso; fora pelo filtro:", out)
    data = {"buscas": queries, "faltou": missing, "fora": out, "excesso": left, "videos": rows}
    save = lambda: (folder / "filmagens.json").write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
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
    text = ["# Folha de quadros", "", f"**{len(strips)} vídeos com licença livre, à espera de quem olhe.** Nenhuma IA decidiu nada aqui.", "",
            "- **O que faltou:** " + ("; ".join(f"{q}: {g}" for q, g in missing.items()) or "nada; todas as buscas responderam até o fim") + ".",
            "- **Vídeos que não abriram:** " + ("; ".join(f"{r['titulo'][:60]} ({r['problema']})" for r in bad) or "nenhum") + ".",
            "- **Fora pelo filtro:** " + ("; ".join(f"{k}: {v}" for k, v in out.items()) or "nenhum") + (f"; {left} por excesso" if left else "") + ".", "",
            "| Nº | Vídeo | Segundos | Licença |", "| --- | --- | --- | --- |",
            *[f"| {r['n']} | [{r['titulo'][:80].replace('|', '/').replace('[', '(').replace(']', ')')}](<{r['pagina']}>) | {r['duracao']:.0f} | {r['licenca']} |" for r in rows if not r.get("problema")], ""]
    (folder / "folha.md").write_text("\n".join(text), encoding="utf-8")
    return data


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--saida", type=Path, required=True)
    parser.add_argument("--buscas", required=True, help="separadas por ponto e vírgula")
    parser.add_argument("--confirm-network", action="store_true")
    args = parser.parse_args(argv)
    queries = list(dict.fromkeys(q.strip() for q in args.buscas.split(";") if q.strip()))
    if not queries or len(queries) > 80 or not args.confirm_network or args.saida.exists():
        log("folha: informe de 1 a 80 buscas, --confirm-network e uma pasta nova")
        return 2
    args.saida.mkdir(parents=True)
    data = montar(queries, args.saida)
    log(len(data["videos"]), "vídeos na folha; faltou:", data["faltou"] or "nada")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
