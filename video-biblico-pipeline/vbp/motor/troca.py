"""Troca só as cenas que o Founder recusou na folha. Roteiro, busca e as outras cenas ficam como estavam, e o código prova isso.

Primeiro usa o que já foi baixado: as candidatas que sobraram de todas as cenas e os outros quadros dos mesmos vídeos. Só procura de
novo para a cena que continuar sem opção boa. Se nada servir, a cena antiga fica e a folha diz isso.
"""
from __future__ import annotations

import hashlib
import json
import re
import threading
import time
from pathlib import Path

from . import cenas, previa, revisor

OLHADAS = 2        # candidatas que a IA olha por cena, em cada busca
IGUAL = .88        # semelhança entre duas imagens; acima disso parecem o mesmo lugar
ESCURO = .60       # parte da imagem quase preta a partir da qual a cena é recusada
FORA = ["the surface of Mars or another planet", "the Moon"]


def numeros(text: str, total: int) -> list[int]:
    """"3, 7 e 12" vira [2, 6, 11]. Número que não existe para tudo, em vez de trocar a cena errada."""
    if not re.fullmatch(r"\s*\d+(\s*(,|;|\be\b|\s)\s*\d+)*\s*", text or ""):
        raise ValueError("diga os números das cenas separados por vírgula, por exemplo: 3, 7, 12")
    found = sorted({int(x) for x in re.findall(r"\d+", text)})
    if found[0] < 1 or found[-1] > total:
        raise ValueError(f"esta folha tem cenas de 1 a {total}")
    return [n - 1 for n in found]


def impressao(folder: Path) -> list[str]:
    """Uma marca por cena: fala, plano, escolha, candidatas e os bytes da miniatura. Os avisos ficam fora; eles citam outras cenas."""
    load = lambda name: json.loads((folder / name).read_text(encoding="utf-8"))
    out = []
    for scene, rows, part in zip(load("storyboard.json")["cenas"], load("candidatas.json"), load("roteiro.json")["trechos"], strict=True):
        data = json.dumps([{k: v for k, v in scene.items() if k != "avisos"}, rows, part], ensure_ascii=False, sort_keys=True).encode()
        picture = (folder / "miniaturas" / scene["quadro"]).read_bytes() if scene["quadro"] else b""
        out.append(hashlib.sha256(data + b"\0" + picture).hexdigest())
    return out


def escura(path: Path) -> bool:
    from PIL import Image
    try:
        with Image.open(path) as image:
            tones = image.convert("L").resize((100, 56)).histogram()
    except OSError:
        return True
    return sum(tones[:28]) / sum(tones) > ESCURO


def quadros(row: dict, folder: Path) -> list[dict]:
    """A mesma candidata em todos os quadros que a busca guardou dela (c0012-33.4.jpg é o segundo 33,4 do vídeo 12)."""
    name = Path(row["quadro"])
    found = re.fullmatch(r"(c\d+)-[\d.]+", name.stem)
    if row["tipo"] != "video" or not found:
        return [row]
    files = sorted((folder / "miniaturas" / name.parent).glob(f"{found[1]}-*.jpg"))
    return [row if f.name == name.name else row | {"em": float(f.stem.split("-")[1]), "quadro": (name.parent / f.name).as_posix()} for f in files] or [row]


def olhar(part: dict, theme: str, image: Path) -> dict:
    """O olhar da folha, com uma pergunta a mais: que mundo é este? A cena que parecia Marte passou porque ninguém perguntou."""
    answer = cenas.ask(f"First describe this picture without guessing what it was meant to be. Then judge it as one shot of a documentary about \"{theme}\". The narrator says (Portuguese): \"{part['fala']}\". "
                       f"Planned picture: \"{part['mostrar']}\".\nAnswer JSON only: {{\"shows\": \"what is really visible, one short sentence\", \"other_world\": true if it shows or looks like the Moon, Mars or another planet's ground "
                       "and the planned picture does not ask for that, \"dark\": true if most of the picture is black or too dark to understand, \"fit\": 0 to 10, how well it illustrates the planned picture or the spoken line, "
                       "\"beauty\": 0 to 10, as a full-screen cinema shot: be strict, a blurry, washed-out or cluttered picture is at most 4, \"text\": true if letters, captions, logos or watermarks are visible, "
                       "\"face\": true if a person or a hand is prominent and the planned picture does not ask for people, \"wrong_subject\": true if it shows a different animal, object or place than planned}", 0, [cenas.picture(image)])
    if not isinstance(answer, dict):
        return {}
    if answer.get("other_world") is True or answer.get("dark") is True:
        answer["wrong_subject"] = True
    return answer


