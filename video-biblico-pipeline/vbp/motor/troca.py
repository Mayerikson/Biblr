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

from . import cenas, corpo, previa, revisor

OLHADAS = 2        # candidatas que a IA olha por cena, em cada busca
OLHADAS_PEDIDO = 5 # quando o Founder diz o que quer ver, vale olhar mais
IGUAL_PEDIDO = .93 # e dois pores do sol diferentes podem conviver
IGUAL = .88        # semelhança entre duas imagens; acima disso parecem o mesmo lugar
ESCURO = .60       # parte da imagem quase preta a partir da qual a cena é recusada
FORA = ["the surface of Mars or another planet", "the Moon"]
FEITO = re.compile(r"\b(animation|animated|visuali[sz]ation|simulation|render(ing|ed)?|cgi|full moon|moonrise|moonset)\b", re.I)   # no título: não é filmagem da Terra
PORTUGUES = re.compile(r"[^\x00-\x7f]|\b(de|do|da|dos|das|com|sobre|no|na|um|uma|ceu|sol|nuvens|nuvem|mar|azul|vermelho|laranja|noite|dia|praia)\b", re.I)


def numeros(text: str, total: int) -> list[int]:
    """"3, 7 e 12" vira [2, 6, 11]. Número que não existe para tudo, em vez de trocar a cena errada."""
    if not re.fullmatch(r"\s*\d+(\s*(,|;|\be\b|\s)\s*\d+)*\s*", text or ""):
        raise ValueError("diga os números das cenas separados por vírgula, por exemplo: 3, 7, 12")
    found = sorted({int(x) for x in re.findall(r"\d+", text)})
    if found[0] < 1 or found[-1] > total:
        raise ValueError(f"esta folha tem cenas de 1 a {total}")
    return [n - 1 for n in found]


def pedidos(text: str, asked: list[int]) -> dict[int, dict]:
    """O que o Founder escreveu no botão: "7: sunset over sea, golden clouds, senão desenhar; 13: cortar". Com uma cena só, o número é dispensável."""
    out: dict[int, dict] = {}
    for piece in filter(None, (p.strip() for p in re.split(r"[;|\n]", text or ""))):
        found = re.fullmatch(r"(?:cena\s*)?(\d+)\s*[:=]\s*(.+)", piece, re.I)
        if not found and len(asked) != 1:
            raise ValueError(f"não sei de qual cena é '{piece[:40]}'. Escreva o número antes, por exemplo: 7: sunset over sea")
        n, words = (int(found[1]) - 1, found[2]) if found else (asked[0], piece)
        if n not in asked:
            raise ValueError(f"há um pedido para a cena {n + 1}, mas ela não está na lista de cenas a trocar")
        wish = out.setdefault(n, {"termos": [], "cortar": False, "desenhar": False})
        for item in filter(None, (re.sub(r"[\"“”]", "", i).strip() for i in words.split(","))):
            plain = revisor.simples(item)
            if re.match(r" (cortar|corte|tirar) ", plain):
                wish["cortar"] = True
            elif " desenhar " in plain:
                wish["desenhar"] = True
            else:
                wish["termos"].append(item[:80])
        wish["termos"] = wish["termos"][:4]
    return out


def ingles(terms: list[str]) -> list[str]:
    """Os acervos procuram em inglês. O que já está em inglês vai como foi escrito."""
    if not any(PORTUGUES.search(t) for t in terms):
        return terms
    answer = cenas.ask("Translate each item to a simple 2 to 5 word English search for real footage in a public archive. Keep items that are already in English. "
                       f"Items: {json.dumps(terms, ensure_ascii=False)}. Answer JSON only: {{\"buscas\": [\"...\"]}}", 0)
    found = [str(b).strip() for b in answer.get("buscas") or []] if isinstance(answer, dict) else []
    if len(found) != len(terms) or not all(found):
        raise ValueError("não consegui passar o pedido para o inglês; escreva os termos em inglês")
    return found


