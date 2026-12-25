"""Sessões 07 e 08 do MVP3: desenha uma cena do estilo Atlas a partir de dados. Sem voz e sem som.

    python scripts/mvp3_atlas.py conferir                       # confere a cena de teste, sem desenhar
    python scripts/mvp3_atlas.py mapa     PASTA                 # desenha o mapa e mede memória e tempo
    python scripts/mvp3_atlas.py amostra  PASTA 0 2.5 4.8       # folha com os segundos pedidos
    python scripts/mvp3_atlas.py clipe    PASTA                 # grava PASTA/out/cena-1.mp4
    ... --cena docs/mvp3/evidence/s08-video/cena-7.json         # outra cena; sem isto, a cena 1

PASTA é preparada como em docs/mvp3/evidence/g0-atlas/README.md: geo/ (Natural Earth) e f/ (fontes OFL).
Precisa de numpy, opencv-python, cairocffi e ffmpeg só para desenhar; `conferir` usa apenas Python.
O código confere números, posições e tempos. A nota da cena é do Founder.
"""
from __future__ import annotations

import argparse
import copy
import hashlib
import importlib.util
import itertools
import json
import math
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

import mvp3_storyboard as story  # noqa: E402
from vbp import captions  # noqa: E402

TEST = ROOT / "docs/mvp3/evidence/s07-visual/cena-1.json"
G0 = ROOT / "docs/mvp3/evidence/g0-atlas/base.py"
STEP = .165          # meia passada, em alturas do corpo
STYLE = 1.32         # traço do mapa: mantém na tela a espessura do mapa largo do G0
STAND = .35          # parado: quanto um pé fica à frente do outro, em meias passadas
# o que este arquivo sabe desenhar; o resto é recusado, nunca trocado por outra coisa
ARRIVALS = {"andar e parar", "andar e parar junto à árvore", "chegar e parar"}
STANDS = {"ficar de pé, manto ao vento", "colocar pedras e parar", "perder a cor e sumir do papel", "ficar parado",
          "virar-se do grupo para o terreno aberto"}
ACTIONS = {"andar"} | ARRIVALS | STANDS
OBJECTS = {"carvalho", "altar"}
VIEWS = {"perfil", "tres_quartos"}  # perfil para rota deitada na tela; três quartos para quem desce o mapa
EUPHRATES = ["Firat", "Al Furat", "Euphrates"]


# ---------------------------------------------------------------- dados da cena

def load(path: Path = TEST) -> dict:
    """Junta o manifesto aprovado com os ajustes do teste, sem gravar no manifesto."""
    test = json.loads(Path(path).read_text(encoding="utf-8"))
    source = ROOT / test["manifesto"]["arquivo"]
    if hashlib.sha256(source.read_bytes()).hexdigest() != test["manifesto"]["sha256"]:
        raise ValueError("o manifesto mudou depois do teste")
    data = story.load(source)
    return join(data, test)


def join(data: dict, test: dict) -> dict:
    scene = copy.deepcopy(next(s for s in data["cenas"] if s["id"] == test["cena"]))
    change, fps = test["ajustes"], data["video"]["fps"]
    row = next(r for r in story.timeline(data, data["ritmo"]["nominal_ppm"]) if r["id"] == scene["id"])
    frames = row["fim"] - row["inicio"]
    people = {p["entity_id"]: p for p in data["personagens"]}
    unknown = [f["acao"] for f in scene["figuras"] if f["acao"] not in ACTIONS] + [o["id"] for o in scene["objetos"] if o["id"] not in OBJECTS]
    unknown += ["contornos de famílias" for e in scene["elementos"] if "contornos" in e]
    if unknown:
        raise ValueError(f"cena {scene['id']}: ainda sem desenho para {', '.join(unknown)}")
    land = test["paisagem"]
    if "arquivo" in land:  # mapa de perto: um só arquivo para as cenas que dividem o lugar
        land = json.loads((ROOT / land["arquivo"]).read_text(encoding="utf-8"))
    if change["figuras"].get("vista", "perfil") not in VIEWS:
        raise ValueError(f"cena {scene['id']}: vista sem desenho")
    if change["figuras"].get("vista") == "tres_quartos" and any(people[f["id"]]["desenho"]["cajado"] for f in scene["figuras"]):
        raise ValueError(f"cena {scene['id']}: o cajado ainda não tem desenho de três quartos")
    if change["figuras"].get("vista") == "tres_quartos" and any("rosto" not in _looks(test)[f["id"]] for f in scene["figuras"]):
        raise ValueError(f"cena {scene['id']}: de frente, a figura precisa de rosto: o oval liso foi recusado pelo Founder")
    tail = data["teste"]["cauda_s"] if data["teste"]["cena"] == scene["id"] else 0
    stops, notices = change["figuras"].get("percurso", {}), change.get("avisos", {"itens": [], "recolhe_s": 1, "altura_uma_linha": 0})
    if any((f["acao"] in ARRIVALS) != (f["id"] in stops) for f in scene["figuras"]):
        raise ValueError(f"cena {scene['id']}: quem para precisa de percurso, e só quem para")
    places = change["figuras"].get("lugar", {})
    if any((f["acao"] in STANDS) != (f["id"] in places) for f in scene["figuras"]):
        raise ValueError(f"cena {scene['id']}: quem fica de pé precisa de lugar, e só quem fica")
    drawn = change.get("objetos", {}).get("itens", [])
    if not {o["id"] for o in scene["objetos"]} <= {o["id"] for o in drawn}:
        raise ValueError(f"cena {scene['id']}: falta objeto do manifesto")
    leg = next((r for r in scene["rota"] if r["id"] == change["rota"]["id"]), {"id": change["rota"]["id"], "de": 1, "ate": 1, "oculta": True})
    area = {**data["mapas"][scene["camera"]["mapa"]], **change.get("mapa", {})}
    cues = captions.split_cues([(0, round(frames / fps * 1000), scene["texto"])], captions.layout(1920, 1080)["words"])
    return {
        "video": data["video"], "texto": scene["texto"], "cena_s": frames / fps, "cenas": data["cenas"],
        "quadros": frames + round(tail * fps), "mapa": area, "mapa_nome": scene["camera"]["mapa"], "geografia": data["geografia"],
        "lugares": data["lugares"], "camera": change["camera"]["quadros"], "rota": change["rota"].get("pontos", data["rotas"][leg["id"]]["pontos"]), "rota_oculta": leg.get("oculta", False),
        "rota_do_manifesto": {**leg, **change["rota"].get("substitui", {})}, "linha": change["rota"]["linha"], "avanco": change["rota"].get("figuras", change["rota"]["linha"]), "legenda": cues, "faixa": data["faixa_aviso"],
        "avisos": _notices(data, notices, cues), "recolhe_s": notices["recolhe_s"],
        "faixa_uma_linha": notices["altura_uma_linha"],
        "rotulos": change["rotulos"]["itens"], "paisagem": land, "objetos": drawn,
        "luz": change.get("luz"), "vento": change.get("vento", {}).get("quadros"), "folhas_soltas": change.get("vento", {}).get("folhas_soltas", 0),
        "obra": change.get("obra"), "poeira": change.get("poeira"),
        "etiquetas": change["etiquetas"] if change["etiquetas"]["ligadas"] else None,
        "altura": change["figuras"]["altura_graus"], "olhar": -1 if change["figuras"]["olhar"] == "esquerda" else 1,
        "vista": change["figuras"].get("vista", "perfil"), "passo": change["figuras"].get("passo", 1),
        "figuras": [{"id": f["id"], "nome": people[f["id"]]["nome"], "atraso": change["figuras"].get("atraso", {}).get(f["id"], 0), "lugar": places.get(f["id"]),
                     "dita_s": _spoken(cues, people[f["id"]]["nome"]) if change["etiquetas"]["ligadas"] else None, "percurso": stops.get(f["id"]),
                     "desenho": {**people[f["id"]]["desenho"], **_looks(test)[f["id"]]}} for f in scene["figuras"]]}


def _looks(test: dict) -> dict:
    """Aparência das figuras: a da cena 1, que recebeu a nota. As outras cenas apontam para ela, sem copiar."""
    if "arquivo" in test["desenho"]:
        base = json.loads((ROOT / test["desenho"]["arquivo"]).read_text(encoding="utf-8"))["desenho"]
        return {who: {**look, **test["desenho"].get("acrescenta", {}).get(who, {})} for who, look in base.items()}
    return test["desenho"]


def _spoken(cues: list, word: str) -> float:
    """Segundo em que a palavra é dita, pela divisão da legenda: tempo igual para cada palavra do bloco."""
    for start, end, text in cues:
        words = [w.strip(".,") for w in text.split()]
        if word in words:
            return (start + (end - start) * words.index(word) / len(words)) / 1000
    raise ValueError(f"'{word}' não está na narração")


def _notices(data: dict, change: dict, cues: list) -> list[dict]:
    texts, rows = {a["id"]: a["linhas"] for a in data["avisos"]}, []
    for item in change["itens"]:
        if "entra_com_palavra" in item:  # entra com o bloco de legenda que traz a palavra
            begin = next(s for s, _, t in cues if item["entra_com_palavra"] in [w.strip(".,") for w in t.split()]) / 1000
        else:
            begin = item["entra_s"]
        rows.append({"id": item["id"], "linhas": texts[item["id"]], "entra": begin, "sai": begin + item.get("dura_s", 0)})
    for item, row in zip(change["itens"], rows):
        if "sai_com" in item:
            row["sai"] = next(r["entra"] for r in rows if r["id"] == item["sai_com"])
    return rows


# ---------------------------------------------------------------- contas, sem bibliotecas de imagem

def glide(keys: list, x: float) -> float:
    """Curva suave e sem passar do ponto por (t, valor). Não para nos quadros-chave: a cena acaba em movimento."""
    xs, ys = [k[0] for k in keys], [k[1] for k in keys]
    if x <= xs[0]:
        return ys[0]
    if x >= xs[-1]:
        return ys[-1]
    rise = [(b - a) / (d - c) for a, b, c, d in zip(ys, ys[1:], xs, xs[1:])]
    slope = [rise[0]] + [0 if a * b <= 0 else 2 * a * b / (a + b) for a, b in zip(rise, rise[1:])] + [rise[-1]]
    i = max(j for j in range(len(xs) - 1) if x >= xs[j])
    h = xs[i + 1] - xs[i]
    u = (x - xs[i]) / h
    return ((2 * u**3 - 3 * u**2 + 1) * ys[i] + (u**3 - 2 * u**2 + u) * h * slope[i]
            + (-2 * u**3 + 3 * u**2) * ys[i + 1] + (u**3 - u**2) * h * slope[i + 1])


def curve(points: list, each: int = 24) -> list:
    """Rota sem quinas (Catmull-Rom), a mesma conta do G0."""
    p, out = [points[0], *points, points[-1]], []
    for i in range(1, len(p) - 2):
        a, b, c, d = p[i - 1:i + 3]
        for n in range(each):
            u = n / each
            out.append([.5 * (2 * b[k] + (c[k] - a[k]) * u + (2 * a[k] - 5 * b[k] + 4 * c[k] - d[k]) * u * u
                              + (3 * b[k] - a[k] - 3 * c[k] + d[k]) * u**3) for k in (0, 1)])
    return out + [list(points[-1])]


def shift_at(scene: dict, second: float) -> float:
    """Altura visível da faixa de aviso. O mapa começa logo abaixo dela."""
    if not scene["avisos"]:
        return 0.0
    tall = [scene["faixa"]["altura"] if len(n["linhas"]) > 1 else scene["faixa_uma_linha"] for n in scene["avisos"]]
    height = tall[0]
    for notice, a, b in zip(scene["avisos"][1:], tall, tall[1:]):
        height += (b - a) * story.ease((second - notice["entra"] + .1) / .5)
    return height * (1 - story.ease((second - scene["avisos"][-1]["sai"]) / scene["recolhe_s"]))


class View:
    """Câmera de um instante. Mesma conta de mvp3_storyboard.project, com o centro na área livre abaixo da faixa."""

    def __init__(self, scene: dict, second: float):
        self.size = (scene["video"]["largura"], scene["video"]["altura"])
        self.u, self.ref, self.top = second / scene["cena_s"], scene["mapa"]["lat_ref"], shift_at(scene, second)
        keys = scene["camera"]
        self.cam = {k: glide([(q["t"], q[k]) for q in keys], self.u) for k in keys[0] if k != "t"}
        self.cam["alvo_y"] = (self.top + (self.size[1] - self.top) * self.cam["alvo_y"]) / self.size[1]

    def at(self, lon: float, lat: float) -> tuple[float, float]:
        return story.project(self.cam, self.ref, lon, lat, self.size)

    def scale(self, lon: float, lat: float) -> float:
        """Pontos da tela por grau de altura, naquele lugar."""
        y = (self.cam["lat"] - lat) / self.cam["largura"]
        return self.size[0] / self.cam["largura"] * story.DEPTH / (story.DEPTH - math.sin(self.cam["inclinacao"]) * y)

    def corners(self) -> list:
        return story.footprint(self.cam, self.ref, self.size)


class Path_:
    """Rota medida em graus de latitude, para o passo ter o mesmo tamanho em qualquer direção."""

    def __init__(self, scene: dict, points: list | None = None):
        self.points, c = curve(points or scene["rota"]), math.cos(math.radians(scene["mapa"]["lat_ref"]))
        self.sum = [0.0]
        for a, b in zip(self.points, self.points[1:]):
            self.sum.append(self.sum[-1] + math.hypot((b[0] - a[0]) * c, b[1] - a[1]))
        self.length = self.sum[-1]

    def at(self, distance: float) -> tuple[float, float]:
        d = min(self.length, max(0.0, distance))
        lo, hi = 0, len(self.sum) - 1
        while hi - lo > 1:
            mid = (lo + hi) // 2
            lo, hi = (mid, hi) if self.sum[mid] <= d else (lo, mid)
        q, (a, b) = (d - self.sum[lo]) / (self.sum[hi] - self.sum[lo]), (self.points[lo], self.points[hi])
        return a[0] + (b[0] - a[0]) * q, a[1] + (b[1] - a[1]) * q


def foot(cycle: float) -> tuple[float, float]:
    """(quanto o pé está à frente do corpo, quanto está erguido), em meias passadas e em alturas do corpo.

    Na primeira metade do ciclo o pé fica preso ao chão: recua exatamente o que o corpo avança.
    """
    c = cycle % 1
    if c < .5:
        return 1 - 4 * c, 0.0
    q = (c - .5) * 2
    return -1 + 2 * story.ease(q), .05 * math.sin(math.pi * q)


def moods(plan: dict, second: float) -> dict:
    """Rosto, corpo e presença ao longo do tempo.

    `corpo` vai de 1 (virado para onde a pessoa olha) a -1. Ao girar, um pé e depois o outro se erguem e pousam no novo rumo.
    """
    now = {name: glide(plan[name], second) for name in ("olha", "ergue", "some") if name in plan}
    if "corpo" in plan:
        keys, feet = plan["corpo"], [[plan["corpo"][0][1], 0.0], [plan["corpo"][0][1], 0.0]]
        for (t0, a), (t1, b) in zip(keys, keys[1:]):
            half = (t1 - t0) / 2
            for foot_, begin in enumerate((t0, t0 + half)):  # um pé na primeira metade do giro, o outro na segunda
                u = min(1.0, max(0.0, (second - begin) / half))
                if u > 0:
                    feet[foot_] = [a + (b - a) * story.ease(u), min(.030, .030 * abs(b - a)) * math.sin(math.pi * u)**1.3]
        now.update(corpo=glide(keys, second), giro=feet)
    return now


BODY_TURN, HEAD_TURN = 58, 35  # graus de giro do corpo e da cabeça quando o valor é 1


class Arrival:
    """Caminho de quem chega e para: segue a rota, sai dela perto do fim e freia até o ponto marcado.

    O ciclo do passo é acertado para trás a partir da parada: no fim, um pé já está no chão, sob o corpo,
    e o outro pousa um pouco à frente. O pé apoiado não escorrega.
    """

    def __init__(self, scene: dict, path: Path_, figure: dict):
        plan, tall = figure["percurso"], scene["altura"] * figure["desenho"]["altura"]
        begin, leave = plan["sai_de"] * path.length, plan["deixa_a_rota"] * path.length
        room, end = 2 * STEP * tall, plan["fim"]  # folga nas duas pontas, para os pés
        points = [path.at(begin - room + (leave - begin + room) * i / 8) for i in range(9)]
        last = points[-1]
        reach = math.hypot((end[0] - last[0]) * math.cos(math.radians(scene["mapa"]["lat_ref"])), end[1] - last[1])
        self.path = Path_(scene, points + [end, [end[k] + (end[k] - last[k]) * room / reach for k in (0, 1)]])
        near = min(range(len(self.path.points)), key=lambda i: math.dist(self.path.points[i], end))
        self.begin, self.end, self.stop, self.brake = room, self.path.sum[near], plan["para_s"], plan["freia_s"]
        self.pace, self.phase = 4 * STEP * tall, ((.25 if scene["passo"] == 1 else GROUND / 2) - self.path.sum[near] / (4 * STEP * tall)) % .5 + .5 * plan["pe"]

    def gone(self, second: float) -> float:
        t, steady = min(max(second, 0), self.stop), self.stop - self.brake
        part = t if t <= steady else self.stop - self.brake / 2 - (self.stop - t)**2 / (2 * self.brake)
        return self.begin + (self.end - self.begin) * part / (self.stop - self.brake / 2)