def ordenar(part: dict, theme: str, rows: list[dict], others: list[Path], folder: Path, eyes, known: dict | None = None) -> list[dict]:
    """O melhor quadro de cada candidata, da que mais combina para a que menos combina. Sem defeito que o código já consegue ver."""
    planned = f"{part['mostrar']} {theme}"
    shots = [s for row in rows if not previa.estranha(row, planned) for s in quadros(row, folder)]
    shots = [s for s in shots if not escura(folder / "miniaturas" / s["quadro"]) and not previa.barras(folder / "miniaturas" / s["quadro"])]
    if not shots:
        return []
    wanted = eyes.texts([part["mostrar"]])
    against = eyes.texts(cenas.Eyes.NEGATIVE + [f for f in FORA if not re.search(r"\bmars\b|\bmoon\b|\bplanet", planned, re.I)])
    known = {} if known is None else known   # cada imagem passa pelo modelo uma vez só, mesmo que sirva a várias cenas
    files = [folder / "miniaturas" / s["quadro"] for s in shots]
    missing = [f for f in dict.fromkeys(files + others) if f not in known]
    for start in range(0, len(missing), 32):
        known.update(zip(missing[start:start + 32], eyes.images(missing[start:start + 32])))
    best: dict[str, dict] = {}
    for shot, file in zip(shots, files):
        seen = known[file]
        m, p, twin = (wanted @ seen).tolist(), (against @ seen).tolist(), [float(seen @ known[o]) for o in others] or [0.0]
        if max(twin) >= IGUAL:   # mesmo lugar de outra cena da folha
            continue
        value = m[0] - .5 * max(0.0, *p) + (.035 if shot["tipo"] == "video" else 0)
        if value > best.get(shot["id"], {"semelhanca": -9})["semelhanca"]:
            best[shot["id"]] = shot | {"semelhanca": round(value, 4)}
    return sorted(best.values(), key=lambda s: -s["semelhanca"])


def termos(part: dict, theme: str) -> list[str]:
    """Buscas novas para a cena. As do roteiro já foram usadas e trariam os mesmos arquivos."""
    answer = cenas.ask(f"We need real footage from public archives for a documentary about \"{theme}\". The narrator says (Portuguese): \"{part['fala']}\". Planned picture: \"{part['mostrar']}\".\n"
                       f"These searches were already used: {', '.join(part['buscas'])}. Write two different ones, 2 or 3 simple English words each, naming only what a camera on Earth can film. "
                       "Answer JSON only: {\"buscas\": [\"...\", \"...\"]}", .3)
    found = [str(b).strip() for b in answer.get("buscas") or []] if isinstance(answer, dict) else []
    return [b for b in found if b][:2] or part["buscas"][:2]


def procurar(script: dict, n: int, folder: Path, turn: int, queries: list[str], skip: set) -> list[dict]:
    """Busca curta, só de vídeos e só para uma cena. Vai para uma pasta própria: as miniaturas da folha não são tocadas."""
    home = f"novas-{turn}-{n + 1:02d}"
    rows = cenas.gather({"trechos": [script["trechos"][n] | {"buscas": queries}]}, folder / "miniaturas" / home, each=3, general=0, kinds=("video",), skip=frozenset(skip))
    return [{k: v for k, v in r.items() if k not in ("quadros", "trechos")} | {"em": r["quadros"][0]["em"], "quadro": f"{home}/{r['quadros'][0]['arquivo']}"} for r in rows]