def faixas(path: Path) -> list[float] | None:
    """Onde a imagem começa e termina, sem as barras pretas: esquerda, topo, direita e base, de 0 a 1. Só vale barra nos dois lados opostos."""
    from PIL import Image
    with Image.open(path) as image:
        gray = image.convert("L")
    def ends(tones: list[int]) -> tuple[float, float]:
        size, first, last = len(tones), 0, 0
        while first < size // 3 and tones[first] < 16:
            first += 1
        while last < size // 3 and tones[-1 - last] < 16:
            last += 1
        return ((first + 2) / size, 1 - (last + 2) / size) if min(first, last) >= size * .012 and max(first, last) < size // 3 else (0.0, 1.0)
    x0, x1 = ends(list(gray.resize((gray.width, 1), Image.Resampling.BOX).tobytes()))
    y0, y1 = ends(list(gray.resize((1, gray.height), Image.Resampling.BOX).tobytes()))
    box = [round(v, 4) for v in (x0, y0, x1, y1)]
    return box if box != [0.0, 0.0, 1.0, 1.0] else None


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


def azul(path: Path) -> bool:
    """Azul de dia como cor principal: pelo menos 40% da imagem azul e clara, e quase nada de laranja. Céu cinza e pôr do sol não passam."""
    import colorsys
    from PIL import Image
    try:
        with Image.open(path) as image:
            data = image.convert("RGB").resize((80, 45)).tobytes()
    except OSError:
        return False
    tones = [colorsys.rgb_to_hsv(*(c / 255 for c in data[i:i + 3])) for i in range(0, len(data), 3)]
    blue = sum(.5 <= h <= .7 and s >= .25 and v >= .4 for h, s, v in tones) / len(tones)
    warm = sum((h <= .14 or h >= .92) and s >= .3 and v >= .4 for h, s, v in tones) / len(tones)
    return blue >= .4 and warm <= .08


def quadros(row: dict, folder: Path) -> list[dict]:
    """A mesma candidata em todos os quadros que a busca guardou dela (c0012-33.4.jpg é o segundo 33,4 do vídeo 12)."""
    name = Path(row["quadro"])
    found = re.fullmatch(r"(c\d+)-[\d.]+", name.stem)
    if row["tipo"] != "video" or not found:
        return [row]
    files = sorted(f for f in (folder / "miniaturas" / name.parent).glob(f"{found[1]}-*.jpg") if re.fullmatch(r"c\d+-[\d.]+", f.stem))
    return [row if f.name == name.name else row | {"em": float(f.stem.split("-")[1]), "quadro": (name.parent / f.name).as_posix()} for f in files] or [row]


def olhar(part: dict, theme: str, image: Path) -> dict:
    """O olhar da folha, com uma pergunta a mais: que mundo é este? A cena que parecia Marte passou porque ninguém perguntou."""
    answer = cenas.ask(f"First describe this picture without guessing what it was meant to be. Then judge it as one shot of a documentary about \"{theme}\". The narrator says (Portuguese): \"{part['fala']}\". "
                       f"Planned picture: \"{part['mostrar']}\".\nAnswer JSON only: {{\"shows\": \"what is really visible, one short sentence\", \"other_world\": true if it shows or looks like the Moon, Mars or another planet's ground "
                       "and the planned picture does not ask for that, \"animated\": true if it looks computer-generated, a 3D render, an animation or a drawing instead of a real camera picture, \"dark\": true if most of the picture is black or too dark to understand, \"fit\": 0 to 10, how well it illustrates the planned picture or the spoken line, "
                       "\"beauty\": 0 to 10, as a full-screen cinema shot: be strict, a blurry, washed-out or cluttered picture is at most 4, \"text\": true if letters, captions, logos or watermarks are visible, "
                       "\"face\": true if a person or a hand is prominent and the planned picture does not ask for people, \"wrong_subject\": true if it shows a different animal, object or place than planned}", 0, [cenas.picture(image)])
    if not isinstance(answer, dict):
        return {}
    if any(answer.get(k) is True for k in ("other_world", "dark", "animated")):
        answer["wrong_subject"] = True
    return answer


