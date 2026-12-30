"""Um animal só do começo ao fim: acha um dono com muitos vídeos do mesmo bicho e separa os bichos da casa pela pelagem.

Mesmo autor e mesma pelagem é a melhor pista automática de "mesmo animal", não uma prova: dois irmãos iguais passariam.
Teste de 30/12/2026, em 96 vídeos de uma casa com três gatos: a pelagem descrita em palavras separou 46 de 47 vídeos da gata cinza
dos outros dois gatos; comparar foto com foto separou no máximo 29 de 47.
"""
from __future__ import annotations

import time
import urllib.error
import urllib.parse
from pathlib import Path

from . import cenas
from .texto import get_json

CATEGORIAS = {"gato": ("Category:Videos of cats", "Category:Videos of kittens")}
PELAGENS = {"gato": {
    "cinza listrada": "a silver grey tabby cat with dark marbled stripes", "marrom listrada": "a brown tabby cat with narrow stripes", "preta": "a black cat", "branca": "a white cat",
    "laranja": "an orange ginger tabby cat", "preta e branca": "a black and white tuxedo cat", "tricolor": "a calico cat with orange, black and white patches",
    "siamesa": "a siamese cat with cream body and dark face", "cinza lisa": "a solid grey blue cat without stripes"}}
MARGEM = .004       # distância mínima entre a pelagem mais provável e a segunda; abaixo disso o vídeo fica de fora
MIN_VIDEOS = 5      # vídeos diferentes do mesmo animal
MAX_VIDEOS = 90     # vídeos olhados por busca
PAUSA = 1.2         # segundos entre downloads


def api(**params) -> dict:
    url = "https://commons.wikimedia.org/w/api.php?" + urllib.parse.urlencode({"action": "query", "format": "json"} | params)
    for wait in (*cenas.WAITS, None):
        data = get_json(url)
        if "error" not in data:
            return data
        if wait is None:
            break
        time.sleep(wait)
    raise cenas.Busy(str(data["error"].get("code", "")))


def titulos(roots: tuple[str, ...], limit: int = 120) -> list[str]:
    """Vídeos das categorias e subcategorias. A busca por palavra achava 8 vídeos de gato; por aqui são centenas."""
    seen, found, queue = set(), {}, [(c, 0) for c in roots]
    while queue and len(seen) < limit:
        name, depth = queue.pop(0)
        if name in seen:
            continue
        seen.add(name)
        more: dict = {}
        while True:
            data = api(list="categorymembers", cmtitle=name, cmtype="file|subcat", cmlimit=500, **more)
            for item in (data.get("query") or {}).get("categorymembers", []):
                if item["ns"] == 14 and depth < 3:
                    queue.append((item["title"], depth + 1))
                elif item["title"].lower().endswith((".webm", ".ogv", ".mpg", ".mpeg", ".mp4")):
                    found[item["title"]] = name
            more = data.get("continue") or {}
            if not more:
                break
    return list(found)


def filmagens(kind: str) -> list[dict]:
    names, rows = titulos(CATEGORIAS[kind]), []
    for i in range(0, len(names), 20):
        data = api(prop="videoinfo", viprop="url|size|mime|extmetadata|derivatives", titles="|".join(names[i:i + 20]))
        rows += cenas.commons_rows(((data.get("query") or {}).get("pages") or {}).values(), "video")
    print(len(names), "vídeos nas categorias,", len(rows), "livres e em boa resolução", flush=True)
    return rows


def pelagem(eyes, files: list[Path], kind: str) -> tuple[str, float]:
    """Pelagem mais provável na média dos quadros e a folga sobre a segunda."""
    names = list(PELAGENS[kind])
    mean = (eyes.images(files) @ eyes.texts(list(PELAGENS[kind].values())).T).mean(dim=0)
    first, second = mean.topk(2).values.tolist()
    return names[int(mean.argmax())], round(first - second, 4)


def baixar(url: str, target: Path) -> bool:
    """Um arquivo por vez, com espera quando o acervo pede. Muitos pedidos pequenos ao mesmo tempo são bloqueados."""
    for wait in (*cenas.WAITS, None):
        try:
            target.write_bytes(cenas.fetch(url))
            time.sleep(PAUSA)
            return True
        except urllib.error.HTTPError as exc:
            if exc.code not in (429, 503) or wait is None:
                return False
            time.sleep(int(exc.headers.get("Retry-After") or wait) if str(exc.headers.get("Retry-After") or wait).isdigit() else wait)
        except (OSError, ValueError):
            return False
    return False


def fatias(row: dict, folder: Path, n: int) -> list[dict]:
    """Um vídeo longo rende várias cenas: até oito momentos, com pelo menos 8 segundos entre eles."""
    light = folder / f"e{n:04d}.video"
    if not baixar(row.get("minima") or row["leve"], light):
        return []
    length, count = row["duracao"], max(1, min(8, int(row["duracao"] // 8)))
    shots = []
    for k in range(count):
        at = round(length * (k + .5) / count, 2)
        target = folder / f"e{n:04d}-{k}.jpg"
        if cenas.frame(str(light), at, target):
            shots.append({"em": at, "arquivo": target.name})
    light.unlink(missing_ok=True)
    return shots


def escolher(rows: list[dict], needed: int) -> list[dict]:
    """O grupo de mesmo autor e mesma pelagem com mais momentos. Sem filmagem bastante, para: não mistura animais."""
    groups: dict[tuple, list[dict]] = {}
    for row in rows:
        if row["folga"] >= MARGEM:
            groups.setdefault((row["autor"], row["pelagem"]), []).append(row)
    size = lambda g: sum(len(r["quadros"]) for r in g)
    for (author, coat), group in sorted(groups.items(), key=lambda kv: -size(kv[1]))[:6]:
        print(f"  {author} / {coat}: {len(group)} vídeos, {size(group)} momentos", flush=True)
    best = max(groups.items(), key=lambda kv: size(kv[1]), default=None)
    if not best or len(best[1]) < MIN_VIDEOS or size(best[1]) < needed * 2:
        raise ValueError("não há filmagem livre bastante de um animal só; use o modo comum ou outro tema")
    (author, coat), group = best
    print(f"PERSONAGEM {coat}, de {author}: {len(group)} vídeos, {size(group)} momentos", flush=True)
    return [{**r, "elenco": f"{author} / {coat}", "quadros": [shot]} for r in group for shot in r["quadros"]]


def reunir(kind: str, needed: int, folder: Path, eyes) -> list[dict]:
    if kind not in PELAGENS:
        raise ValueError(f"o modo de um animal só ainda não conhece {kind}; por enquanto, só gato")
    folder.mkdir(parents=True, exist_ok=True)
    rows = filmagens(kind)
    many: dict[str, int] = {}
    for row in rows:
        many[row["autor"]] = many.get(row["autor"], 0) + 1
    rows = sorted((r for r in rows if r["autor"] and many[r["autor"]] >= MIN_VIDEOS), key=lambda r: (-many[r["autor"]], r["titulo"]))[:MAX_VIDEOS]
    shots = [fatias(row, folder, n) for n, row in enumerate(rows)]
    print(len(rows), "vídeos olhados,", sum(bool(s) for s in shots), "com quadros", flush=True)
    seen = []
    for row, found in zip(rows, shots):
        if found:
            coat, gap = pelagem(eyes, [folder / s["arquivo"] for s in found], kind)
            print("DIAG", row["titulo"][:75], coat, gap, len(found), flush=True)
            seen.append(row | {"quadros": found, "pelagem": coat, "folga": gap, "trechos": []})
    return escolher(seen, needed)