def trocar(folder: Path, which: str, origin: str = "", eyes=None, look=olhar, search=procurar, words=termos, limit: float = 440) -> dict:
    """Troca as cenas pedidas e grava a folha nova. Devolve o registro da troca, com a prova de que o resto não mudou."""
    began = time.monotonic()
    load = lambda name: json.loads((folder / name).read_text(encoding="utf-8"))
    board, options, script = load("storyboard.json"), load("candidatas.json"), load("roteiro.json")
    if previa.marca(options) != board["opcoes_sha256"] or [s["fala"] for s in board["cenas"]] != [p["fala"] for p in script["trechos"]]:
        raise ValueError("a folha não bate com o roteiro e as candidatas; gere o storyboard de novo")
    scenes, asked = board["cenas"], numeros(which, len(board["cenas"]))
    before, told = impressao(folder), (folder / "roteiro.json").read_bytes()
    history = board.setdefault("trocas", [])
    refused = {s["escolhida"] for t in history for s in t["antes"].values()} | {scenes[n]["escolhida"] for n in asked}
    animal, eyes, changes, known = revisor.assunto(script), eyes or cenas.Eyes(), {}, {}
    failed = {n: {r["titulo"] for t in history for r in t["recusadas"].get(str(n + 1), [])} for n in asked}   # o que já foi olhado e recusado para esta cena
    image = lambda scene: folder / "miniaturas" / scene["quadro"]

    def attempt(n: int, rows: list[dict], seen: list) -> tuple[dict, dict] | None:
        now = [s for s in scenes if s["escolhida"]] + [row for row, _ in changes.values()]   # a folha inteira, com as recusadas, e as já trocadas
        taken, series = {s.get("escolhida") or s["id"] for s in now} | refused, {previa.serie(s) for s in now}
        done = {row["id"] for row, _ in seen}
        free = {r["id"]: r for r in rows if r["id"] not in taken | done and previa.serie(r) not in series and r["titulo"] not in failed[n] and not revisor.conferir_cena(animal, r)}
        for row in ordenar(script["trechos"][n], script["tema"], list(free.values()), [image(s) for s in now], folder, eyes, known)[:OLHADAS]:
            if time.monotonic() - began > limit:
                break
            view = look(script["trechos"][n], script["tema"], image(row))
            seen.append((row, view))
            print(f"cena {n + 1}", row["titulo"][:50], row["em"], row["semelhanca"], view, flush=True)
            if cenas.accepted(view):
                return row, view
        return None

    spare, looked = [r for rows in options for r in rows], {n: [] for n in asked}
    found: dict[int, list[dict]] = {}
    errands: dict[int, threading.Thread] = {}
    left = lambda: limit - (time.monotonic() - began)
    single = any(r.get("elenco") for r in spare)   # no modo de um animal só, buscar de novo traria outro bicho
    for n in asked:   # primeiro, só o que já foi baixado
        if got := attempt(n, spare, looked[n]):
            changes[n] = got
        elif left() > 0 and not single:   # a busca nova corre enquanto a IA olha a próxima cena
            asking = words(script["trechos"][n], script["tema"])
            print(f"cena {n + 1}: nada serviu entre as baixadas; busca nova: {asking}", flush=True)
            errands[n] = threading.Thread(target=lambda n=n, asking=asking: found.update({n: search(script, n, folder, len(history) + 1, asking, {r["id"] for r in spare} | refused)}), daemon=True)
            errands[n].start()
    downloaded = set(changes)
    for n, errand in errands.items():
        errand.join(max(0, left()))
        if n in found and (got := attempt(n, found[n], looked[n])):
            changes[n] = got
    old = {str(n): dict(scenes[n]) for n in asked}
    for n, (row, view) in changes.items():
        options[n] = [row] + [r for r in options[n] if r["id"] not in refused | {row["id"]}]
        scenes[n] = previa.cena(n, script["trechos"][n], row, view, script["tema"], folder)
    for scene in scenes:   # o aviso "Parecida com a cena 8" perde o sentido quando a 8 muda
        scene["avisos"] = [a for a in scene["avisos"] if not any(a == f"Parecida com a cena {n + 1}." for n in changes)]
    board["avisos"] = previa.gerais(scenes) + [a for a in board["avisos"] if a.startswith("O gancho mudou")]
    board["opcoes_sha256"] = previa.marca(options)
    record = {"origem": origin, "pedidas": [n + 1 for n in asked], "trocadas": [n + 1 for n in sorted(changes)], "das_baixadas": sorted(n + 1 for n in downloaded), "antes": old,
              "recusadas": {str(n + 1): [{"titulo": r["titulo"], "motivo": previa.motivo(v)} for r, v in seen if not cenas.accepted(v)] for n, seen in looked.items()},
              "segundos": round(time.monotonic() - began)}
    history.append(record)
    for name, data in (("candidatas.json", options), ("storyboard.json", board)):
        (folder / name).write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    after = impressao(folder)   # lido de novo do disco
    moved = [n for n, (a, b) in enumerate(zip(before, after, strict=True)) if a != b]
    if moved != sorted(changes) or (folder / "roteiro.json").read_bytes() != told:
        raise ValueError(f"a troca mexeu no que não devia: cenas {[n + 1 for n in moved]}")
    record["prova"] = {"roteiro_sha256": hashlib.sha256(told).hexdigest(), "cenas": {str(n + 1): [a, b] for n, (a, b) in enumerate(zip(before, after))}}
    (folder / "storyboard.json").write_text(json.dumps(board, ensure_ascii=False, indent=1), encoding="utf-8")
    if changes:
        (folder / "aprovacao.json").unlink(missing_ok=True)   # o sim era para a folha anterior
    return record