def ordenar(part: dict, theme: str, rows: list[dict], others: list[Path], folder: Path, eyes, known: dict | None = None, same: float = IGUAL) -> list[dict]:
    """O melhor quadro de cada candidata, da que mais combina para a que menos combina. Sem defeito que o código já consegue ver."""
    planned = f"{part['mostrar']} {theme}"
    shots = [s for row in rows if not previa.estranha(row, planned) and not FEITO.search(str(row.get("titulo"))) for s in quadros(row, folder)]
    shots = [s for s in shots if not escura(folder / "miniaturas" / s["quadro"]) and not previa.barras(folder / "miniaturas" / s["quadro"])]
    if any(re.search(r"\bblue\b", a, re.I) for a in part.get("alvos") or []):   # ele pediu azul: a cor é medida, não opinada
        shots = [s for s in shots if azul(folder / "miniaturas" / s["quadro"])]
    if not shots:
        return []
    wanted = eyes.texts(part.get("alvos") or [part["mostrar"]])
    against = eyes.texts(cenas.Eyes.NEGATIVE + ["a computer animation, 3D render"] + [f for f in FORA if not re.search(r"\bmars\b|\bmoon\b|\bplanet", planned, re.I)])
    known = {} if known is None else known   # cada imagem passa pelo modelo uma vez só, mesmo que sirva a várias cenas
    files = [folder / "miniaturas" / s["quadro"] for s in shots]
    missing = [f for f in dict.fromkeys(files + others) if f not in known]
    for start in range(0, len(missing), 32):
        known.update(zip(missing[start:start + 32], eyes.images(missing[start:start + 32])))
    best: dict[str, dict] = {}
    for shot, file in zip(shots, files):
        seen = known[file]
        m, p, twin = (wanted @ seen).tolist(), (against @ seen).tolist(), [float(seen @ known[o]) for o in others] or [0.0]
        if max(twin) >= same:   # mesmo lugar de outra cena da folha
            continue
        value = max(m) - .5 * max(0.0, *p) + (.035 if shot["tipo"] == "video" else 0)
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


def procurar(script: dict, n: int, folder: Path, turn: int, queries: list[str], skip: set, kinds: tuple = ("video",)) -> list[dict]:
    """Busca curta, só para uma cena. Vai para uma pasta própria: as miniaturas da folha não são tocadas."""
    home = f"novas-{turn}-{n + 1:02d}"
    rows = cenas.gather({"trechos": [script["trechos"][n] | {"buscas": queries}]}, folder / "miniaturas" / home, each=4, general=0, kinds=kinds, skip=frozenset(skip))
    return [{k: v for k, v in r.items() if k not in ("quadros", "trechos")} | {"em": r["quadros"][0]["em"], "quadro": f"{home}/{r['quadros'][0]['arquivo']}"} for r in rows]


def ler(folder: Path) -> tuple[dict, list, dict]:
    return tuple(json.loads((folder / name).read_text(encoding="utf-8")) for name in ("storyboard.json", "candidatas.json", "roteiro.json"))


def gravar(folder: Path, board: dict, options: list, changed: list[int], before: list[str], told: bytes) -> dict:
    """Refaz os avisos, grava e confere, lendo de novo do disco, que só as cenas de `changed` mudaram. Devolve a prova."""
    for scene in board["cenas"]:   # o aviso "Parecida com a cena 8" perde o sentido quando a 8 muda
        scene["avisos"] = [a for a in scene["avisos"] if not any(a == f"Parecida com a cena {n + 1}." for n in changed)]
    board["avisos"] = previa.gerais(board["cenas"]) + [a for a in board["avisos"] if a.startswith(("O gancho mudou", "BUSCA INCOMPLETA"))]
    board.pop("prova", None)   # a conta era da folha anterior
    board["opcoes_sha256"] = previa.marca(options)
    for name, data in (("candidatas.json", options), ("storyboard.json", board)):
        (folder / name).write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    after = impressao(folder)
    moved = [n for n, (a, b) in enumerate(zip(before, after, strict=True)) if a != b]
    if moved != sorted(changed) or (folder / "roteiro.json").read_bytes() != told:
        raise ValueError(f"a troca mexeu no que não devia: cenas {[n + 1 for n in moved]}")
    if changed:
        (folder / "aprovacao.json").unlink(missing_ok=True)   # o sim era para a folha anterior
    return {"roteiro_sha256": hashlib.sha256(told).hexdigest(), "cenas": {str(n + 1): [a, b] for n, (a, b) in enumerate(zip(before, after))}}


def desejada(part: dict, wish: dict | None) -> dict:
    """A cena julgada pelo que o Founder pediu, não pelo plano do roteiro. O roteiro gravado não muda."""
    return part | {"mostrar": "real camera picture taken on Earth: " + ", or ".join(wish["buscas"]), "alvos": wish["buscas"]} if wish and wish.get("buscas") else part