def arrivals(scene: dict, path: Path_, second: float) -> list[dict]:
    """Figuras que chegam e param, no mesmo formato de walkers."""
    view, rows = View(scene, second), []
    for figure in scene["figuras"]:
        way = figure.setdefault("_chegada", None) or Arrival(scene, path, figure)
        figure["_chegada"] = way
        gone, tall = way.gone(second), scene["altura"] * figure["desenho"]["altura"]
        still, cycle, feet = story.ease((second - way.stop + .22) / .34), gone / way.pace + way.phase, []
        tilts = []
        for side in (0, .5):
            ahead, lift, tilt = tread(cycle + side) if scene["passo"] == 2 else (*foot(cycle + side), 0.0)
            if (cycle + side) % 1 >= (GROUND if scene["passo"] == 2 else .5):  # só o pé no ar muda de destino
                ahead, lift, tilt = ahead + STAND * still, lift * (1 - still), tilt * (1 - still)
            place = gone + ahead * STEP * tall
            feet.append((*view.at(*way.path.at(place)), lift, place))
            tilts.append(tilt)
        (lon, lat), rest = way.path.at(gone), {k: v for k, v in figure.items() if k != "_chegada"}
        x, y = view.at(lon, lat)
        rows.append({**rest, "x": x, "y": y, "px": tall * view.scale(lon, lat), "pes": feet, "ciclo": cycle, "surge": 1.0, "para": still,
                     "gone": gone, "inclina_pe": tilts, **moods(figure["percurso"], second)})
    return rows


def standing(scene: dict, view: View) -> list[dict]:
    """Quem fica no lugar: pés fixos no mapa. O gesto, se houver, vem de `work`."""
    rows, second = [], view.u * scene["cena_s"]
    for figure in scene["figuras"]:
        (lon, lat), (dx, dy) = figure["lugar"]["onde"], figure["lugar"]["rumo"]
        tall = scene["altura"] * figure["desenho"]["altura"]
        k = STAND * STEP * tall / math.hypot(dx * math.cos(math.radians(scene["mapa"]["lat_ref"])), dy)
        (x, y), step = view.at(lon, lat), view.at(lon + dx * k, lat + dy * k)
        rows.append({**figure, "x": x, "y": y, "px": tall * view.scale(lon, lat), "pes": [(x, y, 0.0, 0.0), (*step, 0.0, 0.0)],
                     "ciclo": .25, "surge": 1.0, "para": 1.0, "base": figure["lugar"].get("base", 1.0),
                     **moods(figure["lugar"], second)})
    return rows


def wind_at(scene: dict, second: float) -> float:
    """Força do vento: 1 é o das outras cenas."""
    return glide(scene["vento"], second) if scene["vento"] else 1


def light_at(scene: dict, second: float) -> float:
    """Claridade de 0 a 1. Um número só para o quadro inteiro: não há lugar de onde ela venha."""
    return glide(scene["luz"]["quadros"], second) if scene["luz"] else 0


# altar: 11 pedras brutas em três fiadas. (centro x, base y, largura, altura), na altura do altar; y cresce para baixo
STONES = [(-.415, 0, .31, .35), (-.125, .010, .29, .33), (.150, 0, .28, .36), (.425, .008, .30, .34),
          (-.370, -.325, .29, .33), (-.095, -.315, .28, .35), (.170, -.335, .27, .32), (.410, -.320, .25, .33),
          (-.285, -.635, .32, .33), (.010, -.640, .30, .36), (.290, -.630, .29, .32)]


SWAP = .10  # metade do tempo, em segundos, em que a pedra passa de uma camada de papel a outra


def work(scene: dict, second: float, altar: dict, pile: dict, person: dict) -> dict:
    """Mãos, corpo e pedra de quem monta o altar. Tudo na altura do corpo, com o chão em y=0 e o altar em x positivo.

    Cada gesto tem o seu tempo: chegar, segurar, erguer, virar com a pedra junto ao peito, baixar e soltar.
    """
    plan, look = scene["obra"], scene["olhar"]

    def near(item, x, y):
        return (item["x"] + x * item["px"] - person["x"]) / person["px"] * look, (item["y"] + y * item["px"] - person["y"]) / person["px"]

    first, keys = len(STONES) - len(plan["pedras"]), []  # (t, x, y, abertura das mãos, inclina, abaixa, olha)
    for n, stone in enumerate(plan["pedras"]):
        cx, base, wide, tall = STONES[first + n]
        slot, done = near(altar, cx, base - tall / 2), stone["assenta_s"]
        grip = wide * altar["px"] / person["px"] / 2 - .012
        lean = .12 + max(0, slot[0] - .36) * .9
        if stone["pega_s"] is None:  # a cena abre com esta pedra já nas mãos, a caminho do altar
            keys.append((0, .13, -.52, grip, .05, .02, .6))
        else:
            take, t = near(pile, *PILE[stone["monte"]][:2]), stone["pega_s"]
            low = .10 + max(0, take[1] + .34) * 1.1
            keys += [(t - .16, *take, grip, -.24, low, -1), (t + .16, *take, grip, -.24, low, -1),
                     (t + .62, -.10, -.47, grip, -.07, .03, -.5), (t + .88, .10, -.53, grip, .03, .01, .4)]
        keys += [(done - .26, slot[0] - .02, slot[1] - .075, grip, lean * .92, .01, 1), (done, *slot, grip, lean, .03, 1), (done + .20, *slot, grip + .006, lean, .03, 1)]
        if n + 1 < len(plan["pedras"]):
            keys.append(((done + .20 + plan["pedras"][n + 1]["pega_s"] - .16) / 2, .02, -.47, .115, 0, .01, 0))
    end = plan["pedras"][-1]["assenta_s"] + .20
    keys += [(end + .85, .0, -.432, .146, 0, 0, 1), (end + 9, .0, -.432, .146, 0, 0, 1)]
    now = [glide([(k[0], k[i]) for k in keys], second) for i in range(1, 7)]
    # (instante da troca, começo da passagem): só enquanto a mão segura a pedra parada
    events = [(q["pega_s"], q["pega_s"] - SWAP) for q in plan["pedras"] if q["pega_s"] is not None] + [(q["assenta_s"], q["assenta_s"]) for q in plan["pedras"]]
    swap = next(((e, begin) for e, begin in events if begin <= second < begin + 2 * SWAP), None)
    return {"mao": now[:2], "abre": now[2], "inclina": now[3], "abaixa": now[4], "olha": now[5], "pedra": in_hand(scene, second),
            "troca": None if swap is None else (swap[0], story.ease((second - swap[1]) / (2 * SWAP)))}


def in_hand(scene: dict, second: float) -> int | None:
    """Qual pedra está nas mãos."""
    plan = scene["obra"]["pedras"]
    return next((len(STONES) - len(plan) + n for n, q in enumerate(plan) if (q["pega_s"] or 0) <= second < q["assenta_s"]), None)


def bend(y: float, lean: float, low: float) -> tuple[float, float]:
    """Para onde vai um ponto do corpo na altura y: (desvio para o lado, nova altura).

    Os pés ficam; o quadril quase não sai do lugar; o tronco se curva a partir dele. Ao abaixar, quem encurta são as pernas.
    """
    h = max(0.0, -y)
    knee = min(1.0, h / .46)
    return lean * (1.30 * h * h - .15 * h), y + low * .755 * knee * knee * (3 - 2 * knee)


class Bent:
    """Contexto de desenho que curva cada ponto do corpo. Todo o resto passa direto."""

    def __init__(self, c, lean: float, low: float):
        self._c, self._lean, self._low = c, lean, low

    def __getattr__(self, name):
        return getattr(self._c, name)

    def _to(self, *flat):
        out = []
        for x, y in zip(flat[::2], flat[1::2]):
            side, tall = bend(y, self._lean, self._low)
            out += [x + side, tall]
        return out

    def move_to(self, *q): self._c.move_to(*self._to(*q))
    def line_to(self, *q): self._c.line_to(*self._to(*q))
    def curve_to(self, *q): self._c.curve_to(*self._to(*q))


# monte de onde saem as pedras: (centro x, meio y da que é levada ou base das outras, largura, altura), na altura do altar
PILE = [(-.04, -.440, .30, .36), (-.21, 0, .31, .30), (.12, .012, .32, .29)]


def things(scene: dict, view: View) -> list[dict]:
    """Objetos do mapa, em pontos da tela. (x, y) é o pé do objeto."""
    rows = []
    for item in scene["objetos"]:
        x, y = view.at(item["lon"], item["lat"])
        rows.append({**item, "x": x, "y": y, "px": item["altura_graus"] * view.scale(item["lon"], item["lat"]),
                     "vento": wind_at(scene, view.u * scene["cena_s"])})
    return rows


GROUND = .6  # parte do ciclo em que cada pé fica no chão: há sempre um instante com os dois apoiados


def tread(cycle: float) -> tuple[float, float, float]:
    """Passada inteira: (quanto o pé está à frente, quanto está erguido, inclinação em radianos).

    Pousa de calcanhar, assenta, ergue o calcanhar com a ponta no chão, passa baixo e chega de novo de calcanhar.
    Inclinação positiva ergue o calcanhar; negativa, a ponta. No chão, o pé recua exatamente o que o corpo avança.
    """
    c, reach = cycle % 1, 2 * GROUND
    if c < GROUND:
        return reach - 4 * c, 0.0, glide([(0, -.30), (.09, 0), (.34, 0), (GROUND, .72)], c)
    q = (c - GROUND) / (1 - GROUND)
    speed = -4 * (1 - GROUND)  # sai e chega na velocidade do chão, sem tranco
    ahead = (2 * q**3 - 3 * q**2 + 1) * -reach + (q**3 - 2 * q**2 + q) * speed + (-2 * q**3 + 3 * q**2) * reach + (q**3 - q**2) * speed
    return ahead, .045 * math.sin(math.pi * q)**1.2, glide([(0, .72), (.22, .80), (.62, .10), (1, -.30)], q)


def walkers(scene: dict, path: Path_, view: View) -> list[dict]:
    """Onde está cada figura e cada pé, em pontos da tela. Quem ainda não saiu de Ur não aparece."""
    if scene["figuras"][0]["lugar"]:
        return standing(scene, view)
    if scene["figuras"][0]["percurso"]:
        return arrivals(scene, path, view.u * scene["cena_s"])
    head, rows = min(glide(scene[k], view.u) for k in ("linha", "avanco")) * path.length, []
    for i, figure in enumerate(scene["figuras"]):
        gone = head - figure["atraso"] * path.length
        if gone < 0:
            continue
        lon, lat = path.at(gone)
        tall = scene["altura"] * figure["desenho"]["altura"]
        cycle = gone / (4 * STEP * tall) + i * .27
        feet = []
        for side in (0, .5):
            ahead, lift = foot(cycle + side)
            place = gone + ahead * STEP * tall
            lo, la = path.at(place)
            feet.append((*view.at(lo, la), lift, place))
        x, y = view.at(lon, lat)
        rows.append({**figure, "x": x, "y": y, "px": tall * view.scale(lon, lat), "pes": feet, "ciclo": cycle,
                     "surge": story.ease(gone / (.045 * path.length)) if i else 1.0})
    return rows


def tags(scene: dict, view: View, people: list[dict], second: float) -> list[dict]:
    """Etiqueta de cada figura: surge quando o nome é dito, some antes da faixa e não cobre a vizinha da frente."""
    size, rows = scene["etiquetas"]["corpo_px"], []
    for w in people:
        wide, tall = len(w["nome"]) * size * .52 + 28, size * 1.02
        x, y = w["x"] + (40 if rows else 0), w["y"] - w["px"] * 1.10 - 10  # y é a base
        if rows:
            ahead = rows[-1]
            cross = max(0, ahead["x"] + ahead["largura"] / 2 + 6 - (x - wide / 2))
            x += cross * story.ease((tall + 26 - (y - ahead["y"])) / 28)  # vale também com a da frente apagada: não salta quando ela volta
        seen = story.ease((second - w["dita_s"] + .05) / .3) * story.ease((y - tall - view.top - 2) / 26)
        rows.append({"id": w["id"], "nome": w["nome"], "x": x, "y": y, "largura": wide, "altura": tall, "visivel": seen, "cor": w["desenho"]["cor"],
                     "cabeca": (w["x"], w["y"] - w["px"] * .99)})
    return rows


def check(scene: dict) -> list[str]:
    """Erros de tempo e posição, quadro a quadro. Vazio não quer dizer cena bonita."""
    errors, path, fps = [], Path_(scene), scene["video"]["fps"]
    west, east, south, north = scene["mapa"]["limites"]
    zone, band = captions.layout(*(scene["video"][k] for k in ("largura", "altura"))), scene["faixa"]
    caption_top, caption_end = zone["bottom"] - round(zone["size"] * 1.35), scene["legenda"][-1][1] / 1000
    if len(scene["legenda"]) and any(len(t.split()) > zone["words"] for _, _, t in scene["legenda"]):
        errors.append("legenda com palavras demais")
    if any(abs(glide(scene[who], t) - scene["rota_do_manifesto"][end]) > 1e-9
           for who in ("linha", "avanco") for t, end in ((0, "de"), (1, "ate"))):
        errors.append("a rota difere do manifesto dentro da cena")
    for a, b in zip(scene["avisos"], scene["avisos"][1:]):
        if b["entra"] < a["sai"]:
            errors.append("dois avisos ao mesmo tempo")
    for notice in scene["avisos"]:
        rate = len(" ".join(notice["linhas"])) / (notice["sai"] - notice["entra"] - band["transicao_s"])
        if rate > 15:
            errors.append(f"aviso {notice['id']} rápido demais: {rate:.1f} caracteres por segundo")
    named = next((f["dita_s"] for f in scene["figuras"] if f["id"] == "abrao"), None)
    if scene["avisos"] and named is not None and scene["avisos"][-1]["entra"] > named + 1 / fps:
        errors.append("o aviso do nome entra depois da primeira menção")
    zone_top = zone["bottom"] - zone["band"]
    for n in range(scene["quadros"]):
        view = View(scene, n / fps)
        cast, objects = walkers(scene, path, view), things(scene, view)
        for item in objects:
            half = item["largura"] / 2 * item["px"]
            if item["y"] > zone_top or item["y"] - item["px"] < view.top or item["x"] - half < 0 or item["x"] + half > view.size[0]:
                errors.append(f"{item['id']} cortado ou na zona da legenda em {n / fps:.2f} s ({item['x']:.0f}, {item['y']:.0f})")
        if any(not (west < lo < east and south < la < north) for lo, la in view.corners()):
            errors.append(f"a câmera sai do mapa em {n / fps:.2f} s")
            break
        floor = caption_top if n / fps < caption_end else view.size[1]
        for label in scene["rotulos"]:
            if view.u < label["entra_t"]:
                continue
            x, y = view.at(label["lon"], label["lat"])
            y += label.get("desce_px", 0)
            name, size = scene["lugares"][label["lugar"]]["nome"], label["corpo_px"]
            wide = len(name) * (size * .62 + label.get("espaco_px", 2))  # folga: nenhuma letra passa disso
            left, right = {"direita": (x - 16, x + 26 + wide), "esquerda": (x - 26 - wide, x + 16)}.get(
                label.get("lado"), (x - wide / 2, x + wide / 2))
            if left < 24 or right > view.size[0] - 24 or y - size < view.top or y + size * .4 > floor:
                errors.append(f"nome {name} cortado ou coberto em {n / fps:.2f} s ({x:.0f}, {y:.0f})")
            if objects and scene["lugares"][label["lugar"]]["tipo"] == "ponto" and view.at(label["lon"], label["lat"])[1] + 19 > zone_top:
                errors.append(f"ponto {name} na zona da legenda em {n / fps:.2f} s")
            bodies = [(w["nome"], w["x"], .17 * w["px"], w["y"], w["px"]) for w in cast]
            bodies += [(o["id"], o["x"], o["largura"] / 2 * o["px"], o["y"], o["px"]) for o in objects]
            for who, bx, half, by, tall in bodies if objects and not label.get("sem_nome") else ():
                if bx + half > left and bx - half < right and by > y - size * .5 and by - tall < y + size * .35:
                    errors.append(f"{who} cobre o nome {name} em {n / fps:.2f} s")
        for item in objects:
            if item["id"] == "cidade" and any(w["y"] - w["px"] < item["y"] and abs(w["x"] - item["x"]) < .17 * w["px"] + item["largura"] / 2 * item["px"] - 8 for w in cast):
                errors.append(f"alguém cobre a cidade em {n / fps:.2f} s")
        for w in cast:
            if w["x"] - .3 * w["px"] < 0 or w["x"] + .3 * w["px"] > view.size[0] or w["y"] - 1.06 * w["px"] < view.top or w["y"] > floor:
                errors.append(f"{w['nome']} fora da área livre em {n / fps:.2f} s ({w['x']:.0f}, {w['y']:.0f})")
    if scene["etiquetas"]:
        shown = []
        for n in range(scene["quadros"]):
            view = View(scene, n / fps)
            people = walkers(scene, path, view)
            shown.append([t for t in tags(scene, view, people, n / fps) if t["visivel"] > .5])
            for t, w in ((t, w) for t in shown[-1] for w in people):
                face = w["x"] + .05 * w["px"] * scene["olhar"], w["y"] - .91 * w["px"]
                if abs(face[0] - t["x"]) < t["largura"] / 2 + .05 * w["px"] and t["y"] - t["altura"] < face[1] < t["y"] + .04 * w["px"]:
                    errors.append(f"etiqueta de {t['nome']} cobre o rosto de {w['nome']} em {n / fps:.2f} s")
            for a, b in zip(shown[-1], shown[-1][1:]):
                across = a["x"] + a["largura"] / 2 - (b["x"] - b["largura"] / 2)
                if across > 6 and a["altura"] - abs(b["y"] - a["y"]) > 6:
                    errors.append(f"etiquetas de {a['nome']} e {b['nome']} se cobrem em {n / fps:.2f} s")
        for figure in scene["figuras"]:
            best = run = 0
            for row in shown:
                run = run + 1 if any(t["id"] == figure["id"] for t in row) else 0
                best = max(best, run)
            if best < 2 * fps:
                errors.append(f"etiqueta de {figure['nome']} visível por só {best / fps:.1f} s")
    for item in scene["objetos"]:
        place = scene["lugares"][item["junto_de"]]
        gap = math.hypot((item["lon"] - place["lon"]) * math.cos(math.radians(scene["mapa"]["lat_ref"])), item["lat"] - place["lat"])
        if gap > item.get("longe_ate", item["altura_graus"] / 4):
            errors.append(f"{item['id']} longe de {place['nome']}: {gap:.2f} grau")
    for figure in scene["figuras"]:
        if figure["percurso"] and figure["percurso"]["para_s"] > scene["cena_s"] - .3:
            errors.append(f"{figure['nome']} não termina de parar dentro da cena")
    if scene["luz"]:
        steps = [light_at(scene, n / fps) for n in range(scene["quadros"])]
        if steps[0] > .02 or steps[-1] > .02 or max(abs(b - a) for a, b in zip(steps, steps[1:])) > .05:
            errors.append("a claridade pisca ou não volta ao normal no fim")
    if scene["obra"]:
        done = scene["obra"]["pedras"][-1]["assenta_s"]
        spoken = scene["cena_s"] - scene["obra"]["pausa_s"]
        if not spoken - .4 <= done <= spoken:
            errors.append(f"o altar fica pronto em {done:.2f} s, longe da última palavra ({spoken:.2f} s)")
    first, second = (walkers(scene, path, View(scene, n / fps)) for n in (0, 1))
    if not first or (first[0]["x"], first[0]["px"]) == (second[0]["x"], second[0]["px"]):
        errors.append("a cena não se move no primeiro quadro")
    return list(dict.fromkeys(errors))