def acumulado(board: dict) -> dict:
    """Todas as trocas desde a folha original: o primeiro "antes" de cada cena contra o que está valendo agora."""
    turns = board["trocas"]
    first = {number: t["antes"][str(number - 1)] for t in reversed(turns) for number in t["pedidas"]}
    return {"pedidas": sorted(first), "trocadas": sorted({n for t in turns for n in t["trocadas"]}), "antes": first,
            "prova": {n: (a, turns[-1]["prova"]["cenas"][n][1]) for n, (a, _) in turns[0]["prova"]["cenas"].items()}}


def folha(board: dict, folder: Path) -> Path:
    """Antes e depois, lado a lado, das cenas pedidas desde a folha original."""
    record, page, size = acumulado(board), previa.Folha(), (545, 307)
    page.text("Antes e depois: " + board["titulo"], 40, True)
    page.text(f"Trocadas: {', '.join(map(str, record['trocadas'])) or 'nenhuma'}. As outras {len(board['cenas']) - len(record['trocadas'])} cenas e o roteiro estão idênticos.", 24, color=page.SOFT)
    page.y += 20
    for number in record["pedidas"]:
        old, new = record["antes"][number], board["cenas"][number - 1]
        page.text(f"{number}. {new['fala']}", 28, True)
        top = page.y + 6
        for x, scene, name in ((40, old, "Antes"), (615, new, "Depois" if number in record["trocadas"] else "Não achei melhor; ficou a mesma")):
            page.picture(folder / "miniaturas" / scene["quadro"] if scene["quadro"] else None, x, top, size)
            page.y = top + size[1] + 6
            page.text(name, 24, True, page.INK if name in ("Antes", "Depois") else page.RED, x=x, width=size[0])
        if number in record["trocadas"]:
            page.text(f"{'Filmagem' if new['tipo'] == 'video' else 'Foto'}: {new['titulo'][:60]}", 17, color=page.SOFT, x=615, width=size[0])
        for note in new["avisos"]:
            page.text(note, 22, color=page.RED)
        page.y += 22
    return page.save(folder / "trocas.png")


def texto_resumo(board: dict) -> list[str]:
    record, total = board["trocas"][-1], acumulado(board)
    out = ["", "## O que mudou", "", f"Trocadas: **{', '.join(map(str, record['trocadas'])) or 'nenhuma'}**. Com imagens já baixadas: {', '.join(map(str, record['das_baixadas'])) or 'nenhuma'}. "
           f"Escolha: {record['segundos'] / 60:.1f} minutos.", ""]
    if len(board["trocas"]) > 1:
        out += [f"Somando as trocas anteriores, desde a execução {board['trocas'][0]['origem']}: **{', '.join(map(str, total['trocadas'])) or 'nenhuma'}**.", ""]
    if left := [n for n in record["pedidas"] if n not in record["trocadas"]]:
        out += [f"> **Aviso:** não achei cena melhor para {', '.join(map(str, left))}. Ficou a antiga.", ""]
    out += ["O antes e depois está em `trocas.png`, e a folha inteira em `storyboard.png`, em Releases. As miniaturas desta página são a capa do arquivo, não o segundo escolhido.", "",
            "**Prova.** Comparação com a folha original. A marca junta fala, cena, candidatas e miniatura. Igual antes e depois quer dizer que nada mudou.", "", f"Roteiro: igual (`{record['prova']['roteiro_sha256'][:12]}`).", "",
            "| Cena | Antes | Depois | Situação |", "| --- | --- | --- | --- |"]
    out += [f"| {n} | `{a[:12]}` | `{b[:12]}` | {'igual' if a == b else 'trocada'} |" for n, (a, b) in total["prova"].items()]
    out += ["", "**Olhadas e recusadas:**", ""] + [f"- Cena {n}: {r['titulo'][:70]} ({r['motivo']})" for n, rows in record["recusadas"].items() for r in rows]
    return out