def trocar(folder: Path, which: str, origin: str = "", wishes: str = "", eyes=None, look=olhar, search=procurar, words=termos, limit: float | None = None, prove=None) -> dict:
    """Troca as cenas pedidas e grava a folha nova. Devolve o registro da troca, com a prova de que o resto não mudou."""
    began = time.monotonic()
    board, options, script = ler(folder)
    if previa.marca(options) != board["opcoes_sha256"] or [s["fala"] for s in board["cenas"]] != [p["fala"] for p in script["trechos"]]:
        raise ValueError("a folha não bate com o roteiro e as candidatas; gere o storyboard de novo")
    scenes, asked = board["cenas"], numeros(which, len(board["cenas"]))
    wanted = pedidos(wishes, asked)
    for wish in wanted.values():
        wish["buscas"] = ingles(wish["termos"])
    limit = limit or (1500 if any(w["buscas"] for w in wanted.values()) else 440) * (2 if prove else 1)   # baixar e medir leva mais ou menos o mesmo que olhar
    before, told = impressao(folder), (folder / "roteiro.json").read_bytes()
    history = board.setdefault("trocas", [])
    refused = {s["escolhida"] for t in history for s in t["antes"].values()} | {scenes[n]["escolhida"] for n in asked}
    animal, changes, known = revisor.assunto(script), {}, {}
    failed = {n: {r["titulo"] for t in history for r in t["recusadas"].get(str(n + 1), [])} for n in asked}   # o que já foi olhado e recusado para esta cena
    parts = [desejada(part, wanted.get(n)) for n, part in enumerate(script["trechos"])]
    image = lambda scene: folder / "miniaturas" / scene["quadro"]
    spare, looked = [r for rows in options for r in rows], {n: [] for n in asked}

    for n, wish in wanted.items():   # cortar a barra não é trocar de filmagem: a mesma cena, sem a parte preta
        row = next((r for r in options[n] if r["id"] == scenes[n]["escolhida"]), None)
        if wish["cortar"] and row and (box := faixas(image(scenes[n]))):
            from PIL import Image
            name = Path(row["quadro"]).with_name(Path(row["quadro"]).stem + "-corte.jpg").as_posix()
            with Image.open(image(row)) as picture:
                cenas.cortar(picture.convert("RGB"), box).save(folder / "miniaturas" / name, "JPEG", quality=92)
            changes[n] = (row | {"corte": box, "quadro": name}, scenes[n]["visto"])
    cut = set(changes)
    todo = [n for n in asked if n not in cut and not (n in wanted and not wanted[n]["buscas"])]   # só "cortar" ou só "desenhar" não abre busca
    eyes = eyes or (cenas.Eyes() if todo else None)

    def attempt(n: int, rows: list[dict], seen: list) -> tuple[dict, dict] | None:
        now = [s for s in scenes if s["escolhida"]] + [row for row, _ in changes.values()]   # a folha inteira, com as recusadas, e as já trocadas
        taken, series = {s.get("escolhida") or s["id"] for s in now} | refused, {previa.serie(s) for s in now}
        done, own = {row["id"] for row, _ in seen}, bool(parts[n].get("alvos"))
        free = {r["id"]: r for r in rows if r["id"] not in taken | done and previa.serie(r) not in series and r["titulo"] not in failed[n] and not revisor.conferir_cena(animal, r)}
        ranked = ordenar(parts[n], script["tema"], list(free.values()), [image(s) for s in now], folder, eyes, known, IGUAL_PEDIDO if own else IGUAL)
        for row in ranked[:OLHADAS_PEDIDO if own else OLHADAS]:
            if time.monotonic() - began > limit:
                break
            view = look(parts[n], script["tema"], image(row))
            if prove and cenas.accepted(view) and (why := prove(folder, script, n, row, parts[n])):   # a miniatura agradou, mas o arquivo não serve
                view = view | {"reprovada": why}
            seen.append((row, view))
            print(f"cena {n + 1}", row["titulo"][:50], row["em"], row["semelhanca"], view, flush=True)
            if cenas.accepted(view):
                return row, view
        return None

    found: dict[int, list[dict]] = {}
    errands: dict[int, threading.Thread] = {}
    left = lambda: limit - (time.monotonic() - began)
    single = any(r.get("elenco") for r in spare)   # no modo de um animal só, buscar de novo traria outro bicho

    def go(n: int, asking: list[str], kinds: tuple) -> None:   # a busca nova corre enquanto a IA olha a próxima cena
        print(f"cena {n + 1}: busca nova: {asking}", flush=True)
        skip = {r["id"] for r in spare} | refused if kinds == ("video",) else refused
        errands[n] = threading.Thread(target=lambda: found.update({n: search(script, n, folder, len(history) + 1, asking, skip, kinds)}), daemon=True)
        errands[n].start()

    for n in todo:
        if parts[n].get("alvos") and not single:   # ele disse o que quer ver: busca isso, com filmagem e foto
            go(n, parts[n]["alvos"], ("video", "image"))
    downloaded = set()
    for n in todo:   # sem pedido, primeiro só o que já foi baixado
        if n in errands:
            continue
        if got := attempt(n, spare, looked[n]):
            changes[n] = got
            downloaded.add(n)
        elif left() > 0 and not single:
            go(n, words(script["trechos"][n], script["tema"]), ("video",))
    for n, errand in errands.items():
        errand.join(max(0, left()))
        if n in found and (got := attempt(n, found[n], looked[n])):
            changes[n] = got
    old = {str(n): dict(scenes[n]) for n in asked}
    for n, (row, view) in changes.items():
        options[n] = [row] + [r for r in options[n] if r["id"] not in refused | {row["id"]}]
        scenes[n] = previa.cena(n, parts[n], row, view, script["tema"], folder)
    record = {"origem": origin, "pedidas": [n + 1 for n in asked], "trocadas": [n + 1 for n in sorted(changes)], "das_baixadas": sorted(n + 1 for n in downloaded), "cortadas": sorted(n + 1 for n in cut),
              "desenhar": [n + 1 for n, w in sorted(wanted.items()) if w["desenhar"] and n not in changes], "desenhadas": [], "antes": old, "pedidos": {str(n + 1): w for n, w in wanted.items()},
              "achadas": {str(n + 1): len(found[n]) if n in found else None for n in errands},
              "recusadas": {str(n + 1): [{"titulo": r["titulo"], "motivo": previa.motivo(v)} for r, v in seen if not cenas.accepted(v)] for n, seen in looked.items()},
              "segundos": round(time.monotonic() - began)}
    history.append(record)
    record["prova"] = gravar(folder, board, options, sorted(changes), before, told)
    (folder / "storyboard.json").write_text(json.dumps(board, ensure_ascii=False, indent=1), encoding="utf-8")
    return record