# ---------------------------------------------------------------- desenho

class Atlas:
    """Mapa e figuras no estilo do G0. Reaproveita base.py: ruído de papel, letras, camadas e leitura do mapa."""

    def __init__(self, scene: dict, folder: Path):
        import cairocffi
        import cv2
        import numpy as np
        spec = importlib.util.spec_from_file_location("g0_base", G0)
        self.g0 = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.g0)
        self.np, self.cv, self.cr, self.scene, self.folder = np, cv2, cairocffi, scene, folder
        self.sc, self.it, self.sans = (str(folder / "f" / n) for n in ("fellsc.ttf", "fellit.ttf", "ale.ttf"))
        self.w, self.h = scene["video"]["largura"], scene["video"]["altura"]
        self.k = scene["mapa"]["px_por_grau"]
        self.mw, self.mh = story.map_size(scene["mapa"])
        self.path, self.cache = Path_(scene), {}
        yy, xx = np.mgrid[0:self.h, 0:self.w].astype(np.float32)
        shade = 1 - .62 * np.clip(((xx / self.w - .5)**2 * 1.1 + (yy / self.h - .5)**2) * 1.7, 0, 1)**1.25
        self.vignette = (shade * 256).astype(np.uint16)[..., None]
        self.stripes = [self._notice(n["linhas"]) for n in scene["avisos"]]
        zone = captions.layout(self.w, self.h)
        self.caption_y = zone["bottom"] - zone["band"]
        self.caps = [(a / 1000, b / 1000, self._caption(t, zone)) for a, b, t in scene["legenda"]]

    # mapa -------------------------------------------------

    def px(self, lon, lat):
        west, _, _, north = self.scene["mapa"]["limites"]
        return (lon - west) * math.cos(math.radians(self.scene["mapa"]["lat_ref"])) * self.k, (north - lat) * self.k

    def _layer(self, name):
        return json.loads((self.folder / "geo" / f"ne_10m_{name}.json").read_text(encoding="utf-8"))["features"]

    def _pixels(self, points):
        a = self.np.array([p[:2] for p in points], float)
        x, y = self.px(a[:, 0], a[:, 1])
        return self.np.stack([x, y], 1)

    def build(self) -> None:
        """Mapa antigo do G0, com área, rios, lagos e paisagem vindos dos dados."""
        np, cv, g0, w, h, k = self.np, self.cv, self.g0, self.mw, self.mh, self.scene["paisagem"].get("traco", STYLE)
        geo = self.scene["geografia"]
        grain = k * 1.125  # o G0 media o ruído em pontos do mapa de 800 por grau
        land = np.zeros((h, w), np.uint8)
        for f in self._layer("land"):
            for ring in g0.rings(f["geometry"]):
                a = self._pixels(ring)
                if a[:, 0].max() > -99 and a[:, 0].min() < w + 99 and a[:, 1].max() > -99 and a[:, 1].min() < h + 99:
                    cv.fillPoly(land, [np.clip(a, -30000, 30000).astype(np.int32)], 255)
        for f in self._layer("lakes"):
            if f["properties"].get("name") in geo["lagos_naturais"]:
                for ring in g0.rings(f["geometry"]):
                    cv.fillPoly(land, [np.clip(self._pixels(ring), -30000, 30000).astype(np.int32)], 0)
        land = cv.GaussianBlur(land, (0, 0), 2.6 * k)
        rough = (g0.noise(h, w, 46 * k, 4, 3) - .5) * 70
        land = ((land.astype(np.float32) + rough * ((land > 12) & (land < 243))) > 127).astype(np.uint8)
        del rough
        rivers = {}
        for f in self._layer("rivers_lake_centerlines"):
            name, g = f["properties"].get("name"), f["geometry"]
            if g and name in geo["rios"]:
                for part in ([g["coordinates"]] if g["type"] == "LineString" else g["coordinates"]):
                    rivers.setdefault(name, []).append(self._pixels(part))
        wet = np.full((h // 4 + 1, w // 4 + 1), 255, np.uint8)
        for name in self.scene["paisagem"]["verde_dos_rios"]:
            for a in rivers.get(name, []):
                cv.polylines(wet, [(a / 4).astype(np.int32)], False, 0, 3)
        far = cv.resize(cv.distanceTransform(wet, 2, 5), (w, h), interpolation=cv.INTER_LINEAR) * 4 / k
        big, fine = g0.noise(h, w, 420 * grain, 1, 6)[..., None], g0.noise(h, w, 9 * grain, 2, 2)[..., None]
        dl = cv.distanceTransform(land, 2, 5) / k
        ground = np.array([226, 200, 150], np.float32) * (.86 + .22 * big) * (.965 + .07 * fine)
        ground -= np.exp(-dl / 16)[..., None] * np.array([26, 42, 52], np.float32)
        ground -= np.exp(-(far / 46)**2)[..., None] * np.array([58, 26, 40], np.float32) * (.75 + .5 * big)
        ds = cv.distanceTransform(1 - land, 2, 5) / k
        wob = ds + (g0.noise(h, w, 60 * k, 9, 3) - .5) * 5
        water = np.array([38, 92, 104], np.float32) * (.80 + .42 * big) * (.96 + .08 * fine)
        water += np.exp(-ds / 22)[..., None] * np.array([74, 84, 62], np.float32)
        band = np.abs(((wob / (6 + wob * .055)) % 1) - .5)
        line = (np.clip((band - .36) * 9, 0, 1) * np.clip(1 - wob / 170, 0, 1) * (wob > 3))[..., None]
        del band, wob, ds, big, fine
        water = water * (1 - .55 * line) + np.array([206, 214, 186], np.float32) * .55 * line
        del line
        full = np.clip(np.where(land[..., None] > 0, ground, water), 0, 255).astype(np.uint8)
        del ground, water
        _, c, ink = g0.surf(w, h)
        self._rivers(c, rivers, k)
        self._landscape(c, land, dl, far, k)
        self._coast(c, land, k)
        full = g0.over(full, ink)
        flow = [a.tolist() for n in self.scene["paisagem"].get("rios_em_destaque", EUPHRATES) for a in rivers.get(n, [])]
        np.savez(self.saved(".npz"), a=full, l=land)
        self.saved("-rio.json").write_text(json.dumps(flow))

    def saved(self, end: str) -> Path:
        """Mapa pronto em disco. O nome muda quando os dados do mapa mudam: nunca reusa um mapa velho."""
        view = self.scene["paisagem"]
        names = view.get("nomes", self.scene["rotulos"])
        key = json.dumps([self.scene["mapa"], self.scene["geografia"], view, names, self.scene["rota"]], sort_keys=True, ensure_ascii=False)
        return self.folder / "geo" / f"{self.scene['mapa_nome']}-{hashlib.sha256(key.encode()).hexdigest()[:10]}{end}"

    def _rivers(self, c, rivers, k):
        c.set_line_cap(1)
        c.set_line_join(1)
        for name, parts in sorted(rivers.items()):
            size = 1.45 if name in [*self.scene["paisagem"].get("rios_em_destaque", EUPHRATES), "Shatt al Arab"] else .85
            for wide, colour in ((13 * k, self.g0.INK + (.8,)), (9 * k, (.20, .42, .45, 1)), (2 * k, (.75, .82, .72, .7))):
                for part in parts:
                    c.new_path()
                    for x, y in part:
                        c.line_to(x, y)
                    c.set_source_rgba(*colour)
                    c.set_line_width(wide * size)
                    c.stroke()

    def _coast(self, c, land, k):
        found, _ = self.cv.findContours(land, self.cv.RETR_LIST, self.cv.CHAIN_APPROX_NONE)
        for q in found:
            if len(q) < 60:
                continue
            pen = False
            c.new_path()
            for x, y in self.np.vstack([q[::3, 0], q[:1, 0]]):
                inside = 6 < x < self.mw - 7 and 6 < y < self.mh - 7
                if inside:
                    (c.line_to if pen else c.move_to)(x, y)
                pen = inside
            c.set_source_rgba(*self.g0.INK, 1)
            c.set_line_width(4.2 * k)
            c.stroke()

    def _landscape(self, c, land, dl, far, k):
        """Montes, dunas e palmeiras do G0, nas zonas dos dados, longe da rota, dos rios e dos nomes."""
        import random
        view, rnd, marks = self.scene["paisagem"], random.Random(self.scene["paisagem"]["semente"]), []
        route = [self.px(*p) for p in self.path.points]
        names = [(*self.px(q["lon"], q["lat"]), len(self.scene["lugares"][q["lugar"]]["nome"]) * q["corpo_px"] * .62 + 40, q.get("lado"))
                 for q in view.get("nomes", self.scene["rotulos"])]
        clear = [(*self.px(lon, lat), size * self.k) for lon, lat, size in view.get("livres", [])]
        for zone in view["zonas"]:
            (w0, w1), (s0, s1) = zone["lon"], zone["lat"]
            size = zone["corpo"] * k
            for _ in range(zone["n"]):
                lat = rnd.uniform(s0, s1)
                x, y = self.px(rnd.uniform(w0, w1) + zone.get("puxa", 0) * (lat - s0), lat)
                s = size * rnd.uniform(.7, 1.25)
                if not (0 <= x < self.mw and 0 <= y < self.mh) or not land[int(y), int(x)] or dl[int(y), int(x)] < 34:
                    continue
                if far[int(y), int(x)] < (20 if zone["tipo"] == "palmeira" else 44):
                    continue
                if min(math.hypot(x - a, y - b) for a, b in route) < view["livre_da_rota_graus"] * self.k * (.8 if zone["tipo"] == "palmeira" else 1.3):
                    continue
                if any(math.hypot(x - a, y - b) < size_ for a, b, size_ in clear):
                    continue
                if any((x - a) > (-wide * (1 if side == "esquerda" else .5 if side is None else .1)) * 1.9
                       and (x - a) < (wide * (1 if side == "direita" else .5 if side is None else .1)) * 1.9 and abs(y - b) < 95 * k
                       for a, b, wide, side in names):
                    continue
                if zone["tipo"] == "monte" and any(q[2] == "monte" and abs(q[1] - x) < s * 1.25 and abs(q[0] - y) < s * .55 for q in marks):
                    continue
                marks.append((y, x, zone["tipo"], s))
        for y, x, kind, s in sorted(marks):
            {"monte": self._hill, "duna": self._dune, "palmeira": self._palm}[kind](c, x, y, s, k, rnd)

    def _hill(self, c, x, y, s, k, rnd):
        j, w, ink = [rnd.uniform(-.09, .09) for _ in range(8)], s * 1.25, self.g0.INK
        ridge = [(-1, 0), (-.72, -.26 + j[0]), (-.55, -.30 + j[1]), (-.34, -.72 + j[2]), (-.20, -.66 + j[3]), (-.02, -1 + j[4]),
                 (.14, -.80 + j[5]), (.27, -.84 + j[6]), (.50, -.42 + j[7]), (.66, -.40), (1.05, 0)]
        q = [(x + u * w, y + v * s * .95) for u, v in ridge]
        c.move_to(*q[0])
        for a, b in zip(q, q[1:]):
            c.curve_to(a[0] + (b[0] - a[0]) * .5, a[1] + (b[1] - a[1]) * .25, a[0] + (b[0] - a[0]) * .6, a[1] + (b[1] - a[1]) * .85, *b)
        c.curve_to(x + w * .4, y + s * .1, x - w * .4, y + s * .1, *q[0])
        c.close_path()
        c.set_source_rgba(.73, .60, .42, 1)
        c.fill_preserve()
        c.set_source_rgba(*ink, .9)
        c.set_line_width(2.2 * k)
        c.stroke()
        for (u0, v0), size in ((ridge[3], .5), (ridge[5], .85), (ridge[7], .6)):
            for n in range(6):
                u = n / 6
                a, b = x + (u0 + u * .26) * w, y + (v0 + u * .42 + .04) * s * .95
                c.set_source_rgba(.33, .20, .14, .75)
                c.set_line_width(1.9 * k)
                c.move_to(a, b)
                c.curve_to(a + w * .02, b + s * size * .2, a + w * .05, b + s * size * .3, a + w * .07, min(y, b + s * size * (.62 - u * .4)))
                c.stroke()

    def _dune(self, c, x, y, s, k, rnd):
        c.set_source_rgba(*self.g0.INK, .45)
        c.set_line_width(1.8 * k)
        c.move_to(x - s, y)
        c.curve_to(x - s * .4, y - s * .42, x + s * .2, y - s * .42, x + s, y)
        c.stroke()
        for q in range(5):
            c.arc(x + (q - 2) * s * .3, y + s * .16, 1.2 * k, 0, 7)
            c.fill()

    def _palm(self, c, x, y, s, k, rnd):
        c.set_source_rgba(.20, .25, .12, .85)
        c.set_line_width(2 * k)
        c.move_to(x, y)
        c.curve_to(x + s * .1, y - s * .5, x, y - s * .9, x + s * .1, y - s * 1.4)
        c.stroke()
        for q in range(6):
            a = math.pi * (1 + q / 5)
            u, v = math.cos(a) * s, math.sin(a) * s
            c.move_to(x + s * .1, y - s * 1.4)
            c.curve_to(x + s * .1 + u * .4, y - s * 1.4 + v * .5, x + s * .1 + u * .7, y - s * 1.4 + v * .35, x + s * .1 + u * .85, y - s * 1.1 + v * .1)
            c.stroke()

    def ready(self) -> None:
        if "a" in self.cache:
            return
        target = self.saved(".npz")
        if not target.exists():
            self.build()
        with self.np.load(target) as z:
            self.cache["a"], self.cache["l"] = z["a"], z["l"]
        self.cache["rio"] = [self.np.array(a) for a in json.loads(self.saved("-rio.json").read_text())]
        rg, sea, spots = self.np.random.default_rng(8), self.cache["l"], []
        for _ in range(60000):  # ondas só onde há água larga; um mapa sem mar fica sem ondas
            if len(spots) == 520:
                break
            x, y = rg.uniform(0, self.mw - 1), rg.uniform(0, self.mh - 1)
            near = sea[max(0, int(y) - 30):int(y) + 31, max(0, int(x) - 45):int(x) + 46]
            if not near.any():
                spots.append((x, y, rg.random()))
        self.cache["ondas"] = spots

    # quadro -----------------------------------------------

    def matrix(self, view: View):
        """Ponto do mapa para ponto da tela; mesma conta de View.at."""
        np, cam = self.np, view.cam
        w, (cx, cy) = cam["largura"] * self.k, self.px(cam["lon"], cam["lat"])
        ct, st, cr, sr = math.cos(cam["inclinacao"]), math.sin(cam["inclinacao"]), math.cos(cam["giro"]), math.sin(cam["giro"])
        f, yc = story.DEPTH * self.w, self.h * cam["alvo_y"]
        a = np.array([[cr / w, -sr / w, -(cr * cx - sr * cy) / w], [sr / w, cr / w, -(sr * cx + cr * cy) / w], [0, 0, 1]])
        return np.array([[f, -self.w / 2 * st, self.w / 2 * story.DEPTH], [0, f * ct - yc * st, yc * story.DEPTH], [0, -st, story.DEPTH]]) @ a

    def frame(self, second: float):
        self.ready()
        np, cv, g0, w, h = self.np, self.cv, self.g0, self.w, self.h
        view = View(self.scene, second)
        m = self.matrix(view)
        image = cv.resize(cv.warpPerspective(self.cache["a"], np.diag([2., 2, 1]) @ m, (2 * w, 2 * h), flags=cv.INTER_LINEAR,
                                             borderMode=cv.BORDER_REFLECT), (w, h), interpolation=cv.INTER_AREA)
        _, c, layer = g0.surf(w, h)
        self._water(c, m, second)
        for o in things(self.scene, view):
            if o["id"] == "cidade":
                self._city(c, o)
        if not self.scene["rota_oculta"]:
            self._route(c, view)
        self._names(c, view)
        image = g0.over(image, layer)
        people = walkers(self.scene, self.path, view)
        objects = things(self.scene, view)
        for p in people:
            p["vento"] = wind_at(self.scene, second)
            if self.scene["obra"]:
                by = {o["id"]: o for o in objects}
                p["gesto"] = {**work(self.scene, second, by["altar"], by["pedras_soltas"], p), "altar_px": by["altar"]["px"], "corpo_px": p["px"]}
        cast = sorted([(p["y"], "pessoa", p) for p in people] + [(0 if o.get("atras_das_figuras") else o["y"], o["id"], o) for o in objects if o["id"] != "cidade"], key=lambda q: q[0])
        alone = self.scene["vista"] != "perfil" or any("some" in p for p in people)  # de frente, os braços se encostam: cada pessoa com a sua borda

        def group_gone(p, kind):
            return p.get("some", 0) if kind == "pessoa" else 0

        def paint(image, stones):
            """Desenha todos. `stones` é o instante que vale para saber onde está cada pedra."""
            for (kind, _), group in itertools.groupby(cast, key=lambda q: (q[1], alone and q[2]["id"])):  # borda de papel por grupo
                _, c, layer = g0.surf(w, h)
                for _, _, p in group:
                    if kind == "pessoa":
                        if self.scene["obra"]:
                            p["gesto"]["pedra"] = in_hand(self.scene, stones)
                        (self._figure_round if "corpo" in p else self._figure if self.scene["vista"] == "perfil" else self._figure_front)(c, p, second)
                    elif kind == "carvalho":
                        self._oak(c, p, second)
                    else:
                        {"altar": self._altar, "pedras_soltas": self._pile}[kind](c, p, stones)
                gone = group_gone(p, kind)
                if gone >= 1:
                    continue
                if gone > 0:  # primeiro perde a cor; depois some do papel
                    grey = np.clip(layer[..., :3].astype(np.float32) @ np.array([.12, .58, .30], np.float32), 0, 255)[..., None] * np.array([.80, .92, 1.0], np.float32)
                    pale = min(1, gone / .5)
                    layer[..., :3] = np.clip(layer[..., :3] * (1 - pale) + np.minimum(255, grey * 1.35 + layer[..., 3:] * .10) * pale, 0, layer[..., 3:]).astype(np.uint8)
                    image = cv.addWeighted(self._cutout(image, layer, 5), 1 - story.ease((gone - .42) / .58), image, story.ease((gone - .42) / .58), 0)
                else:
                    image = self._cutout(image, layer, 5)
            return image

        swap = next((p["gesto"]["troca"] for p in people if p.get("gesto")), None)
        if swap:  # a pedra está parada: só a borda e a sombra mudam de camada, sem estalo
            image = cv.addWeighted(paint(image, swap[0] - 1e-6), 1 - swap[1], paint(image, swap[0] + 1e-6), swap[1], 0)
        else:
            image = paint(image, second)
        if self.scene["obra"] or self.scene["folhas_soltas"]:
            _, c, layer = g0.surf(w, h)
            for o in objects:
                if o["id"] == "altar":
                    self._dust(c, o, second)
                if o["id"] == "carvalho":
                    self._loose_leaves(c, o, second)
            image = g0.over(image, layer)
        if self.scene["poeira"]:
            _, c, layer = g0.surf(w, h)
            self._drift(c, view, second)
            image = g0.over(image, cv.resize(cv.GaussianBlur(cv.resize(layer, (w // 4, h // 4), interpolation=cv.INTER_AREA), (0, 0), 2.2), (w, h), interpolation=cv.INTER_LINEAR))
        glow = light_at(self.scene, second)
        if glow > 0:  # o quadro inteiro clareia por igual: some a sombra das bordas e todo ponto sobe na mesma conta
            shade = (256 - (256 - self.vignette.astype(np.float32)) * (1 - glow)).astype(np.uint16)
            image = ((image.astype(np.uint16) * shade) >> 8).astype(np.uint8)
            tone = np.arange(256, dtype=np.float32)[:, None]
            image = cv.LUT(image, np.clip(tone + (255 - tone) * glow * np.array(self.scene["luz"]["clareia"], np.float32), 0, 255).astype(np.uint8)[:, None])
        else:
            image = ((image.astype(np.uint16) * self.vignette) >> 8).astype(np.uint8)
        if self.scene["etiquetas"]:
            _, c, layer = g0.surf(w, h)
            for t in tags(self.scene, view, people, second):
                self._tag(c, t)
            image = g0.over(image, layer)
        return self._screen_text(image, second, view.top)

    def _water(self, c, m, second):
        def to(x, y):
            q = m @ self.np.array([x, y, 1.])
            return q[0] / q[2], q[1] / q[2], story.DEPTH / q[2]
        c.set_line_cap(1)
        for x, y, phase in self.cache["ondas"]:
            p = (phase + second * .42) % 1
            a, b, z = to(x - (p - .5) * 34, y)
            if not (-50 < a < self.w + 50 and -50 < b < self.h + 50):
                continue
            q = 13 * z
            c.set_source_rgba(.95, .93, .80, math.sin(p * math.pi) * .75)
            c.set_line_width(3)
            c.move_to(a - q, b)
            c.curve_to(a - q * .6, b - q * .42, a - q * .3, b - q * .34, a, b)
            c.curve_to(a + q * .3, b + q * .3, a + q * .6, b + q * .16, a + q, b - q * .16)
            c.stroke()
        c.set_source_rgba(.93, .96, .86, .85)  # brilho que desce o Eufrates
        c.set_line_width(2.8)
        c.set_dash([16, 46], -second * 42)
        for part in self.cache["rio"]:
            c.new_path()
            for x, y in part:
                c.line_to(*to(x, y)[:2])
            c.stroke()
        c.set_dash([])

    def _route(self, c, view):
        end, n = glide(self.scene["linha"], view.u) * self.path.length, 160
        dots = [view.at(*self.path.at(end * i / n)) for i in range(n + 1)]
        c.set_line_cap(1)
        c.set_line_join(1)
        for wide, colour in ((22, (.98, .93, .80, .88)), (11.5, (.80, .44, .06, 1))):
            c.new_path()
            for x, y in dots:
                c.line_to(x, y)
            c.set_source_rgba(*colour)
            c.set_line_width(wide)
            c.set_dash([24, 26] if wide < 20 else [])
            c.stroke()
        c.set_dash([])

    def _names(self, c, view):
        for q in self.scene["rotulos"]:
            seen = story.ease((view.u - q["entra_t"]) / .06) if q["entra_t"] else 1
            if seen <= 0:
                continue
            place, (x, y) = self.scene["lugares"][q["lugar"]], view.at(q["lon"], q["lat"])
            halo, ink = (.96, .88, .70, .88 * seen), self.g0.INK + (seen,)
            font, space = self.it if q.get("italico") else self.sc, q.get("espaco_px", 2)
            if place["tipo"] == "ponto":
                for r, colour in ((19, (.98, .93, .80, seen)), (12, (.66, .16, .10, seen))):
                    c.arc(x, y, r, 0, 7)
                    c.set_source_rgba(*colour)
                    c.fill()
                if q.get("sem_nome"):
                    continue
                side = 1 if q["lado"] == "direita" else -1
                self.g0.text(c, place["nome"], x + 30 * side, y + q.get("desce_px", 0) + q["corpo_px"] * .32, font, q["corpo_px"], ink, space, 0, 0 if side > 0 else 1, halo)
            else:
                self.g0.text(c, place["nome"], x, y + q["corpo_px"] * .3, font, q["corpo_px"], ink, space, q.get("giro", 0), .5, halo)

    def _cutout(self, image, layer, edge):
        """Recorte de papel do G0: borda creme e sombra macia."""
        np, cv = self.np, self.cv
        alpha = layer[..., 3]
        ys, xs = np.where(alpha[::4, ::4] > 0)
        if not len(ys):
            return image
        y0, y1 = max(0, ys.min() * 4 - 60), min(self.h, ys.max() * 4 + 70)
        x0, x1 = max(0, xs.min() * 4 - 60), min(self.w, xs.max() * 4 + 80)
        a = alpha[y0:y1, x0:x1]
        paper = cv.GaussianBlur(cv.dilate(a, cv.getStructuringElement(cv.MORPH_ELLIPSE, (2 * edge + 1,) * 2)), (0, 0), 1.0)
        shade = cv.warpAffine(paper, np.float32([[1, 0, 14], [0, 1, 15]]), (a.shape[1], a.shape[0]))
        shade = cv.GaussianBlur(shade, (0, 0), 9)[..., None].astype(np.float32) / 255 * .55
        d = paper[..., None].astype(np.float32) / 255
        part = image[y0:y1, x0:x1].astype(np.float32) * (1 - shade) * (1 - d) + np.array([247, 236, 208], np.float32) * d
        image = image.copy()
        image[y0:y1, x0:x1] = self.g0.over(part.astype(np.uint8), layer[y0:y1, x0:x1])
        return image

    # figuras ----------------------------------------------

    def _blend(self, c, x0, y0, x1, y1, *stops):
        g = self.cr.LinearGradient(x0, y0, x1, y1)
        for s in stops:
            g.add_color_stop_rgba(*s)
        c.set_source(g)

    def _figure(self, c, p, second):
        """Pessoa andando de lado. O desenho olha para a direita (x positivo) e é espelhado; o chão é y=0."""
        look, d, size = self.scene["olhar"], p["desenho"], p["px"]

        def tone(colour, k, a=1.0):
            return tuple(min(1, v * k) for v in colour) + (a,)

        def fold(x0, y0, x1, y1, wide, bend=0.0):
            c.move_to(x0, y0)
            c.curve_to(x0 + bend, y0 + (y1 - y0) * .35, x1 - bend * .5, y0 + (y1 - y0) * .7, x1 + wide, y1)
            c.line_to(x1 - wide, y1)
            c.curve_to(x1 - wide - bend * .5, y0 + (y1 - y0) * .7, x0 + bend, y0 + (y1 - y0) * .35, x0, y0)
            c.fill()

        feet = [((fx - p["x"]) / size * look, (fy - p["y"]) / size - lift) for fx, fy, lift, _ in p["pes"]]
        turn = 2 * math.pi * p["ciclo"]
        still = p.get("para", 0)  # 1 = parado: braços soltos e só respiração, sem passo
        bob = (.013 * math.cos(2 * turn) + .004) * (1 - still) + still * .004 * math.sin(second * 1.9 + p["atraso"] * 60)
        blow = p.get("vento", 1)
        wind = lambda n, a: a * blow * math.sin(second * 3.1 + n + p["atraso"] * 40) + a * (blow - 1) * 4 * look  # noqa: E731
        coat, skin, lean = d["cor"], (.56, .37, .23), d["curvado"]
        (back, back_y), (front, front_y) = min(feet), max(feet)
        c.save()
        c.translate(p["x"], p["y"])
        c.scale(size * look, size * max(.02, p["surge"]))
        c.set_line_cap(1)
        c.set_line_join(1)
        whole = self.scene["passo"] == 2
        if whole:
            for n, (fx, fy) in reversed(list(enumerate(feet))):  # a perna de lá primeiro
                self._foot(c, fx, fy, p["inclina_pe"][n] if "inclina_pe" in p else 0, skin, .66 if n else 1)
        for n, (fx, fy) in enumerate(feet if not whole else ()):  # pernas e sandálias; a de trás mais escura
            dark = .62 if n else 1
            c.set_source_rgba(*tone(skin, dark))
            c.set_line_width(.05)
            c.move_to(fx * .45, -.30)
            c.line_to(fx - .012, fy - .035)
            c.stroke()
            c.set_source_rgba(.20 * dark, .11 * dark, .06 * dark, 1)
            c.set_line_width(.036)
            c.move_to(fx - .035, fy - .014)
            c.line_to(fx + .055, fy - .014)
            c.stroke()
            c.set_line_width(.014)
            c.move_to(fx - .03, fy - .06)
            c.line_to(fx + .015, fy - .055)
            c.stroke()
        c.translate(0, bob)
        swing = .42 * math.sin(turn) * (1 - still) + still * (.10 + .03 * math.sin(second * 1.6 + p["atraso"] * 50))

        def arm(angle, dark):
            x, y = lean * .6 - .01, -.735
            a, b = angle, angle + .35
            ex, ey = x + math.sin(a) * .16, y + math.cos(a) * .16
            hx, hy = ex + math.sin(b) * .15, ey + math.cos(b) * .15
            c.set_source_rgba(*tone(skin, dark))
            c.arc(hx, hy, .024, 0, 7)
            c.fill()
            c.set_source_rgba(*tone(coat, 1.32 * dark))
            c.set_line_width(.074)
            c.move_to(x, y)
            c.line_to(ex, ey)
            c.line_to(hx - math.sin(b) * .03, hy - math.cos(b) * .03)
            c.stroke()
            return hx, hy

        arm(-swing, .55)

        def robe(colour, hem, room, light):
            """Manto preso nos ombros; a barra acompanha o pé da frente e o de trás."""
            if whole:  # o pano acompanha menos o pé: balança em vez de abrir e fechar
                b, f = back * room * .66 - .088, front * room * .66 + .084
            else:
                b, f = back * room - .075, front * room + .07
            c.move_to(lean + .035, -.845)
            c.curve_to(lean - .06, -.835, lean - .115, -.80, lean * .8 - .115, -.72)
            c.curve_to(-.13, -.58, -.105, -.48, -.115, -.42)
            tied = .35 if whole else .9
            hb, hf = hem + min(0, back_y) * tied, hem + front_y * tied  # a barra sobe com o terreno e com o pé
            c.curve_to(-.14, -.30, b, -.22, b + wind(1, .008), hb + .012)
            c.curve_to(b * .4, hb + .035, f * .4, hf + .03, f + wind(2, .005), hf - .004)
            c.curve_to(f, -.22, .115, -.32, .10, -.44)
            c.curve_to(.095, -.55, lean + .125, -.66, lean + .095, -.76)
            c.curve_to(lean + .09, -.81, lean + .07, -.84, lean + .035, -.845)
            c.close_path()
            self._blend(c, -.16, 0, .15, 0, (0, *tone(colour, light * .62)), (.45, *tone(colour, light)), (.8, *tone(colour, light * 1.18)), (1, *tone(colour, light * 1.6)))
            c.fill_preserve()
            self._blend(c, 0, -.6, 0, 0, (0, 0, 0, 0, 0), (1, .02, .01, .03, .38))
            c.fill()
            c.set_source_rgba(.03, .01, .03, .42)
            fold(-.045, -.43, b * .72, hb, .017, .01)
            fold(.0, -.42, (b + f) * .32, (hb + hf) / 2 + .01, .016, -.02)
            fold(.05, -.43, f * .62, hf, .015, .015)
            fold(lean - .03, -.78, -.03, -.47, .012, .03)
            c.set_source_rgba(*tone(colour, light * 2.0, .5))
            fold(.03, -.42, f * .82, hf, .010, .01)
            fold(-.02, -.42, b * .40, hb, .009, .01)

        if d.get("tunica"):  # Ló: túnica clara, com o manto por cima até o joelho
            robe(d["tunica"], -.105, .86, 1.0)
            robe(coat, -.33, .55, 1.6)
        else:
            robe(coat, -.10, .92, 1.42)
        c.set_source_rgba(*d["faixa"], 1)
        c.set_line_width(.034)
        c.move_to(-.108, -.462)
        c.curve_to(-.04, -.445, .04, -.445, .096, -.468)
        c.stroke()
        c.set_line_width(.018)
        c.move_to(.055, -.455)
        c.curve_to(.06, -.40, .05 + wind(3, .01), -.37, .055 + wind(4, .014), -.31)
        c.stroke()
        if d.get("bolsa"):
            c.set_source_rgba(.30, .17, .08, 1)
            c.set_line_width(.017)
            c.move_to(lean + .07, -.80)
            c.line_to(-.09, -.43)
            c.stroke()
            c.save()
            c.translate(-.10, -.40)
            c.rotate(.25 * math.sin(turn) * (1 - still))
            c.move_to(-.065, -.045)
            c.curve_to(-.085, .06, .065, .07, .06, -.045)
            c.close_path()
            c.set_source_rgba(.52, .32, .15, 1)
            c.fill_preserve()
            c.set_source_rgba(.17, .09, .04, 1)
            c.set_line_width(.010)
            c.stroke()
            c.restore()
        # cabeça: véu por trás, rosto liso, barba e véu por cima
        hx, hy = lean + .035, -.915
        c.save()
        c.translate(hx, hy)
        veil = d["veu"]
        fall = .46 if d.get("veu_longo") else .20
        c.move_to(.045, -.062)
        c.curve_to(.0, -.105, -.085, -.09, -.088, -.01)
        c.curve_to(-.10, .06, -.13, .12, -.145 + wind(5, .012), .12 + fall * .55)
        c.curve_to(-.15 + wind(5.5, .018), .12 + fall * .8, -.13 + wind(6, .02), .10 + fall, -.075 + wind(6, .02), .11 + fall)
        c.curve_to(-.03, .10 + fall * .7, .01, .17, .045, .105)
        c.close_path()
        self._blend(c, -.14, 0, .06, 0, (0, *tone(veil, .62)), (.55, *tone(veil, .92)), (1, *tone(veil, 1.08)))
        c.fill()
        c.save()  # rosto sem traços
        c.translate(.018, .008)
        c.scale(.047, .063)
        c.arc(0, 0, 1, 0, 7)
        c.restore()
        self._blend(c, -.03, 0, .07, 0, (0, *tone(skin, .72)), (1, *tone(skin, 1.22)))
        c.fill()
        if d.get("rosto"):  # mesmos traços da vista de frente, vistos de lado
            c.move_to(.058, -.010)
            c.curve_to(.070, .006, .082, .018, .078, .024)
            c.curve_to(.072, .029, .064, .027, .058, .026)
            c.close_path()
            c.set_source_rgba(*tone(skin, 1.18))
            c.fill()
            c.save()
            c.translate(.046, -.002)
            c.scale(.0095, .0062)
            c.arc(0, 0, 1, 0, 7)
            c.restore()
            c.set_source_rgba(.93, .88, .80, 1)
            c.fill()
            c.arc(.0495, -.002, .0052, 0, 7)
            c.set_source_rgba(.13, .07, .04, 1)
            c.fill()
            c.set_source_rgba(*d["rosto"]["sobrancelha"], .95)
            c.set_line_width(d["rosto"]["grossura"])
            c.move_to(.034, -.019)
            c.curve_to(.042, -.026, .052, -.026, .060, -.019)
            c.stroke()
            if not d["barba"]:
                c.set_source_rgba(.50, .20, .17, .95)
                c.set_line_width(.0060)
                c.move_to(.046, .043)
                c.line_to(.060, .042)
                c.stroke()
        if d["barba"]:
            size_ = d["barba_tamanho"]
            c.move_to(-.022, .015)
            c.curve_to(-.03, .05, -.022, .06 + size_ * .5, .012 + wind(7, .006), .055 + size_)
            c.curve_to(.055, .05 + size_ * .7, .072, .055, .062, .025)
            c.curve_to(.045, .042, .01, .042, -.022, .015)
            c.close_path()
            c.set_source_rgba(*tone(d["barba"], 1))
            c.fill_preserve()
            c.set_source_rgba(.1, .06, .04, .35)
            c.set_line_width(.006)
            c.stroke()
            if d.get("rosto"):  # costeleta, bigode e fios: a barba nasce do rosto, sem borda reta
                hair = d["barba"]
                c.move_to(-.034, -.020)
                c.curve_to(-.016, -.014, -.006, .012, .016, .026)
                c.curve_to(.034, .034, .046, .022, .062, .024)
                c.curve_to(.072, .034, .066, .050, .052, .056)
                c.line_to(-.014, .062)
                c.curve_to(-.030, .040, -.036, .010, -.034, -.020)
                c.close_path()
                c.set_source_rgba(*tone(hair, 1))
                c.fill()
                c.set_source_rgba(*tone(skin, .60))
                c.set_line_width(.005)
                c.move_to(.048, .043)
                c.line_to(.064, .042)
                c.stroke()
                c.set_source_rgba(*tone(hair, .55, .7))
                c.set_line_width(.0036)
                for k in range(5):
                    x = -.012 + .016 * k
                    c.move_to(x, .056)
                    c.curve_to(x + .002, .06 + size_ * .3, .016 + (x - .016) * .7, .056 + size_ * .5, .016 + (x - .016) * .4, .052 + size_ * (.80 - abs(k - 2) * .10))
                    c.stroke()
        c.move_to(.056, -.040)
        c.curve_to(.045, -.085, -.02, -.10, -.065, -.062)
        c.curve_to(-.10, -.02, -.085, .05, -.07, .10)
        c.curve_to(-.04, .10, -.022, .07, -.020, .03)
        c.curve_to(-.020, -.01, .005, -.035, .056, -.040)
        c.close_path()
        self._blend(c, -.09, -.05, .05, 0, (0, *tone(veil, .8)), (1, *tone(veil, 1.18)))
        c.fill()
        c.set_source_rgba(*d["faixa"], 1)
        c.set_line_width(.016)
        c.move_to(.052, -.044)
        c.curve_to(.01, -.045, -.04, -.035, -.082, -.012)
        c.stroke()
        c.restore()
        if d["cajado"]:  # a ponta toca o chão no ritmo do passo
            tip, lift = tread(p["ciclo"] + .5)[:2] if whole else foot(p["ciclo"] + .5)
            tx, ty = .17 + tip * STEP * .55, -lift * .7 * (1 - still) - bob
            gx, gy = .185, -.60
            up = 1.72
            c.set_source_rgba(.27, .15, .07, 1)
            c.set_line_width(.024)
            c.move_to(tx, ty)
            c.line_to(tx + (gx - tx) * up, ty + (gy - ty) * up)
            c.stroke()
            sx, sy = lean * .6 - .01, -.735
            c.set_source_rgba(*tone(coat, 1.6))
            c.set_line_width(.076)
            c.move_to(sx, sy)
            c.line_to(.075, -.60)
            c.line_to(gx - .035, gy + .005)
            c.stroke()
            c.set_source_rgba(*tone(skin, 1.1))
            c.arc(gx, gy, .027, 0, 7)
            c.fill()
        else:
            arm(swing, 1.2)
        c.restore()

    def _foot(self, c, x, y, tilt, skin, dark):
        """Pé de lado, com sandália. (x, y) é o chão sob o tornozelo; gira na ponta ao erguer o calcanhar e no calcanhar ao pousar."""
        pivot = .052 if tilt > 0 else -.036
        c.save()
        c.translate(x + pivot, y)
        c.rotate(tilt)
        c.translate(-pivot, 0)
        ax, ay = c.user_to_device(-.010, -.062)
        c.restore()
        ax, ay = c.device_to_user(ax, ay)
        c.set_source_rgba(*(min(1, v * dark) for v in skin), 1)  # canela, até sumir sob o manto
        c.set_line_width(.047)
        c.move_to(x * .45 + .012, -.30)
        c.curve_to(x * .60 + .020, -.21, ax + .012, ay - .06, ax, ay)
        c.stroke()
        c.save()
        c.translate(x + pivot, y)
        c.rotate(tilt)
        c.translate(-pivot, 0)
        c.move_to(-.038, -.014)
        c.curve_to(-.044, -.040, -.036, -.066, -.030, -.074)
        c.line_to(.014, -.072)
        c.curve_to(.020, -.050, .044, -.040, .062, -.026)
        c.curve_to(.070, -.018, .066, -.012, .058, -.012)
        c.close_path()
        c.fill()
        c.set_source_rgba(.20 * dark, .11 * dark, .06 * dark, 1)
        c.set_line_width(.018)
        c.move_to(-.036, -.009)
        c.line_to(.060, -.009)
        c.stroke()
        c.set_line_width(.011)
        for a, b in (((-.032, -.050), (.018, -.056)), ((.022, -.012), (.034, -.040))):
            c.move_to(*a)
            c.line_to(*b)
            c.stroke()
        c.restore()

    def _figure_front(self, c, p, second):
        """A mesma pessoa vista de três quartos, de frente para quem assiste: para quem desce o mapa.

        x positivo é o lado para onde ela anda. Os pés vêm da mesma conta do perfil, com um afastamento fixo entre eles.
        """
        look, d, size = self.scene["olhar"], p["desenho"], p["px"]
        still, turn = p.get("para", 0), 2 * math.pi * p["ciclo"]
        coat, skin, veil = d["cor"], (.56, .37, .23), d["veu"]
        blow, pose = p.get("vento", 1), p.get("gesto")
        wind = lambda n, a: a * blow * math.sin(second * 3.1 + n + p["atraso"] * 40) + a * (blow - 1) * 4 * look  # noqa: E731

        def tone(colour, k, a=1.0):
            return tuple(min(1, v * k) for v in colour) + (a,)

        # pé 0 é o do lado de trás (x negativo), mais perto de quem assiste
        feet = [((fx - p["x"]) / size * look + side * .052 * p.get("base", 1), (fy - p["y"]) / size - side * .016 - lift)
                for (fx, fy, lift, _), side in zip(p["pes"], (-1, 1))]
        stride = math.cos(turn) * (1 - still)  # 1 = pé 0 à frente
        bob = (.012 * math.cos(2 * turn) + .004) * (1 - still) + still * .004 * math.sin(second * 1.9 + p["atraso"] * 60)
        sway = -.011 * math.sin(turn) * (1 - still) + still * .004 * math.sin(second * 1.1 + p["atraso"] * 30)
        c.save()
        c.translate(p["x"], p["y"])
        c.scale(size * look, size)
        c.set_line_cap(1)
        c.set_line_join(1)
        for n in sorted((0, 1), key=lambda i: feet[i][1]):  # pernas e sandálias, a de trás primeiro
            fx, fy = feet[n]
            dark = 1 if n == 0 else .8
            c.set_source_rgba(*tone(skin, dark))
            c.set_line_width(.052)
            c.move_to((-.045 if n == 0 else .050) + sway + (bend(-.30, pose["inclina"], pose["abaixa"])[0] if pose else 0), bend(-.30, 0, pose["abaixa"])[1] if pose else -.30)
            c.line_to(fx, fy - .045)
            c.stroke()
            c.set_source_rgba(.20 * dark, .11 * dark, .06 * dark, 1)
            c.set_line_width(.050)
            c.move_to(fx - .004, fy - .030)
            c.line_to(fx + .022, fy - .012)
            c.stroke()
            c.set_source_rgba(*tone(skin, 1.12 * dark))
            c.set_line_width(.026)
            c.move_to(fx + .006, fy - .030)
            c.line_to(fx + .024, fy - .016)
            c.stroke()
            c.set_source_rgba(.20 * dark, .11 * dark, .06 * dark, 1)
            c.set_line_width(.012)
            c.move_to(fx - .006, fy - .014)
            c.line_to(fx + .034, fy - .030)
            c.stroke()
        c.translate(sway, bob)
        plain = c
        if pose:  # o tronco se curva a partir do quadril; os pés não saem do lugar
            c = Bent(plain, pose["inclina"], pose["abaixa"])

        def arm(side, push, dark):
            """Braço ao lado do corpo; push > 0 leva a mão para a frente, isto é, para baixo e para x positivo."""
            x, y = side * .118 + .004, -.755
            ex, ey = x + side * .030 + push * .020, y + .165
            hx, hy = ex - side * .012 + push * .055, ey + .140 - max(0, push) * .035
            c.set_source_rgba(*tone(skin, 1.1 * dark))
            c.arc(hx, hy + .012, .024, 0, 7)
            c.fill()
            for wide, light in ((.084, .55), (.072, 1.42)):
                c.set_source_rgba(*tone(coat, light * dark))
                c.set_line_width(wide)
                c.move_to(x, y)
                c.curve_to(x + side * .012, y + .06, ex, ey - .05, ex, ey)
                c.line_to(hx, hy - .022)
                c.stroke()

        # os pés se cruzam na passada: a barra troca de pé aos poucos, sem salto
        part = story.ease((feet[1][0] - feet[0][0]) / .24 + .5)
        ax, bx = sorted(f[0] for f in feet)
        ay, by = (feet[i][1] * part + feet[1 - i][1] * (1 - part) for i in (0, 1))
        ahead = [max(0, stride * k) for k in (1, -1)]
        if not pose:
            arm(1, stride, .80)

        def robe(colour, hem, room, light):
            """Manto de frente: ombros largos, cintura marcada e barra que sobe e desce com cada pé."""
            lo, hi = min(ax, -.05) * room - .066, max(bx, .05) * room + .066
            hl, hr = hem + ay * .85, hem + by * .85
            c.move_to(-.045, -.845)
            c.curve_to(-.10, -.835, -.145, -.815, -.150, -.745)
            c.curve_to(-.145, -.62, -.112, -.55, -.112, -.455)
            c.curve_to(-.125, -.34, lo, -.24, lo + wind(1, .008), hl)
            c.curve_to(lo * .55, hl + .036, ax * .3, hl + .030, (ax + bx) / 2 * room, (hl + hr) / 2 + .012)
            c.curve_to(bx * .5, hr + .034, hi * .7, hr + .030, hi + wind(2, .006), hr)
            c.curve_to(hi, -.24, .122, -.34, .110, -.455)
            c.curve_to(.112, -.55, .142, -.62, .142, -.745)
            c.curve_to(.138, -.815, .10, -.835, .055, -.845)
            c.close_path()
            self._blend(c, -.16, 0, .16, 0, (0, *tone(colour, light * .66)), (.42, *tone(colour, light)), (.72, *tone(colour, light * 1.30)), (1, *tone(colour, light * .92)))
            c.fill_preserve()
            self._blend(c, 0, -.6, 0, 0, (0, 0, 0, 0, 0), (1, .02, .01, .03, .34))
            c.fill_preserve()
            c.save()
            c.clip()  # nenhuma dobra passa da barra

            def fold(x0, y0, x1, y1, wide, bend, shade):
                c.move_to(x0, y0)
                c.curve_to(x0 + bend, y0 + (y1 - y0) * .35, x1 - bend * .5, y0 + (y1 - y0) * .7, x1 + wide, y1)
                c.line_to(x1 - wide, y1)
                c.curve_to(x1 - wide - bend * .5, y0 + (y1 - y0) * .7, x0 + bend, y0 + (y1 - y0) * .35, x0, y0)
                c.set_source_rgba(*shade)
                c.fill()

            deep, shine = (.03, .01, .03, .42), tone(colour, light * 2.0, .5)
            fold(-.060, -.43, lo * .72, hl, .015, .01, deep)
            fold(.004, -.42, (ax + bx) / 2 * room, (hl + hr) / 2, .020, 0, deep)
            fold(.062, -.43, hi * .74, hr, .015, -.01, deep)
            for x, y, k in ((ax * room, hl, ahead[0] * part + ahead[1] * (1 - part)), (bx * room, hr, ahead[1] * part + ahead[0] * (1 - part))):  # o joelho da frente empurra o pano
                fold(x * .5, -.42, x, y, .012 + .016 * k, .006, shine)
            fold(-.030, -.80, -.012, -.47, .011, .02, deep)
            fold(.050, -.80, .020, -.47, .010, -.02, deep)
            c.restore()

        if d.get("tunica"):
            robe(d["tunica"], -.085, .92, 1.0)
            robe(coat, -.32, .62, 1.6)
        else:
            robe(coat, -.075, .95, 1.42)
        c.set_source_rgba(*d["faixa"], 1)
        c.set_line_width(.036)
        c.move_to(-.108, -.468)
        c.curve_to(-.05, -.440, .05, -.440, .106, -.466)
        c.stroke()
        c.set_line_width(.018)
        for n, x in enumerate((.030, .050)):
            c.move_to(.036, -.450)
            c.curve_to(x, -.40, x + wind(3 + n, .010), -.36, x + wind(4 + n, .014), -.30 - .03 * n)
            c.stroke()
        if d.get("bolsa"):
            c.set_source_rgba(.30, .17, .08, 1)
            c.set_line_width(.017)
            c.move_to(.085, -.815)
            c.line_to(-.125, -.44)
            c.stroke()
        if not pose:
            arm(-1, -stride, 1.0)
        if d.get("bolsa"):
            c.save()
            c.translate(-.135, -.41)
            c.rotate(.16 * math.sin(turn) * (1 - still))
            c.move_to(-.060, -.045)
            c.curve_to(-.080, .06, .065, .07, .058, -.045)
            c.close_path()
            c.set_source_rgba(.52, .32, .15, 1)
            c.fill_preserve()
            c.set_source_rgba(.17, .09, .04, 1)
            c.set_line_width(.010)
            c.stroke()
            c.restore()
        c = plain
        if pose:
            side, tall = bend(-.82, pose["inclina"], pose["abaixa"])
            c.save()
            c.translate(side, tall)
            c.rotate(pose["inclina"] * .85)
            c.translate(0, .82)
        self._face(c, d, wind, pose["olha"] if pose else p.get("olha", 1), -.9 * min(1, pose["abaixa"] * 6 + .3) if pose else p.get("ergue", 0))
        if pose:
            c.restore()
            self._hands(c, pose, coat, skin, tone)
        c.restore()

    def _hands(self, c, pose, coat, skin, tone):
        """Dois braços que seguram a pedra. O cotovelo sai da conta do triângulo ombro, cotovelo e mão."""
        (hx, hy), lean, low = pose["mao"], pose["inclina"], pose["abaixa"]
        if pose["pedra"] is not None:
            _, _, wide, tall = STONES[pose["pedra"]]
            k = pose["altar_px"] / pose["corpo_px"]
            self._stone(c, hx, hy + tall * k / 2, wide * k, tall * k, pose["pedra"])
        for side, dark in ((1, .86), (-1, 1.0)):
            shift, y = bend(-.755, lean, low)
            x = side * .118 + shift
            tx, ty = hx + side * pose["abre"], hy
            reach = math.hypot(tx - x, ty - y)
            half = max(.166, reach / 2 + .002)
            out = math.sqrt(max(0, half**2 - (reach / 2)**2))
            ux, uy = (tx - x) / reach, (ty - y) / reach
            px, py = side * .45, 1.0  # o cotovelo pende para baixo e um pouco para fora, nunca vira de repente
            along = px * ux + py * uy
            px, py = px - along * ux, py - along * uy
            size = math.hypot(px, py) + .12
            ex, ey = (x + tx) / 2 + px / size * out, (y + ty) / 2 + py / size * out
            for wide, light in ((.084, .55), (.072, 1.42)):
                c.set_source_rgba(*tone(coat, light * dark))
                c.set_line_width(wide)
                c.move_to(x, y)
                c.line_to(ex, ey)
                c.line_to(ex + (tx - ex) * .86, ey + (ty - ey) * .86)
                c.stroke()
            c.set_source_rgba(*tone(skin, 1.15 * dark))
            c.arc(tx, ty, .027, 0, 7)
            c.fill()

    def _face(self, c, d, wind, turn=1, lift=0):
        """Cabeça de três quartos: traços simples, barba que nasce das têmporas e véu de uma peça só.

        turn vai de 1 (olha para x positivo) a -1; lift positivo ergue o rosto, negativo o abaixa.
        """
        skin, veil, face = (.56, .37, .23), d["veu"], d["rosto"]
        fall = .40 if d.get("veu_longo") else .17

        def tone(colour, k, a=1.0):
            return tuple(min(1, v * k) for v in colour) + (a,)

        c.save()
        c.translate(.012, -.910)
        c.move_to(-.085, -.02)  # avesso do véu, na sombra, atrás do rosto e do pescoço
        c.line_to(.088, -.02)
        c.line_to(.105, .150)
        c.curve_to(.05, .172, -.05, .172, -.105, .150)
        c.close_path()
        c.set_source_rgba(*tone(veil, .60 if d["barba"] else .80))
        c.fill()
        c.move_to(-.022, .04)  # pescoço
        c.line_to(.040, .04)
        c.line_to(.044, .112)
        c.curve_to(.02, .130, -.005, .130, -.026, .112)
        c.close_path()
        c.set_source_rgba(*tone(skin, .74))
        c.fill()
        c.move_to(-.050, -.050)  # rosto com maçãs e queixo, um pouco virado para x positivo
        c.curve_to(-.054, .000, -.050, .030, -.036, .050)
        c.curve_to(-.022, .070, -.004, .080, .012, .080)
        c.curve_to(.030, .080, .046, .068, .056, .046)
        c.curve_to(.066, .026, .068, .000, .064, -.050)
        c.curve_to(.040, -.080, -.028, -.080, -.050, -.050)
        c.close_path()
        self._blend(c, -.054, 0, .068, 0, (0, *tone(skin, .84)), (.55, *tone(skin, 1.28)), (1, *tone(skin, 1.12)))
        c.fill()
        dark = (.13, .07, .04)
        c.save()
        c.translate((turn - 1) * .012, -.010 * lift)
        for x, wide in ((-.011, .0125), (.037, .0110)):  # olhos: pálpebra, íris e sombra leve
            c.save()
            c.translate(x, -.002)
            c.scale(wide * 1.25, .0115)
            c.arc(0, -.15, 1, 0, 7)
            c.restore()
            c.set_source_rgba(*tone(skin, .74, .55))
            c.fill()
            c.save()
            c.translate(x, .000)
            c.scale(wide, .0066)
            c.arc(0, 0, 1, 0, 7)
            c.restore()
            c.set_source_rgba(.93, .88, .80, 1)
            c.fill()
            c.arc(x + .002 + (turn - 1) * .0035, -.0002 - .0028 * lift, .0060, 0, 7)
            c.set_source_rgba(*dark, 1)
            c.fill()
            c.set_source_rgba(*dark, .95)
            c.set_line_width(.0046)
            c.move_to(x - wide, .0005)
            c.curve_to(x - wide * .5, -.0085, x + wide * .5, -.0085, x + wide, .0005)
            c.stroke()
            c.set_source_rgba(*face["sobrancelha"], .95)
            c.set_line_width(face["grossura"])
            c.move_to(x - wide * 1.2, -.0185)
            c.curve_to(x - wide * .4, -.0255, x + wide * .5, -.0255, x + wide * 1.2, -.0195)
            c.stroke()
        if turn < 0:
            c.translate(.039, 0)
            c.scale(-1, 1)
        c.set_source_rgba(*tone(skin, .62, .85))  # nariz: um lado e a base
        c.set_line_width(.0050)
        c.move_to(.020, -.004)
        c.curve_to(.025, .012, .031, .020, .0285, .0275)
        c.curve_to(.024, .032, .016, .032, .011, .0285)
        c.stroke()
        c.restore()
        c.save()
        c.translate((turn - 1) * .004, -.007 * lift)
        if d["barba"]:
            tall, hair = d["barba_tamanho"], d["barba"]
            c.move_to(-.053, -.012)  # nasce sob o véu, na altura dos olhos, e contorna o rosto
            c.curve_to(-.056, .040, -.050, .062 + tall * .35, -.024, .070 + tall * .72)
            c.curve_to(-.008, .078 + tall * .98, .006 + wind(7, .005), .082 + tall, .018 + wind(7, .005), .080 + tall)
            c.curve_to(.036, .076 + tall * .95, .060, .062 + tall * .55, .068, .040)
            c.curve_to(.070, .020, .070, .004, .067, -.012)
            c.curve_to(.062, .014, .056, .028, .046, .036)
            c.curve_to(.038, .034, .028, .034, .020, .0385)  # bigode sob o nariz
            c.curve_to(.010, .034, -.002, .034, -.012, .037)
            c.curve_to(-.030, .032, -.044, .016, -.053, -.012)
            c.close_path()
            self._blend(c, -.05, 0, .07, 0, (0, *tone(hair, .72)), (.55, *tone(hair, 1.12)), (1, *tone(hair, .95)))
            c.fill()
            c.set_source_rgba(*tone(skin, .60))  # boca
            c.set_line_width(.0050)
            c.move_to(.006, .0545)
            c.curve_to(.014, .0570, .026, .0570, .034, .0540)
            c.stroke()
            c.set_source_rgba(*tone(hair, .55, .7))
            c.set_line_width(.0036)
            for k in range(6):
                x = -.030 + .017 * k
                c.move_to(x, .072)
                c.curve_to(x + .002, .074 + tall * .25, .014 + (x - .014) * .75, .070 + tall * .5, .016 + (x - .014) * .45, .070 + tall * (.80 - abs(k - 2.6) * .12))
                c.stroke()
        else:
            c.set_source_rgba(.50, .20, .17, .95)
            c.set_line_width(.0062)
            c.move_to(.008, .0500)
            c.curve_to(.015, .0530, .025, .0530, .032, .0495)
            c.stroke()
        c.restore()
        tip = [wind(4 + n, .008) for n in range(4)]
        c.move_to(-.122 + tip[0], .10 + fall)  # véu inteiro: sobe por fora, passa a cabeça, desce e volta contornando o rosto
        c.curve_to(-.128, .10, -.102, .07, -.098, .010)
        c.curve_to(-.098, -.060, -.058, -.098, .004, -.098)
        c.curve_to(.066, -.098, .104, -.060, .104, .010)
        c.curve_to(.108, .07, .130, .10, .124 + tip[1], .10 + fall)
        c.curve_to(.105, .122 + fall, .082, .118 + fall, .062 + tip[2], .10 + fall * .92)
        c.curve_to(.066, .13, .074, .08, .068, .020)
        c.curve_to(.066, -.026, .046, -.052, .008, -.052)
        c.curve_to(-.032, -.052, -.052, -.026, -.053, .020)
        c.curve_to(-.056, .08, -.056, .13, -.058 + tip[3], .10 + fall * .92)
        c.curve_to(-.080, .118 + fall, -.105, .122 + fall, -.122 + tip[0], .10 + fall)
        c.close_path()
        self._blend(c, -.12, 0, .12, 0, (0, *tone(veil, .80)), (.35, *tone(veil, 1.10)), (.62, *tone(veil, 1.06)), (1, *tone(veil, .74)))
        c.fill_preserve()
        c.set_source_rgba(*tone(veil, .45, .55))
        c.set_line_width(.0045)
        c.stroke()
        c.set_source_rgba(*tone(veil, .58, .6))  # dobras
        c.set_line_width(.0050)
        for x0, x1 in ((-.078, -.092), (.086, .098)):
            c.move_to(x0, .03)
            c.curve_to(x0, .08, x1, .11, x1, .08 + fall * .85)
            c.stroke()
        c.set_source_rgba(*d["faixa"], 1)
        c.set_line_width(.016)
        c.move_to(-.092, -.034)
        c.curve_to(-.055, -.070, .060, -.070, .098, -.034)
        c.stroke()
        c.restore()

    def _city(self, c, p):
        """Cidade murada de mapa antigo, em traço: muralha com ameias, três torres e um portão. Sem casa nem gente."""
        ink = self.g0.INK
        c.save()
        c.translate(p["x"], p["y"])
        c.scale(p["px"], p["px"])
        c.set_line_join(1)

        def block(x, wide, tall, light, teeth):
            """Torre ou muro com ameias; (x) é o meio e a base fica em y=0."""
            a, tooth = x - wide / 2, wide / (2 * teeth - 1)
            c.move_to(a, 0)
            c.line_to(a, -tall)
            for n in range(teeth):
                u = a + 2 * n * tooth
                c.line_to(u, -tall)
                c.line_to(u, -tall - .07)
                c.line_to(u + tooth, -tall - .07)
                c.line_to(u + tooth, -tall)
            c.line_to(a + wide, 0)
            c.close_path()
            self._blend(c, a, 0, a + wide, 0, (0, .86 * light, .72 * light, .50 * light, 1), (.6, .80 * light, .65 * light, .44 * light, 1), (1, .55 * light, .42 * light, .28 * light, 1))
            c.fill_preserve()
            c.set_source_rgba(*ink, .95)
            c.set_line_width(.024)
            c.stroke()
            c.set_line_width(.012)  # fiadas de tijolo
            c.set_source_rgba(*ink, .40)
            for n in range(1, int(tall / .13)):
                y = -n * .13
                for k in range(3):
                    u = a + wide * (.12 + .30 * k + .10 * (n % 2))
                    c.move_to(u, y)
                    c.line_to(min(a + wide * .95, u + wide * .18), y)
                    c.stroke()

        block(.02, .30, .86, .94, 3)
        block(0, 1.16, .44, 1.0, 9)
        block(-.56, .27, .66, 1.04, 3)
        block(.56, .27, .66, .92, 3)
        c.move_to(-.10, 0)
        c.line_to(-.10, -.18)
        c.curve_to(-.10, -.31, .12, -.31, .12, -.18)
        c.line_to(.12, 0)
        c.close_path()
        c.set_source_rgba(.17, .10, .07, 1)
        c.fill()
        for x, y in ((.02, -.66), (-.56, -.46), (.56, -.46)):
            c.rectangle(x - .025, y - .05, .05, .10)
            c.fill()
        c.restore()

    def _drift(self, c, view, second):
        """Poeira baixa que o vento leva pelo terreno, em riscos longos e claros."""
        import random
        plan, blow = self.scene["poeira"], wind_at(self.scene, second)
        (w0, w1), (s0, s1) = plan["lon"], plan["lat"]
        c.set_line_cap(1)
        for i in range(plan["n"]):
            rnd = random.Random(300 + i)
            life = rnd.uniform(2.2, 3.4)
            age = (second / life + rnd.random()) % 1
            x, y = view.at(w0 + (w1 - w0) * (rnd.random() * .8 + .35 * age), rnd.uniform(s0, s1))
            size = view.scale(w0, s0) * rnd.uniform(.07, .14)
            seen = math.sin(math.pi * age)**1.5 * .26 * min(1.6, blow)
            for k in range(4):
                u, v = x + size * (.35 * k - .5), y - size * (.10 * k * math.sin(second * 1.7 + i) + .05 * k)
                c.set_source_rgba(1, .95, .80, seen * (1 - .18 * k))
                c.set_line_width(size * (.10 - .018 * k))
                c.move_to(u - size * .6, v)
                c.curve_to(u - size * .2, v - size * .16, u + size * .25, v + size * .10, u + size * .7, v - size * .05)
                c.stroke()

    def _figure_round(self, c, p, second):
        """A pessoa como um corpo com volume, para quem se vira. A mesma roupa e o mesmo rosto da vista de frente.

        Cada parte é um ponto em volta do corpo: ângulo 0 é a frente do peito. Ao girar, o que vai para trás some atrás
        do que está na frente. A luz não gira: fica sempre do mesmo lado da tela.
        """
        look, d, size = self.scene["olhar"], p["desenho"], p["px"]
        coat, skin, veil, ink = d["cor"], (.56, .37, .23), d["veu"], self.g0.INK
        body, head, lift = math.radians(BODY_TURN * p["corpo"]), math.radians(HEAD_TURN * p.get("olha", 0)), p.get("ergue", 0)
        blow, late = p.get("vento", 1), p["atraso"]
        wind = lambda n, a: a * blow * math.sin(second * 3.1 + n + late * 40) + a * (blow - 1) * 4 * look  # noqa: E731
        sin, cos, half = math.sin, math.cos, math.pi / 2

        def tone(colour, k, a=1.0):
            return tuple(min(1, v * k) for v in colour) + (a,)

        def turned(x, z, yaw):
            """(onde aparece na tela, quanto está à frente do eixo do corpo)."""
            return x * cos(yaw) + z * sin(yaw), z * cos(yaw) - x * sin(yaw)

        def flow(points, close=False):
            """Curva macia pelos pontos."""
            c.move_to(*points[0])
            for a, b in zip(points[1:], points[2:]):
                c.curve_to(*c.get_current_point(), *a, (a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
            c.line_to(*points[-1])
            if close:
                c.close_path()

        c.save()
        c.translate(p["x"], p["y"])
        c.scale(size * look, size)
        c.set_line_cap(1)
        c.set_line_join(1)
        # pés: cada um no seu lugar em volta do eixo; só muda enquanto está no ar
        feet = []
        for side, (aim, up) in zip((-1, 1), p["giro"]):
            yaw = math.radians(BODY_TURN * aim)
            x, front = side * .056 * (.55 + .45 * cos(yaw)) + .008 * sin(yaw), -side * .056 * sin(yaw)  # nunca se cruzam
            feet.append((front, x, front * .42 - up, yaw))
        for front, x, y, yaw in sorted(feet):
            dark = .82 + .18 * min(1, max(0, front / .05 + .5))
            c.set_source_rgba(*tone(skin, dark))
            c.set_line_width(.050)
            c.move_to(x * .9, -.28)
            c.line_to(x, y - .040)
            c.stroke()
            c.save()
            c.translate(x, y - .024)
            c.rotate(math.atan2(.60 * cos(yaw), sin(yaw)))
            reach = math.hypot(.60 * cos(yaw), sin(yaw))  # de frente, o pé aparece mais curto
            for long, wide, colour in ((.044, .0225, (.20 * dark, .11 * dark, .06 * dark)), (.035, .0155, tone(skin, 1.12 * dark)[:3])):
                c.save()
                c.translate(.016 * reach, 0)
                c.scale(.012 + long * reach * .80, wide)
                c.arc(0, 0, 1, 0, 7)
                c.restore()
                c.set_source_rgba(*colour, 1)
                c.fill()
            c.set_source_rgba(.20 * dark, .11 * dark, .06 * dark, 1)
            c.set_line_width(.012)
            c.move_to(.020 * reach, -.018)
            c.curve_to(.028 * reach, -.007, .028 * reach, .007, .020 * reach, .018)
            c.stroke()
            c.restore()
        c.translate(.004 * sin(second * 1.1 + late * 30), .004 * sin(second * 1.9 + late * 60))

        def arm(side, shown):
            """Braço solto ao lado do corpo. `shown` de 0 a 1: quanto dele passa por cima do tronco."""
            if shown <= 0:
                return
            swing = .010 * sin(second * 1.5 + late * 50 + side)
            (x0, z0), (x1, _), (x2, _) = turned(side * .128, 0, body), turned(side * .160, -.006, body), turned(side * .152, .046 + swing, body)
            dark = .80 + .30 * min(1, max(0, z0 / .13 * .5 + .5)) + .10 * (x0 / .13)
            if shown < 1:
                c.push_group()
            c.set_source_rgba(*tone(skin, 1.05 * dark))
            c.arc(x2, -.440, .024, 0, 7)
            c.fill()
            for wide, light in ((.086, .55), (.074, 1.42)):
                c.set_source_rgba(*tone(coat, light * dark))
                c.set_line_width(wide)
                c.move_to(x0, -.752)
                c.curve_to(x0 + (x1 - x0) * .6, -.70, x1, -.65, x1, -.595)
                c.line_to(x2, -.478)
                c.stroke()
            c.set_source_rgba(*tone(coat, .62 * dark, .8))  # dobras da manga
            c.set_line_width(.007)
            for y in (-.63, -.575):
                c.move_to(x1 - .022, y)
                c.curve_to(x1 - .006, y + .016, x1 + .010, y + .012, x1 + .022, y - .004)
                c.stroke()
            if shown < 1:
                c.pop_group_to_source()
                c.paint_with_alpha(shown)

        near = {side: turned(side * .128, 0, body)[1] for side in (1, -1)}
        for side in sorted(near, key=near.get):
            arm(side, 1)

        def robe(colour, hem, light, rings):
            """Manto em volta do corpo. rings: (altura, meia largura de frente, meia largura de lado)."""
            wide = [(y, math.hypot(a * cos(body), b * sin(body)), a, b) for y, a, b in rings]
            low, w_low, a_low, b_low = wide[-1]
            left = [(-w, y) for y, w, _, _ in wide]
            right = [(w, y) for y, w, _, _ in wide]
            edge = []
            for n in range(25):  # a barra é um aro visto um pouco de cima, com ondas que giram junto
                b_ = -half + math.pi * n / 24
                edge.append((w_low * sin(b_) + wind(1 + n * .05, .007), hem + .026 * cos(b_) + .0065 * cos(7 * (b_ - body)) * cos(b_)))
            flow([(-.045, -.845), *left[:-1], edge[0]])
            for q in edge[1:]:
                c.line_to(*q)
            back = [edge[-1], *reversed(right[:-1]), (.045, -.845)]
            for a, b in zip(back[1:], back[2:]):
                c.curve_to(*c.get_current_point(), *a, (a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
            c.line_to(.045, -.845)
            c.close_path()
            self._blend(c, -.16, 0, .16, 0, (0, *tone(colour, light * .60)), (.42, *tone(colour, light)), (.72, *tone(colour, light * 1.32)), (1, *tone(colour, light * .86)))
            c.fill_preserve()
            self._blend(c, 0, -.6, 0, 0, (0, 0, 0, 0, 0), (1, .02, .01, .03, .34))
            c.fill_preserve()
            c.save()
            c.clip()
            for n in range(14):  # dobras em volta do corpo todo: entram por um lado e saem pelo outro
                at = 2 * math.pi * n / 14 + .16
                spots = []
                for y, _, a, b in [q for q in wide if q[0] >= -.47]:
                    x, front = turned(a * sin(at + .10 * (y + .46)), b * cos(at + .10 * (y + .46)), body)
                    spots.append((x, y, front / max(a, b)))
                seen = min(q[2] for q in spots)
                if seen < .04:
                    continue
                thick = (.017 if n % 2 else .011) * min(1, seen * 1.5)
                c.move_to(*spots[0][:2])
                for x, y, _ in spots[1:-1]:
                    c.line_to(x - thick * .55, y)
                x, y, _ = spots[-1]
                c.line_to(x - thick, y + .03)
                c.line_to(x + thick, y + .03)
                for x, y, _ in reversed(spots[1:-1]):
                    c.line_to(x + thick * .55, y)
                c.close_path()
                c.set_source_rgba(*((.03, .01, .03, .40 * min(1, seen * 2.5)) if n % 2 else tone(colour, light * 2.0, .46 * min(1, seen * 2.5))))
                c.fill()
            for at, dark in ((-.55, .34), (.55, .34), (0, .22), (math.pi, .3), (2.3, .25), (-2.3, .25)):  # pregas do peito e das costas
                x0, f0 = turned(.10 * sin(at), .075 * cos(at), body)
                x1, f1 = turned(.045 * sin(at), .078 * cos(at), body)
                if min(f0, f1) <= .004:
                    continue
                c.move_to(x0, -.80)
                c.curve_to(x0 * .9, -.68, x1, -.58, x1, -.47)
                c.set_source_rgba(.03, .01, .03, dark * min(1, min(f0, f1) / .03))
                c.set_line_width(.012)
                c.stroke()
            c.restore()

        full = [(-.815, .118, .066), (-.755, .146, .084), (-.62, .132, .088), (-.46, .108, .080), (-.33, .122, .104), (-.20, .136, .122)]
        if d.get("tunica"):
            robe(d["tunica"], -.088, 1.0, [*full, (-.088, .142, .130)])
            robe(coat, -.325, 1.6, [*full[:4], (-.325, .136, .118)])
        else:
            robe(coat, -.080, 1.42, [*full, (-.080, .150, .136)])
        band = math.hypot(.110 * cos(body), .082 * sin(body))
        c.set_source_rgba(*d["faixa"], 1)
        c.set_line_width(.036)
        c.move_to(-band, -.470)
        c.curve_to(-band * .5, -.442, band * .5, -.442, band, -.470)
        c.stroke()
        kx, kf = turned(.030, .080, body)
        if kf > 0:
            c.set_line_width(.018)
            for n in (0, 1):
                c.move_to(kx, -.450)
                fall = kx + (n * .020 - .006) * cos(body)
                c.curve_to(fall, -.40, fall + wind(3 + n, .010), -.36, fall + wind(4 + n, .014), -.30 - .03 * n)
                c.stroke()
        if d.get("bolsa"):  # alça na frente do peito e bolsa no quadril
            points = [turned(.10 * sin(a) * k, .086 * cos(a), body) for a, k in ((1.0, .9), (.4, 1), (-.4, 1), (-1.15, 1.1))]
            c.set_source_rgba(.30, .17, .08, 1)
            c.set_line_width(.016)
            for (x0, f0), (x1, f1), y0, y1 in zip(points, points[1:], (-.80, -.68, -.57), (-.68, -.57, -.455)):
                if f0 > 0 and f1 > 0:
                    c.move_to(x0, y0)
                    c.line_to(x1, y1)
                    c.stroke()
        for side in sorted(near, key=near.get):
            arm(side, story.ease(near[side] / .040 + .5))
        if d.get("bolsa"):
            x, front = turned(-.140, .030, body)
            shown = story.ease(front / .05 + .6)
            if shown > 0:
                c.save()
                c.translate(x, -.405)
                c.scale(.55 + .45 * abs(cos(body)), 1)
                c.move_to(-.060, -.045)
                c.curve_to(-.080, .06, .065, .07, .058, -.045)
                c.close_path()
                c.set_source_rgba(.52, .32, .15, shown)
                c.fill_preserve()
                c.set_source_rgba(.17, .09, .04, shown)
                c.set_line_width(.010)
                c.stroke()
                c.restore()
        self._head_round(c, d, wind, head, lift, tone, flow)
        c.restore()

    def _head_round(self, c, d, wind, yaw, lift, tone, flow):
        """Cabeça redonda: rosto, barba e véu presos em volta dela. O que passa da borda some atrás."""
        skin, veil, face, sin, cos, half = (.56, .37, .23), d["veu"], d["rosto"], math.sin, math.cos, math.pi / 2
        fall, tip = .40 if d.get("veu_longo") else .17, [wind(4 + n, .008) for n in range(4)]
        up = -.010 * lift

        def on(angle, radius):
            """Ponto na volta da cabeça; além da borda, fica na borda."""
            return radius * sin(max(-half, min(half, angle + yaw)))

        def seen(angle):
            return cos(angle + yaw)

        c.save()
        c.translate(.004, -.910)
        c.move_to(-.076 - .016 * sin(yaw), -.066)  # avesso do véu, atrás do rosto
        c.line_to(.076 - .016 * sin(yaw), -.066)
        c.line_to(.092, -.02)
        c.line_to(.105, .150)
        c.curve_to(.05, .172, -.05, .172, -.105, .150)
        c.line_to(-.092, -.02)
        c.close_path()
        c.set_source_rgba(*tone(veil, .60 if d["barba"] else .80))
        c.fill()
        neck = .012 * sin(yaw)
        c.move_to(neck - .034, .04)
        c.line_to(neck + .034, .04)
        c.line_to(neck + .038, .112)
        c.curve_to(neck + .015, .130, neck - .015, .130, neck - .038, .112)
        c.close_path()
        c.set_source_rgba(*tone(skin, .74))
        c.fill()
        ring = [(-.72, -.050), (-.80, -.010), (-.70, .028), (-.44, .056), (-.16, .079), (.16, .079), (.44, .056), (.70, .028), (.80, -.010), (.72, -.050), (.40, -.074), (-.40, -.074)]
        flow([(on(a, .080 if y > -.03 else .068), y) for a, y in [*ring, ring[0]]], True)
        self._blend(c, -.07, 0, .08, 0, (0, *tone(skin, .80)), (.55, *tone(skin, 1.24)), (1, *tone(skin, 1.10)))
        c.fill()
        dark = (.13, .07, .04)
        for angle in (-.33, .33):
            open_ = seen(angle)
            if open_ < .16:
                continue
            x, wide, show = on(angle, .080), .0128 * open_, min(1, (open_ - .16) / .16)
            for dx, dy, rx, ry, colour in ((0, up - .004, wide * 1.25, .0112, tone(skin, .74, .55 * show)), (0, up, wide, .0066, (.93, .88, .80, show))):
                c.save()
                c.translate(x + dx, dy)
                c.scale(rx, ry)
                c.arc(0, 0, 1, 0, 7)
                c.restore()
                c.set_source_rgba(*colour)
                c.fill()
            c.save()
            c.translate(x + .0045 * sin(yaw) * open_, up - .0002 - .0028 * lift)
            c.scale(.0060 * (.45 + .55 * open_), .0060)
            c.arc(0, 0, 1, 0, 7)
            c.restore()
            c.set_source_rgba(*dark, show)
            c.fill()
            c.set_source_rgba(*dark, .95 * show)
            c.set_line_width(.0046)
            c.move_to(x - wide, up + .0005)
            c.curve_to(x - wide * .5, up - .0085, x + wide * .5, up - .0085, x + wide, up + .0005)
            c.stroke()
            c.set_source_rgba(*face["sobrancelha"], .95 * show)
            c.set_line_width(face["grossura"])
            c.move_to(x - wide * 1.25, up - .0190)
            c.curve_to(x - wide * .4, up - .0258, x + wide * .4, up - .0258, x + wide * 1.25, up - .0190)
            c.stroke()
        # nariz: sai do rosto; de lado, passa da borda
        root, point, base = .080 * sin(yaw), .104 * sin(yaw), .0085 * (.45 + .55 * cos(yaw))
        c.move_to(root, up - .010)
        c.curve_to(root + (point - root) * .4, up + .004, point, up + .014, point, up + .021)
        c.curve_to(point, up + .031, root + base, up + .031, root + base * .9, up + .028)
        c.line_to(root - base * .9, up + .028)
        c.close_path()
        c.set_source_rgba(*tone(skin, 1.20))
        c.fill()
        c.set_source_rgba(*tone(skin, .60, .85))
        c.set_line_width(.0048)
        c.move_to(root + .35 * (point - root), up + .002)
        c.curve_to(point, up + .010, point + base * .5, up + .020, point + base * .35, up + .026)
        c.curve_to(point, up + .0325, root - base * .3, up + .0325, root - base, up + .0275)
        c.stroke()
        low = -.007 * lift
        if d["barba"]:
            tall, hair = d["barba_tamanho"], d["barba"]
            rim = [(-.80, -.012), (-.84, .034), (-.62, .066 + tall * .42), (-.30, .076 + tall * .82), (0, .082 + tall * 1.02), (.30, .076 + tall * .82),
                   (.62, .066 + tall * .42), (.84, .034), (.80, -.012), (.66, .020), (.40, .035), (.14, .034), (0, .038), (-.14, .034), (-.40, .035), (-.66, .020)]
            flow([(on(a, .084) + (wind(7, .005) if y > .1 else 0), y + low) for a, y in [*rim, rim[0]]], True)
            self._blend(c, -.07, 0, .08, 0, (0, *tone(hair, .72)), (.55, *tone(hair, 1.12)), (1, *tone(hair, .95)))
            c.fill()
            c.set_source_rgba(*tone(hair, .55, .7))
            c.set_line_width(.0036)
            for k in range(-4, 5):  # fios em volta do queixo
                a = k * .17
                if seen(a) < .12:
                    continue
                c.move_to(on(a, .083), .070 + low)
                c.curve_to(on(a, .084), .072 + tall * .3 + low, on(a * .8, .080), .072 + tall * .5 + low, on(a * .5, .076), .070 + tall * (.82 - abs(k) * .09) + low)
                c.stroke()
        if seen(0) > .1:
            c.set_source_rgba(*(tone(skin, .60) if d["barba"] else (.50, .20, .17, .95)))
            c.set_line_width(.0052 if d["barba"] else .0062)
            y = (.0545 if d["barba"] else .0500) + low
            c.move_to(on(-.17, .083), y)
            c.curve_to(on(-.06, .084), y + .003, on(.06, .084), y + .003, on(.17, .083), y - .0005)
            c.stroke()
        # véu: contorno de fora menos a abertura do rosto; a aba que vai para trás fecha na borda
        back = -.016 * sin(yaw)
        full = 1 + .05 * abs(sin(yaw))
        outer = [(-.122 * full + back + tip[0], .10 + fall), (-.112 * full + back, .085), (-.101 * full + back, .010), (-.092 * full + back, -.052), (-.052 + back, -.094),
                 (back, -.101), (.052 + back, -.094), (.092 * full + back, -.052), (.101 * full + back, .010), (.112 * full + back, .085), (.122 * full + back + tip[1], .10 + fall)]
        inner = [(.62, .10 + fall * .92, .104), (.74, .12, .096), (.80, .020, .084), (.74, -.030, .080), (.40, -.055, .074), (0, -.060, .074),
                 (-.40, -.055, .074), (-.74, -.030, .080), (-.80, .020, .084), (-.74, .12, .096), (-.62, .10 + fall * .92, .104)]
        inside = [(max(outer[0][0], min(outer[-1][0], on(a, k) + (tip[2] if n == 0 else tip[3] if n == 10 else 0))), y) for n, (a, y, k) in enumerate(inner)]
        flow(outer)
        c.curve_to(outer[-1][0] - .012, .122 + fall, inside[0][0] + .012, .118 + fall, *inside[0])
        for a, b in zip(inside[1:], inside[2:]):
            c.curve_to(*c.get_current_point(), *a, (a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
        c.line_to(*inside[-1])
        c.curve_to(inside[-1][0] - .012, .118 + fall, outer[0][0] + .012, .122 + fall, *outer[0])
        c.close_path()
        self._blend(c, -.12, 0, .12, 0, (0, *tone(veil, .78)), (.35, *tone(veil, 1.08)), (.62, *tone(veil, 1.08)), (1, *tone(veil, .76)))
        c.fill_preserve()
        c.set_source_rgba(*tone(veil, .45, .55))
        c.set_line_width(.0045)
        c.stroke()
        c.set_source_rgba(*tone(veil, .58, .6))
        c.set_line_width(.0050)
        for a in (-1.9, -1.5, -1.12, 1.12, 1.5, 1.9):  # dobras do véu, em volta da cabeça
            if seen(a) < .10:
                continue
            x0, x1 = on(a, .096) + back, on(a, .114) + back
            c.move_to(x0, .025)
            c.curve_to(x0, .08, x1, .11, x1 + tip[0 if a < 0 else 1] * .6, .08 + fall * .85)
            c.stroke()
        c.set_source_rgba(*d["faixa"], 1)
        c.set_line_width(.016)
        top = .030 * sin(yaw)
        c.move_to(-.097 * full + back, -.034)
        c.curve_to(-.055 + top, -.071, .055 + top, -.071, .097 * full + back, -.034)
        c.stroke()
        c.restore()

    def _oak(self, c, p, second):
        """Carvalho grande: tronco nodoso e copa em tufos. Cada tufo balança no seu tempo. O chão é y=0 e a altura é 1."""
        import random
        rnd, ink, tau = random.Random(p["semente"]), self.g0.INK, 2 * math.pi
        blow = p.get("vento", 1)
        gust = .6 + .4 * math.sin(second * .9 + 1)
        sway = lambda x, y: (-y)**1.6 * (.012 * gust * blow * math.sin(second * 1.5 + x * 2.2) + .014 * (blow - 1))  # noqa: E731
        c.save()
        c.translate(p["x"], p["y"])
        c.scale(p["px"], p["px"])
        c.set_line_cap(1)
        c.set_line_join(1)

        def limb(x0, y0, x1, y1, wide, thin, bend):
            """Galho que afina; acompanha o balanço da copa na ponta."""
            x1 += sway(x1, y1)
            nx, ny = y1 - y0, x0 - x1
            size = math.hypot(nx, ny)
            nx, ny = nx / size, ny / size
            mx, my = (x0 + x1) / 2 + bend, (y0 + y1) / 2
            c.move_to(x0 + nx * wide, y0 + ny * wide)
            c.curve_to(mx + nx * wide * .7, my + ny * wide * .7, mx + nx * thin * 1.3, my + ny * thin * 1.3, x1 + nx * thin, y1 + ny * thin)
            c.line_to(x1 - nx * thin, y1 - ny * thin)
            c.curve_to(mx - nx * thin * 1.3, my - ny * thin * 1.3, mx - nx * wide * .7, my - ny * wide * .7, x0 - nx * wide, y0 - ny * wide)
            c.close_path()
            self._blend(c, x0 - wide, 0, x0 + wide, 0, (0, .24, .15, .09, 1), (.6, .43, .29, .18, 1), (1, .56, .40, .25, 1))
            c.fill_preserve()
            c.set_source_rgba(*ink, .9)
            c.set_line_width(.006)
            c.stroke()

        def tuft(x, y, size, tone, seed):
            """Tufo de folhas com borda recortada, sombra embaixo e folhas soltas riscadas."""
            own = random.Random(seed)
            lobes, turn = 11, own.uniform(0, tau)
            x += sway(x, y) + .0035 * blow * math.sin(second * 2.7 + seed)
            y += .0030 * blow * math.sin(second * 2.2 + seed * 1.7)
            ring = []
            for i in range(lobes):
                a = turn + tau * i / lobes
                k = size * (own.uniform(.88, 1.10) + .030 * math.sin(second * 3.6 + i * 1.9 + seed))
                ring.append((x + math.cos(a) * k * 1.12, y + math.sin(a) * k * .86, a))
            c.move_to(*ring[0][:2])
            for (ax, ay, a), (bx, by, b) in zip(ring, ring[1:] + ring[:1]):
                out, mid = size * .40, a + tau / lobes / 2
                c.curve_to(ax + math.cos(a) * out, ay + math.sin(a) * out, bx + math.cos(mid) * out, by + math.sin(mid) * out, bx, by)
            c.close_path()
            self._blend(c, x - size * .4, y - size, x + size * .3, y + size, (0, *(min(1, v * 1.32) for v in tone), 1), (.55, *tone, 1),
                        (1, *(v * .62 for v in tone), 1))
            c.fill_preserve()
            c.set_source_rgba(.10, .11, .05, .62)
            c.set_line_width(.0042)
            c.stroke()
            for i in range(13):
                a, k = own.uniform(0, tau), size * math.sqrt(own.random()) * .86
                lx, ly = x + math.cos(a) * k * 1.1, y + math.sin(a) * k * .85
                tilt = own.uniform(-.9, .9) + .35 * blow * math.sin(second * 3.3 + i * 1.3 + seed)
                dx, dy = math.cos(tilt) * size * .13, math.sin(tilt) * size * .13
                light = ly < y + size * .1
                c.set_source_rgba(*(min(1, v * (1.62 if light else .48)) for v in tone), .85)
                c.set_line_width(.0075)
                c.move_to(lx - dx, ly - dy)
                c.line_to(lx + dx, ly + dy)
                c.stroke()

        dark, middle, light = (.17, .23, .10), (.27, .34, .14), (.37, .43, .18)
        for i in range(9):  # fundo da copa
            a = math.pi * (1.02 + .96 * i / 8)
            tuft(math.cos(a) * .30, -.60 + math.sin(a) * .20, .115, dark, 100 + i)
        for i, x in enumerate((-.30, -.15, 0, .15, .30)):
            tuft(x, -.52 - .03 * (i % 2), .10, dark, 120 + i)
        for q in ((-.03, -.30, -.27, -.56, .036, .010, -.04), (.03, -.30, .28, -.58, .034, .010, .05), (0, -.32, .02, -.74, .036, .008, .02),
                  (-.10, -.44, -.36, -.50, .016, .006, 0), (.13, -.45, .37, -.49, .015, .006, 0)):
            limb(*q)
        # tronco com raízes: enche fechado e risca só os lados, sem linha onde nascem os galhos
        sides = ((-.085, -.36), (-.075, -.27, -.052, -.21, -.060, -.14), (-.066, -.07, -.085, -.020, -.150, .004), (-.115, .014, -.08, .000, -.050, .008),
                  (-.02, .020, .010, .004, .040, .016), (.070, .002, .105, .012, .165, .006), (.095, -.022, .070, -.07, .062, -.13),
                  (.052, -.20, .055, -.27, .080, -.37))
        for paint in (True, False):
            c.move_to(*sides[0])
            for q in sides[1:]:
                c.curve_to(*q)
            if paint:
                self._blend(c, -.08, 0, .085, 0, (0, .22, .14, .08, 1), (.55, .43, .29, .18, 1), (1, .60, .43, .27, 1))
                c.fill()
            else:
                c.set_source_rgba(*ink, .95)
                c.set_line_width(.007)
                c.stroke()
        for i in range(11):  # casca
            x, y = rnd.uniform(-.050, .050), rnd.uniform(-.33, -.06)
            c.set_source_rgba(*ink, .55)
            c.set_line_width(.0045)
            c.move_to(x, y)
            c.curve_to(x + rnd.uniform(-.012, .012), y + .02, x + rnd.uniform(-.012, .012), y + .04, x + rnd.uniform(-.008, .008), y + rnd.uniform(.05, .08))
            c.stroke()
        front = [(-.33, -.585, .105, middle), (.34, -.575, .105, middle), (-.17, -.565, .095, middle), (.18, -.57, .098, middle), (.01, -.62, .115, middle),
                 (-.25, -.71, .115, middle), (.25, -.70, .115, middle), (-.37, -.655, .075, light), (.10, -.76, .115, middle), (-.09, -.77, .120, middle),
                 (.38, -.645, .070, light), (-.20, -.79, .085, light), (.21, -.785, .085, light), (.02, -.855, .092, light), (-.10, -.68, .080, light),
                 (.13, -.665, .078, light), (-.29, -.635, .062, light), (.29, -.63, .060, light)]
        for i, (x, y, size, tone) in enumerate(front):
            tuft(x, y, size, tone, 200 + i)
        c.restore()

    def _stone(self, c, x, y, wide, tall, seed):
        """Pedra bruta, sem corte: contorno irregular, luz em cima e riscos. (x, y) é o meio da base."""
        import random
        rnd, n = random.Random(900 + seed), 9
        base = [(.62, .56, .47), (.56, .50, .43), (.67, .60, .50), (.52, .48, .42)][seed % 4]
        ring = []
        for i in range(n):
            a = 2 * math.pi * (i + rnd.uniform(-.22, .22)) / n
            sq = max(abs(math.cos(a)), abs(math.sin(a)))**.72  # entre o redondo e o quadrado
            ring.append((x + math.cos(a) / sq * wide * .5 * rnd.uniform(.93, 1.04), y - tall / 2 + math.sin(a) / sq * tall * .5 * rnd.uniform(.93, 1.04)))
        mid = [((p[0] + q[0]) / 2, (p[1] + q[1]) / 2) for p, q in zip(ring, ring[1:] + ring[:1])]
        c.move_to(*mid[-1])
        for (px, py), (qx, qy) in zip(ring, mid):
            c.curve_to(*c.get_current_point(), px, py, qx, qy)
        c.close_path()
        self._blend(c, x - wide * .2, y - tall, x + wide * .2, y, (0, *(min(1, v * 1.28) for v in base), 1), (.5, *base, 1), (1, *(v * .58 for v in base), 1))
        c.fill_preserve()
        c.set_source_rgba(*self.g0.INK, .95)
        c.set_line_width(tall * .045)
        c.stroke()
        c.set_line_width(tall * .028)
        for _ in range(4):
            a, b = x + rnd.uniform(-.28, .20) * wide, y - tall * rnd.uniform(.25, .72)
            c.set_source_rgba(*self.g0.INK, .5)
            c.move_to(a, b)
            c.line_to(a + wide * rnd.uniform(.05, .16), b + tall * rnd.uniform(-.05, .10))
            c.stroke()

    def _altar(self, c, p, second):
        """As pedras já assentadas. A que está nas mãos é desenhada com a pessoa."""
        plan = self.scene["obra"]["pedras"]
        first, k = len(STONES) - len(plan), p["px"]
        c.save()
        c.translate(p["x"], p["y"])
        c.scale(k, k)
        c.set_line_cap(1)
        c.set_line_join(1)
        c.rectangle(-.44, -.60, .88, .57)  # fundo escuro entre as pedras
        c.set_source_rgba(.20, .14, .10, 1)
        c.fill()
        for i, (x, y, wide, tall) in enumerate(STONES):
            if i >= first and second < plan[i - first]["assenta_s"]:
                continue
            self._stone(c, x, y, wide, tall, i)
        c.restore()

    def _pile(self, c, p, second):
        """Monte de pedras soltas ao lado de quem trabalha. Some a pedra que foi pega."""
        gone = {q["monte"] for q in self.scene["obra"]["pedras"] if q["pega_s"] is not None and second >= q["pega_s"]}
        kinds = {q["monte"]: len(STONES) - len(self.scene["obra"]["pedras"]) + n for n, q in enumerate(self.scene["obra"]["pedras"]) if q["pega_s"] is not None}
        c.save()
        c.translate(p["x"], p["y"])
        c.scale(p["px"], p["px"])
        c.set_line_cap(1)
        c.set_line_join(1)
        for i in reversed(range(len(PILE))):
            if i not in gone:
                x, middle, wide, tall = PILE[i]
                if i in kinds:  # é a mesma pedra que vai para o altar
                    wide, tall = STONES[kinds[i]][2:]
                    self._stone(c, x, middle + tall / 2, wide, tall, kinds[i])
                else:
                    self._stone(c, x, middle, wide, tall, 40 + i)
        c.restore()

    def _dust(self, c, p, second):
        """Um pouco de pó quando a pedra assenta."""
        plan = self.scene["obra"]["pedras"]
        for n, q in enumerate(plan):
            age = (second - q["assenta_s"]) / .7
            if not 0 <= age < 1:
                continue
            x, y, wide, _ = STONES[len(STONES) - len(plan) + n]
            for i in range(9):
                a = -math.pi * (.04 + .92 * i / 8)
                far = (.10 + .13 * story.ease(age)) * (1 + .3 * math.sin(i * 2.4))
                c.arc(p["x"] + (x + math.cos(a) * (wide * .42 + far * .7)) * p["px"], p["y"] + (y + math.sin(a) * far * .5) * p["px"],
                      p["px"] * (.045 + .075 * age) * (1 + .3 * math.sin(i * 1.7)), 0, 7)
                c.set_source_rgba(.93, .85, .68, .20 * (1 - age)**1.4)
                c.fill()

    def _loose_leaves(self, c, p, second):
        """Folhas que se soltam da copa e vão com o vento."""
        import random
        for i in range(self.scene["folhas_soltas"]):
            rnd = random.Random(700 + i)
            age = (second - .5 - i * .42) / rnd.uniform(2.6, 3.4)
            if not 0 < age < 1:
                continue
            x = p["x"] + p["px"] * (rnd.uniform(.27, .42) + 1.5 * age**1.3 + .05 * math.sin(second * 2.3 + i))
            y = p["y"] + p["px"] * (rnd.uniform(-.72, -.48) + .50 * age + .06 * math.sin(second * 3.1 + i * 2))
            c.save()
            c.translate(x, y)
            c.rotate(second * rnd.uniform(1.5, 3) + i)
            c.scale(p["px"] * .019, p["px"] * .019 * (.35 + .65 * abs(math.sin(second * 2.6 + i))))
            c.move_to(-1, 0)
            c.curve_to(-.4, -.75, .5, -.65, 1, 0)
            c.curve_to(.5, .65, -.4, .75, -1, 0)
            c.close_path()
            fade = min(1, age * 8, (1 - age) * 5)
            c.set_source_rgba(*((.37, .45, .17) if i % 2 else (.28, .36, .13)), fade)
            c.fill_preserve()
            c.set_source_rgba(.12, .13, .05, .8 * fade)
            c.set_line_width(.16)
            c.stroke()
            c.restore()

    def _tag(self, c, t):
        """Etiqueta de papel com o nome, na cor do manto da pessoa."""
        seen, wide, tall = t["visivel"], t["largura"], t["altura"]
        if seen <= 0:
            return
        x, y = t["x"], t["y"] + 12 * (1 - seen)
        root = max(x - wide / 2 + 14, min(x + wide / 2 - 14, t["cabeca"][0]))
        for thick, colour in ((9, (.98, .94, .82, seen)), (4, (*(min(1, v * 1.8) for v in t["cor"]), seen))):
            c.move_to(root, y - 4)  # fio até a cabeça: diz de quem é a etiqueta quando ela é empurrada
            c.line_to(*t["cabeca"])
            c.set_source_rgba(*colour)
            c.set_line_width(thick)
            c.stroke()
        for dx, dy, colour in ((4, 6, (.1, .05, .02, .35 * seen)), (0, 0, (.98, .94, .82, seen))):
            c.rectangle(x - wide / 2 + dx, y - tall + dy, wide, tall)
            c.set_source_rgba(*colour)
            c.fill()
        c.rectangle(x - wide / 2 + 3, y - tall + 3, wide - 6, tall - 6)
        c.set_source_rgba(*(min(1, v * 1.8) for v in t["cor"]), seen)
        c.set_line_width(3)
        c.stroke()
        self.g0.text(c, t["nome"], x, y - tall * .25, self.sc, self.scene["etiquetas"]["corpo_px"], self.g0.INK + (seen,), 0, 0, .5)

    # faixa de aviso e legenda -------------------------------

    def _notice(self, lines):
        band = self.scene["faixa"]
        _, c, layer = self.g0.surf(self.w, band["altura"])
        for i, line in enumerate(lines):
            y = band["altura"] / 2 + (i - (len(lines) - 1) / 2) * band["entrelinha_px"] + band["corpo_px"] * .32
            self.g0.text(c, line, self.w / 2, y, self.sans, band["corpo_px"], tuple(v / 255 for v in band["texto"]) + (1,))
        return layer.copy()

    def _caption(self, text, zone):
        """Texto, tempo e zona do motor; letra e contorno da legenda aprovada no G0."""
        _, c, layer = self.g0.surf(self.w, zone["band"])
        self.g0.text(c, text, self.w / 2, zone["band"] - 18, self.sans, 72, (1, .98, .92, 1), 0, 0, .5, (.06, .04, .05, .88))
        return layer.copy()

    def _screen_text(self, image, second, top):
        np, band, image = self.np, self.scene["faixa"], image.copy()
        rows = round(top)
        if rows > 0:
            full = max(rows, self.scene["faixa_uma_linha"])  # ao recolher, a faixa sobe inteira com o texto
            strip, cut = np.full((full, self.w, 3), band["fundo"], np.uint8), (band["altura"] - full) // 2
            strip[-6:] = (196, 150, 84)
            for i, (notice, layer) in enumerate(zip(self.scene["avisos"], self.stripes)):
                half = band["transicao_s"] / 2
                show = (1 if notice["entra"] == 0 else story.ease((second - notice["entra"] + half) / half))
                if i + 1 < len(self.stripes):
                    show *= 1 - story.ease((second - notice["sai"] + 2 * half) / half)
                if show > 0:
                    strip = self.g0.over(strip, (layer[cut:cut + full] * show).astype(np.uint8))
            image[:rows] = strip[full - rows:]
        for begin, end, layer in self.caps:
            if begin <= second < end:
                part = image[self.caption_y:self.caption_y + layer.shape[0]]
                part[:] = self.g0.over(part, layer)
        return image


# ---------------------------------------------------------------- comandos

def _peak_mb(who: str = "SELF") -> float:
    import resource  # só Linux e macOS; no Linux o valor vem em KB
    return resource.getrusage(getattr(resource, f"RUSAGE_{who}")).ru_maxrss / 1024


def clip(atlas: Atlas, target: Path) -> dict:
    video, begin = atlas.scene["video"], time.time()
    atlas.ready()
    part = target.with_suffix(".part.mp4")
    pipe = subprocess.Popen(
        ["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{atlas.w}x{atlas.h}", "-r", str(video["fps"]), "-i", "-",
         "-vf", "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p", "-colorspace", "bt709", "-color_primaries", "bt709",
         "-color_trc", "bt709", "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-movflags", "+faststart", str(part)], stdin=subprocess.PIPE)
    digest = hashlib.sha256()
    for n in range(atlas.scene["quadros"]):
        raw = atlas.frame(n / video["fps"]).tobytes()
        digest.update(raw)
        pipe.stdin.write(raw)
    pipe.stdin.close()
    if pipe.wait():
        raise RuntimeError("ffmpeg falhou")
    part.replace(target)
    return {"arquivo": target.name, "quadros": atlas.scene["quadros"], "segundos_de_render": round(time.time() - begin, 1),
            "pico_mb_python": round(_peak_mb()), "pico_mb_ffmpeg": round(_peak_mb("CHILDREN")), "bytes": target.stat().st_size,
            "sha256": hashlib.sha256(target.read_bytes()).hexdigest(), "sha256_dos_quadros": digest.hexdigest()}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("acao", choices=("conferir", "mapa", "amostra", "clipe"))
    parser.add_argument("pasta", type=Path, nargs="?")
    parser.add_argument("segundos", type=float, nargs="*")
    parser.add_argument("--cena", type=Path, default=TEST)
    args = parser.parse_args()
    scene = load(args.cena)
    errors = check(scene)
    for n in scene["avisos"]:
        print(f"aviso {n['id']}: {n['entra']:.2f} a {n['sai']:.2f} s")
    print("\n".join(["REPROVADO", *errors]) if errors else "CONFERE: tempos e posições. A nota é do Founder.")
    if args.acao == "conferir" or (errors and args.acao == "clipe"):
        return 1 if errors else 0
    if not args.pasta:
        parser.error("falta a PASTA")
    atlas = Atlas(scene, args.pasta.resolve())
    (atlas.folder / "out").mkdir(exist_ok=True)
    if args.acao == "mapa":
        begin = time.time()
        atlas.build()
        print(json.dumps({"pontos": [atlas.mw, atlas.mh], "mp": round(atlas.mw * atlas.mh / 1e6, 1),
                          "segundos": round(time.time() - begin, 1), "pico_mb": round(_peak_mb())}))
    elif args.acao == "amostra":
        views = [atlas.cv.resize(atlas.frame(s), (960, 540), interpolation=atlas.cv.INTER_AREA) for s in args.segundos]
        views += [views[0] * 0] * (len(views) % 2)
        sheet = atlas.np.vstack([atlas.np.hstack(views[i:i + 2]) for i in range(0, len(views), 2)])
        atlas.cv.imwrite(str(atlas.folder / "out" / "amostra.jpg"), sheet[..., ::-1])
    else:
        print(json.dumps(clip(atlas, atlas.folder / "out" / f"cena-{json.loads(args.cena.read_text(encoding='utf-8'))['cena']}.mp4"), ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
