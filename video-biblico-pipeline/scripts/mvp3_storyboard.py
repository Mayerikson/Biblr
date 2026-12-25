"""Sessão 06 do MVP3: confere o manifesto de cenas do estilo Atlas. Não gera cena, voz nem vídeo.

    python scripts/mvp3_storyboard.py                       # confere e mostra tempos, avisos e memória
    python scripts/mvp3_storyboard.py --board               # quadro no formato que o render do motor já lê
    python scripts/mvp3_storyboard.py --esquema SAIDA.png --geo PASTA   # linhas e zonas da tela, sem estilo

A pasta de --geo tem os três arquivos da Natural Earth, como em docs/mvp3/evidence/g0-atlas/README.md.
O código confere números e nomes. Não julga beleza nem leitura bíblica: isso é do Founder.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from vbp import captions, story_facts  # noqa: E402
from vbp.shot_timeline import allocate_shot_frames  # noqa: E402
from vbp.thumbnail import _luminance  # noqa: E402
from vbp.visual_bible import validate_character_bible  # noqa: E402

MANIFEST = ROOT / "docs/mvp3/evidence/s06-storyboard/manifesto.json"
FACTS = ROOT / "docs/mvp3/evidence/s05-roteiro/abraao.json"
DEPTH = 1.7                 # distância da câmera do G0 (atlas.py, classe Cam)
BUILD_MB_PER_MP = 100       # medido em 25/12/2026 nos dois mapas do G0; ver medicoes.json
FRAME_SECONDS = (.20, .33)  # sessão 01, menor e maior média por cena
READ_AT = {"canaa_largo": .6, "canaa_perto": 1.0, "siquem": 1.0}  # momento em que o nome precisa estar livre; os outros, no início


def load(path: Path = MANIFEST) -> dict:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def ease(u: float) -> float:
    u = min(1.0, max(0.0, u))
    return u * u * (3 - 2 * u)


def camera_at(camera: dict, u: float) -> dict:
    """Quadros-chave de t=0 a t=1, com a mesma curva suave do G0."""
    keys = camera["quadros"]
    for a, b in zip(keys, keys[1:]):
        if u <= b["t"]:
            q = ease((u - a["t"]) / (b["t"] - a["t"]))
            return {k: a[k] + (b[k] - a[k]) * q for k in a}
    return keys[-1]


def project(cam: dict, lat_ref: float, lon: float, lat: float, size: tuple[int, int]) -> tuple[float, float]:
    """Longitude e latitude para pixel. É a conta da classe Cam do G0, com a largura em graus e não em pixels."""
    w, h = size
    x = (lon - cam["lon"]) * math.cos(math.radians(lat_ref)) / cam["largura"]
    y = (cam["lat"] - lat) / cam["largura"]
    c, s = math.cos(cam["giro"]), math.sin(cam["giro"])
    x, y = c * x - s * y, s * x + c * y
    z = DEPTH - math.sin(cam["inclinacao"]) * y
    return w / 2 + DEPTH * w * x / z, h * cam["alvo_y"] + DEPTH * w * math.cos(cam["inclinacao"]) * y / z


def centred(cam: dict, shift: float, size: tuple[int, int]) -> dict:
    """Câmera com o centro na área livre abaixo da faixa de aviso, como no desenho da sessão 07."""
    return {**cam, "alvo_y": (shift + (size[1] - shift) * cam["alvo_y"]) / size[1]}


def band_height(data: dict, notice: dict | None) -> int:
    if not notice:
        return 0
    lines = next(a["linhas"] for a in data["avisos"] if a["id"] == notice["id"])
    return data["faixa_aviso"]["altura" if len(lines) > 1 else "altura_uma_linha"]


def footprint(cam: dict, lat_ref: float, size: tuple[int, int]) -> list[tuple[float, float]]:
    """Os quatro cantos da tela em longitude e latitude."""
    w, h = size
    corners = []
    for sx, sy in ((0, 0), (w, 0), (w, h), (0, h)):
        a = (sy - h * cam["alvo_y"]) / (DEPTH * w)
        y = a * DEPTH / (math.cos(cam["inclinacao"]) + a * math.sin(cam["inclinacao"]))
        x = (sx - w / 2) / (DEPTH * w) * (DEPTH - math.sin(cam["inclinacao"]) * y)
        c, s = math.cos(cam["giro"]), math.sin(cam["giro"])
        x, y = c * x + s * y, -s * x + c * y
        corners.append((cam["lon"] + x * cam["largura"] / math.cos(math.radians(lat_ref)), cam["lat"] - y * cam["largura"]))
    return corners


def along(points: list[list[float]], u: float) -> tuple[float, float]:
    """Ponto da rota na fração u do comprimento, em linha quebrada."""
    steps = [math.dist(a, b) for a, b in zip(points, points[1:])]
    left = min(1.0, max(0.0, u)) * sum(steps)
    for (a, b), step in zip(zip(points, points[1:]), steps):
        if left <= step:
            return a[0] + (b[0] - a[0]) * left / step, a[1] + (b[1] - a[1]) * left / step
        left -= step
    return tuple(points[-1])


def figure_at(data: dict, scene: dict, figure: dict, u: float) -> tuple[float, float]:
    where = figure["onde"]
    if "lugar" in where:
        place = data["lugares"][where["lugar"]]
        return place["lon"] + where["desvio"][0], place["lat"] + where["desvio"][1]
    if "ponto" in where:
        return along(data["rotas"][where["rota"]]["pontos"], where["ponto"])
    leg = next(r for r in scene["rota"] if r["id"] == where["rota"])
    return along(data["rotas"][where["rota"]]["pontos"], leg["de"] + (leg["ate"] - leg["de"]) * ease(u) - where["atraso"])


def timeline(data: dict, pace: float) -> list[dict]:
    """Tempo estimado por cena, em quadros, com o mesmo arredondamento do render."""
    rate, cuts = data["video"]["taxa_audio"], [0]
    speech = [len(s["texto"].split()) / pace * 60 for s in data["cenas"]]
    for scene, spoken in zip(data["cenas"], speech):
        cuts.append(cuts[-1] + round((spoken + scene["pausa_s"]) * rate))
    frames = allocate_shot_frames(cuts, sample_rate=rate, fps=data["video"]["fps"], total_samples=cuts[-1])
    return [{"id": s["id"], "inicio": f["start_frame"], "fim": f["end_frame"], "fala_s": spoken, "pausa_s": s["pausa_s"]}
            for s, f, spoken in zip(data["cenas"], frames, speech)]


def notices(data: dict, pace: float) -> list[dict]:
    """Quadros de cada aviso. O primeiro cede ao segundo quando a legenda traz a palavra, mas nunca abaixo do limite de leitura."""
    fps, band, rows, free = data["video"]["fps"], data["faixa_aviso"], timeline(data, pace), 0.0
    result = []
    for notice in data["avisos"]:
        anchor, scene = notice["ancora"], next(s for s in data["cenas"] if s["id"] == notice["ancora"]["cena"])
        row = next(r for r in rows if r["id"] == anchor["cena"])
        begin = row["inicio"] / fps
        if "legenda_com" in anchor:
            cues = captions.split_cues([(0, round((row["fim"] - row["inicio"]) / fps * 1000), scene["texto"])],
                                       captions.layout(data["video"]["largura"], data["video"]["altura"])["words"])
            begin += next(s for s, _, t in cues if anchor["legenda_com"] in [w.strip(".,") for w in t.split()]) / 1000
        else:
            begin += anchor["segundo"]
        rate = band["caracteres_por_s_limite" if "cede_para" in notice else "caracteres_por_s"]
        reading = len(" ".join(notice["linhas"])) / rate
        first = math.ceil(max(begin, free) * fps - 1e-6)
        if result and data["avisos"][len(result) - 1].get("cede_para") == notice["id"]:
            result[-1]["sai"] = first  # sem intervalo: um aviso troca pelo outro
        last = first + math.ceil(max(reading + band["transicao_s"], notice.get("dura_s", 0)) * fps - 1e-6)
        free = last / fps
        result.append({"id": notice["id"], "entra": first, "sai": last, "leitura_s": round(reading, 2)})
    return result


def contrast(a, b) -> float:
    high, low = sorted((_luminance(a), _luminance(b)), reverse=True)
    return (high + .05) / (low + .05)


def map_size(area: dict) -> tuple[int, int]:
    west, east, south, north = area["limites"]
    return (round((east - west) * math.cos(math.radians(area["lat_ref"])) * area["px_por_grau"]),
            round((north - south) * area["px_por_grau"]))


def check(data: dict) -> list[str]:
    """Erros do manifesto. Vazio quer dizer que os números e os nomes fecham, não que a cena é boa."""
    errors: list[str] = []
    video, scenes = data["video"], data["cenas"]
    size = (video["largura"], video["altura"])
    raw = (ROOT / data["roteiro"]["arquivo"]).read_bytes()
    script = json.loads(raw)["frases"]
    if hashlib.sha256(raw).hexdigest() != data["roteiro"]["sha256"]:
        errors.append("o roteiro mudou depois do manifesto")
    if " ".join(s["texto"] for s in scenes) != " ".join(x["texto"] for x in script):
        errors.append("a narração das cenas difere do roteiro aprovado")
    for scene in scenes:
        said = [x["fato"] for x in script if x["texto"] in scene["texto"]]
        if not said or list(dict.fromkeys(said)) != scene["fatos"]:
            errors.append(f"cena {scene['id']}: fatos não batem com as frases")
    errors += story_facts.check({"frases": script}, story_facts.load(FACTS))
    if [s["id"] for s in scenes] != list(range(1, len(scenes) + 1)):
        errors.append("cenas fora de ordem")

    known = set(validate_character_bible([{k: p[k] for k in ("entity_id", "identity_version", "appearance",
                                                             "wardrobe_version", "wardrobe")} for p in data["personagens"]]))
    gone: set[str] = set()
    zone, band = captions.layout(*size), data["faixa_aviso"]
    caption_top = zone["bottom"] - zone["band"]
    if band["y"] + band["altura"] > caption_top:
        errors.append("a faixa de aviso encosta na legenda")
    if contrast(band["fundo"], band["texto"]) < 7:
        errors.append("contraste do aviso abaixo de 7")
    if band["corpo_px"] < zone["size"]:
        errors.append("letra do aviso menor que a da legenda")

    for pace_name in ("nominal_ppm", "lento_ppm", "rapido_ppm"):
        pace = data["ritmo"][pace_name]
        rows, shown = timeline(data, pace), notices(data, pace)
        if rows[-1]["fim"] > data["ritmo"]["limite_s"] * video["fps"]:
            errors.append(f"passa de {data['ritmo']['limite_s']} s a {pace} palavras por minuto")
        if any(b["entra"] < a["sai"] for a, b in zip(shown, shown[1:])):
            errors.append("dois avisos ao mesmo tempo")
        for scene, row in zip(scenes, rows):
            area = data["mapas"][scene["camera"]["mapa"]]
            west, east, south, north = area["limites"]
            cues = captions.split_cues([(0, 1000, scene["texto"])], zone["words"])
            single = all(len(t) <= 42 for _, _, t in cues)  # cabe em uma linha: a legenda ocupa menos altura
            floor = zone["bottom"] - round(zone["size"] * 1.35) if single else caption_top
            for step in range(21):
                u = step / 20
                frame = row["inicio"] + u * (row["fim"] - row["inicio"])
                shift = band_height(data, next((n for n in shown if n["entra"] <= frame < n["sai"]), None))
                cam = centred(camera_at(scene["camera"], u), shift, size)
                if any(not (west < lo < east and south < la < north) for lo, la in footprint(cam, area["lat_ref"], size)):
                    errors.append(f"cena {scene['id']}: câmera sai do mapa {scene['camera']['mapa']} em t={u:.2f}")
                    break
                spots = [(name, data["rotulos"][name]["lon"], data["rotulos"][name]["lat"], 40) for name in scene["rotulos"]
                         if u == READ_AT.get(name, 0.0)]
                spots += [(f["id"], *figure_at(data, scene, f, u), 150) for i, f in enumerate(scene["figuras"]) if i == 0 or u == 1]
                spots += [(o["id"], *figure_at(data, scene, o, u), 150) for o in scene["objetos"] if u == 1]
                for name, lon, lat, head in spots:
                    x, y = project(cam, area["lat_ref"], lon, lat, size)
                    if not (60 <= x <= size[0] - 60 and shift + head <= y <= floor):
                        errors.append(f"cena {scene['id']}: {name} fora da área livre em t={u:.2f} ({x:.0f}, {y:.0f})")

    for scene in scenes:
        cast = {f["id"] for f in scene["figuras"]}
        if cast - known:
            errors.append(f"cena {scene['id']}: figura sem ficha: {', '.join(sorted(cast - known))}")
        if cast & gone:
            errors.append(f"cena {scene['id']}: figura que já saiu da história: {', '.join(sorted(cast & gone))}")
        gone |= {f["id"] for f in scene["figuras"] if "sumir" in f["acao"]}
        if not scene["acao"] or not scene["contrato"]["mostra"] or not scene["contrato"]["nao_mostra"]:
            errors.append(f"cena {scene['id']}: contrato incompleto")
        if set(scene["lugares"]) - set(data["lugares"]):
            errors.append(f"cena {scene['id']}: lugar desconhecido")
        if data["mapas"][scene["camera"]["mapa"]]["cenas"].count(scene["id"]) != 1:
            errors.append(f"cena {scene['id']}: mapa não declara a cena")
    return list(dict.fromkeys(errors))


def board(data: dict) -> dict:
    """O que o render atual já lê. Câmera, rota e figuras são do Atlas, que entrega o clipe pronto."""
    keys = ("id", "texto", "plano", "movimento", "native_clip")
    return {"cenas": [{k: scene[k] for k in keys} for scene in data["cenas"]]}


def report(data: dict) -> str:
    fps, lines = data["video"]["fps"], []
    names = {"nominal_ppm": "nominal", "lento_ppm": "lento", "rapido_ppm": "rápido"}
    for key, name in names.items():
        rows = timeline(data, data["ritmo"][key])
        lines.append(f"{name}, {data['ritmo'][key]} ppm: {rows[-1]['fim'] / fps:.2f} s")
        for n in notices(data, data["ritmo"][key]):
            lines.append(f"  aviso {n['id']}: quadros {n['entra']} a {n['sai']} ({n['entra'] / fps:.2f} a {n['sai'] / fps:.2f} s), leitura {n['leitura_s']} s")
    for row in timeline(data, data["ritmo"]["nominal_ppm"]):
        count = row["fim"] - row["inicio"]
        lines.append(f"cena {row['id']}: quadros {row['inicio']} a {row['fim']}, {count / fps:.2f} s; "
                     f"render estimado {count * FRAME_SECONDS[0]:.0f} a {count * FRAME_SECONDS[1]:.0f} s")
    for name, area in data["mapas"].items():
        w, h = map_size(area)
        lines.append(f"mapa {name}: {w}x{h}, {w * h / 1e6:.1f} MP; pico estimado ao desenhar {w * h / 1e6 * BUILD_MB_PER_MP / 1000:.1f} GB; "
                     f"carregado {w * h * 4 / 1e6:.0f} MB")
    band = data["faixa_aviso"]
    lines.append(f"contraste do aviso: {contrast(band['fundo'], band['texto']):.1f}")
    return "\n".join(lines)


def sketch(data: dict, geo: Path, target: Path) -> None:
    """Folha de linhas: litoral, rios, rota, pontos e zonas da tela. Serve à revisão; não é o estilo Atlas."""
    import cv2
    import numpy as np
    size = (data["video"]["largura"], data["video"]["altura"])
    layers = {n: json.loads((geo / f"ne_10m_{n}.json").read_text(encoding="utf-8"))["features"]
              for n in ("land", "lakes", "rivers_lake_centerlines")}
    lines = []
    for feature in layers["land"] + [f for f in layers["lakes"] if f["properties"].get("name") in data["geografia"]["lagos_naturais"]]:
        g = feature["geometry"]
        lines += [("coast", ring) for poly in ([g["coordinates"]] if g["type"] == "Polygon" else g["coordinates"]) for ring in poly]
    for feature in layers["rivers_lake_centerlines"]:
        g = feature["geometry"]
        if g and feature["properties"].get("name") in data["geografia"]["rios"]:
            lines += [("river", part) for part in ([g["coordinates"]] if g["type"] == "LineString" else g["coordinates"])]
    from PIL import Image, ImageDraw
    from vbp.thumbnail import _font
    rows, shown, panels = timeline(data, data["ritmo"]["nominal_ppm"]), notices(data, data["ritmo"]["nominal_ppm"]), []
    band, zone = data["faixa_aviso"], captions.layout(*size)
    colours = {p["entity_id"]: tuple(round(min(1, c * 1.7) * 255) for c in p["desenho"]["cor"]) for p in data["personagens"]}
    for scene, row in zip(data["cenas"], rows):
        area = data["mapas"][scene["camera"]["mapa"]]
        for u in (0.04, 1.0):
            frame = row["inicio"] + u * (row["fim"] - row["inicio"] - 1)
            notice = next((n for n in shown if n["entra"] <= frame < n["sai"]), None)
            shift = band_height(data, notice)
            cam = centred(camera_at(scene["camera"], u), shift, size)
            to = lambda lo, la: tuple(round(v) for v in project(cam, area["lat_ref"], lo, la, size))  # noqa: E731
            image = np.full((size[1], size[0], 3), 244, np.uint8)
            west, east, south, north = area["limites"]
            for kind, points in lines:
                run: list = []
                for lon, lat, *_ in points + [(999, 999)]:
                    if west - 1 < lon < east + 1 and south - 1 < lat < north + 1:
                        run.append(to(lon, lat))
                        continue
                    if len(run) > 1:
                        cv2.polylines(image, [np.array(run, np.int32)], False, (90, 90, 90) if kind == "coast" else (90, 150, 200), 4, cv2.LINE_AA)
                    run = []
            for leg in scene["rota"]:
                path = data["rotas"][leg["id"]]["pontos"]
                head = leg["de"] + (leg["ate"] - leg["de"]) * ease(u)
                cv2.polylines(image, [np.array([to(*along(path, head * i / 80)) for i in range(81)], np.int32)], False, (200, 90, 20), 9, cv2.LINE_AA)
            picture = Image.fromarray(image)
            pen = ImageDraw.Draw(picture)
            for figure in reversed(scene["figuras"]):
                x, y = to(*figure_at(data, scene, figure, u))
                pen.polygon([(x - 24, y), (x + 24, y), (x, y - 100)], fill=colours[figure["id"]])
                pen.ellipse((x - 15, y - 122, x + 15, y - 92), fill=colours[figure["id"]])
            for item in scene["objetos"]:
                x, y = to(*figure_at(data, scene, item, u))
                if item["id"] == "altar":
                    pen.rectangle((x - 50, y - 60, x + 50, y), outline=(60, 50, 40), width=6)
                else:
                    pen.line((x, y, x, y - 90), fill=(60, 80, 40), width=12)
                    pen.ellipse((x - 100, y - 230, x + 100, y - 80), outline=(60, 80, 40), width=6)
            for name in scene["rotulos"]:
                label = data["rotulos"][name]
                x, y = to(label["lon"], label["lat"])
                if data["lugares"][label["lugar"]]["tipo"] == "ponto":
                    pen.ellipse((x - 14, y - 14, x + 14, y + 14), fill=(170, 30, 20))
                    left = label.get("lado") == "esquerda"
                    pen.text((x + (-26 if left else 26), y), data["lugares"][label["lugar"]]["nome"], font=_font(50), fill=(30, 20, 10),
                             anchor="rm" if left else "lm")
                else:
                    pen.text((x, y), data["lugares"][label["lugar"]]["nome"], font=_font(50), fill=(30, 20, 10), anchor="mm")
            pen.rectangle((0, zone["bottom"] - zone["band"], size[0], zone["bottom"]), outline=(150, 150, 150), width=4)
            pen.text((size[0] / 2, zone["bottom"] - 50), "zona da legenda", font=_font(44), fill=(130, 130, 130), anchor="mm")
            if notice:
                pen.rectangle((0, 0, size[0], shift), fill=tuple(band["fundo"]))
                text = next(a["linhas"] for a in data["avisos"] if a["id"] == notice["id"])
                for i, line in enumerate(text):
                    y = shift / 2 + (i - (len(text) - 1) / 2) * band["entrelinha_px"]
                    pen.text((size[0] / 2, y), line, font=_font(band["corpo_px"]), fill=tuple(band["texto"]), anchor="mm")
            pen.text((40, size[1] - 66), f"cena {scene['id']}, {'início' if u < .5 else 'fim'}", font=_font(48), fill=(0, 0, 0))
            pen.rectangle((0, 0, size[0] - 1, size[1] - 1), outline=(0, 0, 0), width=5)
            panels.append(picture.resize((640, 360), Image.LANCZOS))
    sheet = Image.new("RGB", (640 * 4, 360 * math.ceil(len(panels) / 4)), "white")
    for i, panel in enumerate(panels):
        sheet.paste(panel, (640 * (i % 4), 360 * (i // 4)))
    sheet.quantize(255, method=Image.Quantize.FASTOCTREE).save(target)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--manifesto", type=Path, default=MANIFEST)
    parser.add_argument("--board", action="store_true")
    parser.add_argument("--esquema", type=Path)
    parser.add_argument("--geo", type=Path)
    args = parser.parse_args()
    data = load(args.manifesto)
    if args.board:
        print(json.dumps(board(data), ensure_ascii=False, indent=1))
        return 0
    if args.esquema:
        if not args.geo:
            parser.error("--esquema precisa de --geo")
        sketch(data, args.geo, args.esquema)
    errors = check(data)
    print(report(data))
    print("\n".join(["REPROVADO"] + errors) if errors else "CONFERE: números e nomes. A aprovação é do Founder.")
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