def desenhar(folder: Path, draw=cenas.draw, look=olhar) -> dict:
    """Desenha agora as cenas que ficaram sem filmagem, para o Founder aprovar vendo. O mesmo arquivo vai para o vídeo."""
    from PIL import Image
    began = time.monotonic()
    board, options, script = ler(folder)
    record, before, told = board["trocas"][-1], impressao(folder), (folder / "roteiro.json").read_bytes()
    numbers = [n - 1 for n in record["desenhar"]]
    (folder / "desenhos").mkdir(exist_ok=True)
    covered = []
    for n in numbers:
        wish = record["pedidos"][str(n + 1)]
        part = script["trechos"][n]
        if wish["buscas"]:
            part = part | {"mostrar": re.sub(r"\s*\b(time-?lapse|footage|video)\b", "", ", ".join(wish["buscas"]), flags=re.I)}
        made = draw({**script, "trechos": [part if k == n else p for k, p in enumerate(script["trechos"])]}, n, folder / "desenhos")
        if wrong := corpo.defeito(made):   # refeito duas vezes e ainda com defeito: antes de marcar a cena, procura uma real entre as que sobraram
            generic, rows = cenas.reservas(script, options, n, str((made["corpo"]["olhares"] or [{}])[0].get("kind") or ""))
            seen = ((row, look(generic, script["tema"], folder / "miniaturas" / row["quadro"])) for row in rows if (folder / "miniaturas" / row["quadro"]).is_file())
            if real := next(((row, view) for row, view in seen if cenas.accepted(view)), None):
                row = real[0] | {"no_lugar_do_desenho": wrong}
                options[n] = [row] + [r for r in options[n] if r["id"] != row["id"]]
                board["cenas"][n] = previa.cena(n, part, row, real[1], script["tema"], folder)
                covered.append(n + 1)
                continue
        name = f"desenho-{len(board['trocas'])}-{n + 1:02d}.jpg"
        with Image.open(folder / "desenhos" / made["arquivo"]) as picture:
            picture = picture.convert("RGB")
            picture.thumbnail((896, 896))
            picture.save(folder / "miniaturas" / name, "JPEG", quality=92)
        row = {"id": f"gerada:{made['sha256'][:16]}", "tipo": "image", "titulo": "Desenho da IA", "autor": "Biblr, motor MVP7", "licenca": made["licenca"], "situacao": made["situacao"], "pagina": "", "miniatura": "", "em": 0,
               "quadro": name, "arquivo": f"desenhos/{made['arquivo']}", "sha256": made["sha256"], "gerada": {k: v for k, v in made.items() if k not in ("arquivo", "sha256", "trecho")}}
        gone = {s["escolhida"] for t in board["trocas"] for s in t["antes"].values()}
        options[n] = [row] + [r for r in options[n] if r["id"] not in gone]
        board["cenas"][n] = previa.cena(n, part, row, made["vistas"][-1], script["tema"], folder)
    record |= {"desenhar": [], "desenhadas": record["desenhadas"] + [n + 1 for n in numbers if n + 1 not in covered], "cobertas": covered, "trocadas": sorted({*record["trocadas"], *(n + 1 for n in numbers)}), "segundos": record["segundos"] + round(time.monotonic() - began)}
    proof = gravar(folder, board, options, numbers, before, told)
    record["prova"]["cenas"] = {n: [a, proof["cenas"][n][1]] for n, (a, _) in record["prova"]["cenas"].items()}
    (folder / "storyboard.json").write_text(json.dumps(board, ensure_ascii=False, indent=1), encoding="utf-8")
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
            page.text("Desenho da IA" if new.get("gerada") else f"{'Filmagem' if new['tipo'] == 'video' else 'Foto'}: {new['titulo'][:60]}", 17, color=page.SOFT, x=615, width=size[0])
        for note in new["avisos"]:
            page.text(note, 22, color=page.RED, x=615, width=size[0])
        page.y += 22
    return page.save(folder / "trocas.png")


def texto_resumo(board: dict) -> list[str]:
    record, total = board["trocas"][-1], acumulado(board)
    out = ["", "## O que mudou", "", f"Trocadas: **{', '.join(map(str, record['trocadas'])) or 'nenhuma'}**. Com imagens já baixadas: {', '.join(map(str, record['das_baixadas'])) or 'nenhuma'}. "
           f"Escolha: {record['segundos'] / 60:.1f} minutos.", ""]
    if len(board["trocas"]) > 1:
        out += [f"Somando as trocas anteriores, desde a execução {board['trocas'][0]['origem']}: **{', '.join(map(str, total['trocadas'])) or 'nenhuma'}**.", ""]
    for name, key in (("Barras cortadas", "cortadas"), ("Desenhadas pela IA", "desenhadas")):
        if record.get(key):
            out += [f"{name}: {', '.join(map(str, record[key]))}.", ""]
    for number, count in record.get("achadas", {}).items():
        out += [f"- Cena {number}: " + ("a busca não terminou a tempo." if count is None else f"{count} candidatas novas, {len(record['recusadas'][number]) + (int(number) in record['trocadas'] and int(number) not in record['desenhadas'])} olhadas.")]
    out += [""]
    if left := [n for n in record["pedidas"] if n not in record["trocadas"]]:
        out += [f"> **Aviso:** não achei cena melhor para {', '.join(map(str, left))}. Ficou a antiga.", ""]
    out += ["O antes e depois está em `trocas.png`, e a folha inteira em `storyboard.png`, em Releases. As miniaturas desta página são a capa do arquivo, não o segundo escolhido.", "",
            "**Prova.** Comparação com a folha original. A marca junta fala, cena, candidatas e miniatura. Igual antes e depois quer dizer que nada mudou.", "", f"Roteiro: igual (`{record['prova']['roteiro_sha256'][:12]}`).", "",
            "| Cena | Antes | Depois | Situação |", "| --- | --- | --- | --- |"]
    out += [f"| {n} | `{a[:12]}` | `{b[:12]}` | {'igual' if a == b else 'trocada'} |" for n, (a, b) in total["prova"].items()]
    out += ["", "**Olhadas e recusadas:**", ""] + [f"- Cena {n}: {r['titulo'][:70]} ({r['motivo']})" for n, rows in record["recusadas"].items() for r in rows]
    return out
