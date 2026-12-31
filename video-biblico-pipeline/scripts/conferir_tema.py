#!/usr/bin/env python3
"""Confere um tema digitado antes de gastar horas de motor: SERVE, SERVE COM RISCO, NÃO SERVE ou NÃO DEU PARA CONFERIR.

    python scripts/conferir_tema.py --saida PASTA --tema "Por que o céu fica vermelho?" [--cenas "pôr do sol, nuvens"] --confirm-network

A IA local (a mesma do motor) divide o tema em cenas, olha três quadros de cada vídeo SEM saber o que era esperado e só depois
compara o que viu com as cenas. Se recusou um vídeo cujo título cita a cena, olha de novo, já sabendo o título. Conta apenas o que foi confirmado. Busca, licença e quadros vêm de vbp/motor/cenas.py; a procura
vem do radar. No GitHub roda em etapas, com duas máquinas olhando metade cada uma: --etapa procurar, --etapa olhar --parte 1/2 e 2/2, --etapa juntar. Baixa só a versão mais leve de cada vídeo e apaga em seguida, não julga beleza e não usa chave. Falta de resposta nunca vira zero.
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import re
import sys
import threading
import time
import urllib.parse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
spec = importlib.util.spec_from_file_location("radar", ROOT / "scripts" / "radar.py")
radar = importlib.util.module_from_spec(spec)
spec.loader.exec_module(radar)

from vbp.motor import cenas, critico, elenco  # noqa: E402
from vbp.motor.revisor import simples  # noqa: E402
from vbp.motor.texto import ask, patient  # noqa: E402

SERVE, RISCO, NAO, SEM = "SERVE", "SERVE COM RISCO", "NÃO SERVE", "NÃO DEU PARA CONFERIR"
MINIMO, BOM, POR_CENA = 6, 12, 2   # 6 é o mínimo do radar e 60% de um vídeo de 10 cenas; o motor aceita até 40% de imagem parada
OLHAR = 36                         # vídeos olhados por tema, divididos entre as cenas
TEMPO = 1500.0                     # segundos para cada máquina olhar a parte dela; o que sobrar aparece como não olhado
SOLTAR = 4                         # a cada quantos vídeos o modelo sai da memória, como no crítico do motor
REAL = "real"


def clean(value: object, size: int) -> str:
    return re.sub(r"\s+", " ", str(value or "")).strip()[:size]


def curto(prompt: str, temperature: float = 0, images: list[str] | None = None) -> object:
    """A IA local com tamanho máximo de resposta. O plano, com até 6 cenas, precisa do dobro."""
    return ask(prompt, temperature, images, critico.RESPOSTA * (2 if "documentário curto" in prompt else 1))


class Memoria:
    """Menor memória livre, em GB, desde a última leitura. Olha a cada segundo, porque o pico acontece no meio da resposta."""
    def __init__(self, read=None):
        self.read, self.low, self.lock = read or self.now, None, threading.Lock()

    @staticmethod
    def now() -> float | None:
        try:
            return round(int(re.search(r"MemAvailable:\s+(\d+)", Path("/proc/meminfo").read_text())[1]) / 1048576, 2)
        except (OSError, TypeError):
            return None

    def sample(self) -> None:
        value = self.read()
        with self.lock:
            if value is not None:
                self.low = value if self.low is None else min(self.low, value)

    def take(self) -> float | None:
        self.sample()
        with self.lock:
            low, self.low = self.low, None
        return low

    def watch(self) -> "Memoria":
        def run():
            while True:
                self.sample()
                time.sleep(1)
        threading.Thread(target=run, daemon=True).start()
        return self


# ---------------------------------------------------------------- plano
def typed_scenes(text: str) -> list[str]:
    names = [clean(n, 80) for n in text.split(",") if n.strip()]
    if len(names) > 6 or any(len(n) < 3 for n in names):
        raise ValueError("em cenas, escreva até 6 nomes separados por vírgula")
    return names


def plan(theme: str, wanted: list[str], think=ask) -> dict:
    """Divide o tema em coisas que uma câmera consegue filmar."""
    rule = (f"Use exatamente estas cenas, nesta ordem, com estes nomes: {json.dumps(wanted, ensure_ascii=False)}.\n" if wanted else
            "Escolha de 3 a 4 cenas diferentes, cada uma com uma coisa concreta que uma câmera filma. Escolha coisas fáceis de filmar a olho nu. Nada de ideia abstrata, desenho, gráfico, reconstituição ou coisa invisível.\n")
    answer = think(f"Um documentário curto vai responder a este tema: \"{theme}\". Preciso saber se existe filmagem real para ele.\n{rule}"
                   "Responda só JSON: {\"cenas\": [{\"nome\": \"nome curto em português\", \"buscas\": [2 buscas em inglês, de 1 a 3 palavras, a primeira só com o nome da coisa], "
                   "\"mostra\": \"em inglês, o que precisa aparecer na imagem, em uma frase\", \"palavras\": [2 a 5 nomes em inglês específicos dessa coisa, no singular; nunca palavra genérica como animal, bird, rock, nature, light ou thing], "
                   "\"principal\": true só na cena que mostra a própria coisa de que o tema fala}], "
                   "\"artigo\": \"título do artigo da Wikipédia em português sobre o assunto do tema\", "
                   "\"marca\": \"nome de jogo, filme, empresa ou personagem com dono citado no tema, ou vazio\"}\n"
                   "Se o tema fala de um ser ou objeto, a cena principal é ele vivo ou real. Estátua, esqueleto, reconstrução, animação e desenho não valem, mesmo que ele não exista mais.", .1)
    rows = []
    for n, item in enumerate((answer.get("cenas") if isinstance(answer, dict) else None) or []):
        if not isinstance(item, dict):
            continue
        row = {"nome": wanted[n] if n < len(wanted) else clean(item.get("nome"), 80), "buscas": [clean(q, 60) for q in item.get("buscas") or [] if clean(q, 60)][:2],
               "mostra": clean(item.get("mostra"), 240), "palavras": [clean(w, 40) for w in item.get("palavras") or [] if clean(w, 40)][:8], "principal": item.get("principal") is True}
        if row["nome"] and row["buscas"] and row["mostra"] and row["palavras"]:
            rows.append(row)
    rows = rows[:len(wanted) or 4]
    if len(rows) < (len(wanted) or 2):
        raise RuntimeError("a IA local não conseguiu dividir o tema em cenas")
    if not any(r["principal"] for r in rows):
        rows[0]["principal"] = True
    brand = clean(answer.get("marca"), 60)
    return {"cenas": rows, "artigo": clean(answer.get("artigo"), 120), "marca": brand if brand and simples(brand) in simples(theme) else None}   # marca que o tema não cita é invenção


# ---------------------------------------------------------------- busca
def search(scenes: list[dict], sources=(cenas.commons, cenas.nasa), pause: float = 1.5) -> tuple[list[dict], list[str]]:
    """Vídeos com licença livre, cada um uma vez. Acervo sem resposta é tentado de novo e, se continuar, fica registrado."""
    pool, tasks, failed = {}, [(n, q, s) for n, scene in enumerate(scenes) for q in dict.fromkeys(scene["buscas"]) for s in sources], []
    for last in (False, True):
        again = []
        for n, query, source in tasks:
            try:
                for row in source(query, "video", 40 if source.__name__ == "commons" else 5):
                    pool.setdefault(row["id"], row | {"buscada": n})
            except Exception as exc:  # noqa: BLE001 - uma busca com erro não derruba as outras
                again.append((n, query, source))
                if last:
                    failed.append(f"{source.__name__}: {query} ({type(exc).__name__})")
            time.sleep(pause)
        if not again:
            break
        tasks = again
        cenas.patience["resta"] = max(cenas.patience["resta"], 160.0)
        time.sleep(pause * 10)   # as que falharam esperam o fim da fila
    return list(pool.values()), failed


def queue(rows: list[dict], scenes: list[dict], total: int = OLHAR) -> list[dict]:
    """Uma de cada cena por vez, começando pelos arquivos cujo título já cita a cena."""
    lines = [sorted((r for r in rows if r["buscada"] == n), key=lambda r: not named(s, r["titulo"])) for n, s in enumerate(scenes)]
    return [line[k] for k in range(max(map(len, lines), default=0)) for line in lines if k < len(line)][:total]


def sheet(row: dict, target: Path) -> bool:
    """Três quadros do vídeo, um embaixo do outro, em uma imagem só."""
    source, light = row.get("minima") or row["leve"], target.with_suffix(".video")
    if elenco.baixar(source, light):   # um arquivo por vez: o Commons bloqueia muitos pedidos pequenos
        source = str(light)
    elif row["id"].startswith("commons:"):
        return False
    try:
        return frames(row, source, target)
    finally:
        light.unlink(missing_ok=True)


def frames(row: dict, source: str, target: Path) -> bool:
    from PIL import Image
    length = row.get("duracao") or cenas.duration(source)
    if length < 4:
        return False
    row["duracao"], shots = length, []
    for part in (.2, .5, .8):
        shot = target.with_name(f"{target.stem}-{int(part * 10)}.jpg")
        if cenas.frame(source, length * part, shot):
            shots.append(shot)
    if len(shots) < 2:
        return False
    images = [Image.open(s).convert("RGB").resize((448, 252)) for s in shots]
    whole = Image.new("RGB", (448, 252 * len(images)))
    for n, image in enumerate(images):
        whole.paste(image, (0, 252 * n))
    whole.save(target, "JPEG", quality=88)
    for shot in shots:
        shot.unlink()
    return True


# ---------------------------------------------------------------- olhar e comparar
def blind(image: Path, think=ask) -> dict:
    """A pergunta não conta o tema nem o título, para não induzir a resposta."""
    answer = think("These frames come from one video, top to bottom. Say only what is clearly visible; do not guess what the video is about.\n"
                   "Answer JSON only: {\"see\": \"one sentence with the main things visible\", \"things\": [\"up to 6 common English nouns, main one first\"], "
                   "\"kind\": \"real\" if it is camera footage of the real world, \"animation\" for computer graphics, drawing or game, \"text\" for slides, maps, charts or title cards, "
                   "\"person\" if someone talking to the camera is the main thing}", 0, [cenas.picture(image)])
    answer = answer if isinstance(answer, dict) else {}
    things = answer.get("things") if isinstance(answer.get("things"), list) else []
    return {"ve": clean(answer.get("see"), 300), "coisas": [clean(t, 40) for t in things[:6]], "tipo": clean(answer.get("kind"), 20).lower()}


def named(scene: dict, *texts: object) -> bool:
    plain = simples(" . ".join(str(t or "") for t in texts))
    return any(re.search(rf" {re.escape(simples(w).strip())}(s|es)? ", plain) for w in scene["palavras"] if simples(w).strip())


def judge(scenes: list[dict], rows: list[dict], think=ask) -> None:
    """Compara só as descrições. O vídeo precisa das duas coisas: a imagem combinar e o nome aparecer no que foi visto ou no próprio arquivo."""
    listed = "\n".join(f"{n}. {s['mostra']}" for n, s in enumerate(scenes, 1))
    ready = []
    for row in rows:
        if row["olhar"]["tipo"] != REAL:
            row["recusa"] = {"animation": "é animação, desenho ou jogo", "text": "é texto, mapa ou gráfico", "person": "é alguém falando para a câmera"}.get(row["olhar"]["tipo"], "a IA não soube dizer se é filmagem")
        else:
            ready.append(row)
    for at in range(0, len(ready), 4):
        part = ready[at:at + 4]
        videos = "\n".join(f"{n}. SEEN: {r['olhar']['ve']} THINGS: {', '.join(r['olhar']['coisas'])}." for n, r in enumerate(part, 1))
        try:
            answer = think(f"Scenes wanted:\n{listed}\n\nVideos, described by someone who did not know what was wanted:\n{videos}\n\n"
                           "For each video, list every scene it can illustrate. The thing of the scene, with its color and light when the scene asks for them, must be in SEEN; do not guess what is not written there. "
                           "A satellite image or a map never illustrates a scene on the ground. Use an empty list when no scene fits. Be strict.\n"
                           "Answer JSON only: {\"videos\": [{\"n\": number, \"scenes\": [scene numbers], \"why\": \"por que não serve, em português, até 10 palavras\"}]}", 0)
            by = {int(v["n"]): v for v in answer["videos"] if isinstance(v, dict) and str(v.get("n", "")).isdigit()}
        except Exception:  # noqa: BLE001 - sem julgamento não é recusa
            by = {}
        for n, row in enumerate(part, 1):
            item = by.get(n)
            if not item or not isinstance(item.get("scenes"), list):
                row["sem_resposta"] = True
                continue
            picks = sorted({int(p) - 1 for p in item["scenes"] if str(p).isdigit() and 0 < int(p) <= len(scenes)})
            sure = [p for p in picks if named(scenes[p], row["olhar"]["ve"], " . ".join(row["olhar"]["coisas"]), row["titulo"], row.get("descricao"))]
            if sure:
                row["cenas"] = sure
            elif picks:
                row["recusa"] = f"parece {scenes[picks[0]]['nome']}, mas nem a imagem nem o arquivo confirmam"
            else:
                row["recusa"] = clean(item.get("why"), 160) or "não mostra nenhuma das cenas"


def second_look(scenes: list[dict], rows: list[dict], folder: Path, think=ask, rest=lambda: None) -> None:
    """O olhar cego não sabe dar nome a tudo: chamou obsidiana de rocha escura. Quando o título cita a cena, pergunta de novo, com a imagem.
    O título sozinho nunca confirma: a coisa precisa aparecer em pelo menos dois dos três quadros."""
    todo = [(r, wanted) for r in rows if "recusa" in r and r["olhar"]["tipo"] == REAL and (wanted := [n for n, s in enumerate(scenes) if named(s, r["titulo"])])]
    for k, (row, wanted) in enumerate(todo, 1):
        for n in wanted[:2]:
            try:
                answer = think(f"These frames come from one video, top to bottom. The file is titled {json.dumps(clean(row['titulo'], 140), ensure_ascii=False)}. A title often names something that is not visible, "
                               "so the frames decide. The title only helps to give the right name to something you do see.\n"
                               f"Wanted: {scenes[n]['mostra']} Filmed from the ground or from an aircraft, never a satellite image, a map or a drawing.\n"
                               "Answer JSON only: {\"visible\": \"what the frames show, in one short sentence\", \"frames\": how many of the frames clearly show the wanted thing itself, from 0 to 3}", 0,
                               [cenas.picture(folder / f"{row['n']:03d}.jpg")])
                shown = int(answer["frames"])
            except Exception:  # noqa: BLE001 - sem resposta não muda a recusa, que já tem motivo
                continue
            row["segundo_olhar"] = clean(answer.get("visible"), 200)
            if shown >= 2:
                row.setdefault("cenas", []).append(n)
        if "cenas" in row:
            row.pop("recusa")
        print(f"segundo olhar, vídeo {row['n']}: {'confirmado' if 'cenas' in row else 'recusado'}; {row.get('segundo_olhar', 'sem resposta')[:90]}", file=sys.stderr, flush=True)
        if k % SOLTAR == 0:
            rest()


def look(rows: list[dict], folder: Path, limit: float = TEMPO, see=blind, make=sheet, clock=time.monotonic, memory=None, rest=lambda: None) -> None:
    """Solta o modelo a cada SOLTAR vídeos."""
    folder.mkdir(parents=True, exist_ok=True)
    began = clock()

    def prepare(row):
        if clock() - began > limit:
            return None
        try:
            return make(row, folder / f"{row['n']:03d}.jpg")
        except Exception:  # noqa: BLE001 - vídeo fora do ar
            return False
    with ThreadPoolExecutor(1) as pool:
        for n, row in enumerate(rows, 1):
            row.setdefault("n", n)
        for k, (row, ready) in enumerate(zip(rows, pool.map(prepare, rows)), 1):
            if ready is None or clock() - began > limit:
                row["nao_olhado"] = True
                continue
            try:
                if not ready:
                    raise ValueError("vídeo sem quadros")
                row["olhar"] = see(folder / f"{row['n']:03d}.jpg")
            except Exception:  # noqa: BLE001 - sem quadros ou sem resposta não é recusa
                row["sem_resposta"] = True
            row["memoria"] = memory.take() if memory else None
            print(f"[{clock() - began:4.0f} s] vídeo {row['n']}; menor memória livre {row['memoria']} GB; " + (f"{row['olhar']['tipo']}: {row['olhar']['ve'][:80]}" if "olhar" in row else "sem resposta"), file=sys.stderr, flush=True)
            if k % SOLTAR == 0:
                rest()


# ---------------------------------------------------------------- procura e resposta
def demand(cfg: dict, article: str, now: datetime, source=None, find=patient) -> dict:
    """Leitura do assunto na Wikipédia em português e inglês e buscas em alta. Reusa as contas do radar."""
    out = {"artigos": {}, "leitura": {}, "em_alta": [], "erro": None}
    try:
        base = "https://pt.wikipedia.org/w/api.php?format=json&action=query&"
        hits = find(base + "list=search&srlimit=1&srsearch=" + urllib.parse.quote(article))["query"]["search"] if article else []
        if not hits:
            return out | {"erro": "nenhum artigo em português"}
        names = {"tema": {"pt": {"artigo": hits[0]["title"], "nome": hits[0]["title"]}}}
        page = next(iter(find(base + "prop=langlinks&lllang=en&titles=" + urllib.parse.quote(hits[0]["title"]))["query"]["pages"].values()))
        for link in page.get("langlinks", [])[:1]:
            names["tema"]["en"] = {"artigo": link["*"], "nome": link["*"]}
        small = cfg | {"idiomas": {k: v for k, v in cfg["idiomas"].items() if k in names["tema"]}, "paises": [p for p in cfg["paises"] if p["idioma"] in names["tema"]]}
        source = source or radar.market.Recorder(radar.MAX_REQUESTS)
        seen = radar.attention(small, source, names, now)
        hot, _ = radar.rising(small, source, names)
    except Exception as exc:  # noqa: BLE001 - a procura informa, não decide
        return out | {"erro": f"sem resposta ({type(exc).__name__})"}
    return out | {"artigos": {k: f"https://{cfg['idiomas'][k]['projeto']}.org/wiki/" + urllib.parse.quote(v["artigo"].replace(" ", "_")) for k, v in names["tema"].items()},
                  "leitura": {k: v["tema"] for k, v in seen.items() if "tema" in v}, "em_alta": hot.get("tema", [])}


def verdict(scenes: list[dict], rows: list[dict], failed: list[str], brand: str | None, wanted: dict) -> tuple[str, list[str]]:
    """Regra fixa, sem IA. Devolve a resposta e os motivos, do mais importante para o menos."""
    count = Counter(n for r in rows for n in r.get("cenas", []))   # um vídeo pode servir a duas cenas, mas entra uma vez no total
    total, lost = sum("cenas" in r for r in rows), sum(bool(r.get("sem_resposta") or r.get("nao_olhado")) for r in rows)
    main = [n for n, s in enumerate(scenes) if s["principal"]]
    why = []
    if not sum(count[n] for n in main):
        why.append(f"Nenhuma filmagem confirmada do assunto principal: {', '.join(scenes[n]['nome'] for n in main)}.")
    if total < MINIMO:
        why.append(f"Só {total} filmagem(ns) confirmada(s); o mínimo é {MINIMO}.")
    if why:
        if failed or lost > len(rows) / 3:
            return SEM, [f"Faltou resposta: {len(failed)} busca(s) e {lost} vídeo(s). Rode de novo antes de desistir do tema."] + why
        return NAO, why
    weak = [s["nome"] for n, s in enumerate(scenes) if count[n] < POR_CENA]
    if weak:
        why.append(f"Pouca filmagem para: {', '.join(weak)}. O motor teria de desenhar essas partes.")
    if total < BOM:
        why.append(f"{total} filmagens confirmadas; o confortável é {BOM}.")
    if brand:
        why.append(f"Cita {brand}, que tem dono. Pode citar o nome, mas não usar imagem, som ou logotipo dele. Imagem de {brand} não entrou na conta.")
    if why:
        return RISCO, why
    return SERVE, [f"{total} filmagens confirmadas, com pelo menos {POR_CENA} em cada cena."]


def warnings(rows: list[dict], failed: list[str], wanted: dict) -> list[str]:
    out, good = [], [r for r in rows if "cenas" in r]
    if good and (top := Counter(r["autor"] for r in good).most_common(1)[0])[1] > .6 * len(good) and len(good) >= MINIMO:
        out.append(f"{top[1]} das {len(good)} são do mesmo autor ({top[0][:60]}). Podem ser parecidas.")
    if not wanted["erro"] and "pt" not in wanted["leitura"]:
        out.append("Procura baixa em português: menos de 10 leituras por dia na Wikipédia, ou sem dado.")
    if skipped := sum(bool(r.get("nao_olhado")) for r in rows):
        out.append(f"{skipped} vídeo(s) ficaram sem olhar: o tempo acabou ou uma das máquinas parou.")
    if failed:
        out.append(f"{len(failed)} busca(s) sem resposta do acervo; o número real pode ser maior.")
    return out


# ---------------------------------------------------------------- página
def page(data: dict, theme_page: str) -> str:
    cell = lambda t: str(t or "").replace("|", "/").replace("<", "&lt;").replace("\n", " ")
    rows, read = data["videos"], data["procura"]
    good, bad = [r for r in rows if "cenas" in r], [r for r in rows if "recusa" in r]
    lang = {"pt": "português", "en": "inglês"}
    out = [f"# {data['resposta']}", "", f"**Tema:** {cell(data['tema'])}", "", *[f"- {w}" for w in data["motivos"]], "",
           f"**Filmagens livres confirmadas: {len(good)}.** Encontradas com licença livre: {data['encontradas']}. Olhadas: {len(good) + len(bad)}. Recusadas: {len(bad)}.", "",
           "| Cena | Confirmadas |", "| --- | --- |", *[f"| {cell(s['nome'])}{' (principal)' if s['principal'] else ''} | {sum(n in r['cenas'] for r in good)} |" for n, s in enumerate(data["cenas"])], "",
           "## Procura", ""]
    if read["erro"]:
        out.append(f"- Não medida: {read['erro']}.")
    for code, url in read["artigos"].items():
        view = read["leitura"].get(code)
        move = "" if not view or view["mudanca"] is None else f", {view['mudanca']:+d}% em relação às 4 semanas anteriores"
        out.append(f"- **Wikipédia em {lang[code]}:** " + (f"{view['por_dia']:.0f} leituras por dia{move}" if view else "menos de 10 leituras por dia ou sem dado") + f". Artigo: <{url}>")
    if not read["erro"]:
        out.append("- **Em alta no Google hoje:** " + ("; ".join(f"{h['pais']} (“{cell(h['busca'])}”)" for h in read["em_alta"]) or "não apareceu") + ".")
    out += ["- É leitura, não procura por vídeo. Confira se o artigo é mesmo o assunto.", ""]
    if data["avisos"]:
        out += ["## Avisos", "", *[f"- {w}" for w in data["avisos"]], ""]
    image = lambda r: f"<img src=\"{r['miniatura']}\" width=\"200\" alt=\"{r['n']}\">" if str(r.get("miniatura", "")).startswith("https://") and '"' not in r["miniatura"] else "sem miniatura"
    if good:
        out += ["## Confirmadas", "", "| Nº | Vídeo | Cena | O que a IA viu | Licença e endereço |", "| --- | --- | --- | --- | --- |"]
        out += [f"| {r['n']} | {image(r)} | {cell(', '.join(data['cenas'][n]['nome'] for n in r['cenas']))} | {cell(r['olhar']['ve'])}{' Segundo olhar, já com o título: ' + cell(r['segundo_olhar']) if r.get('segundo_olhar') else ''} | {cell(r['licenca'])}. <{r['pagina']}> |" for r in good] + [""]
    if bad:
        out += ["## Recusadas", "", "| Nº | Vídeo | Por quê | O que a IA viu | Endereço |", "| --- | --- | --- | --- | --- |"]
        out += [f"| {r['n']} | {image(r)} | {cell(r['recusa'])} | {cell(r['olhar']['ve'])} | <{r['pagina']}> |" for r in bad] + [""]
    out += [f"Os três quadros que a IA olhou em cada vídeo estão em `quadros.jpg`, com o mesmo número. Tempo: {data['minutos']} minutos. Menor memória livre: {data['memoria_minima']} GB. Custo: R$ 0. IA aberta, no GitHub.", ""]
    return "\n".join(out) + ("\n" + theme_page if theme_page else "\nEste tema não foi enviado ao motor: sem `tema.json` e sem frase para copiar.\n")


def board(rows: list[dict], folder: Path, target: Path) -> None:
    """Todos os quadros olhados em uma imagem: borda verde nas confirmadas, vermelha nas recusadas."""
    from PIL import Image, ImageDraw
    seen = [r for r in rows if "olhar" in r]
    if not seen:
        return
    wide, tall, line = 236, 412, 8
    whole = Image.new("RGB", (wide * line, tall * -(-len(seen) // line)), "white")
    pen = ImageDraw.Draw(whole)
    for k, row in enumerate(seen):
        x, y = k % line * wide, k // line * tall
        pen.rectangle((x + 2, y + 2, x + wide - 3, y + tall - 3), fill="#1b7f3b" if "cenas" in row else "#b3261e")
        with Image.open(folder / f"{row['n']:03d}.jpg") as image:
            whole.paste(image.resize((224, round(image.height / 2))), (x + 6, y + 24))
        pen.text((x + 8, y + 7), f"{row['n']} {'confirmada' if 'cenas' in row else 'recusada'}", fill="white")
    whole.save(target, "JPEG", quality=85)


# ---------------------------------------------------------------- execução
def write(path: Path, data: object) -> None:
    path.write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


def find(theme: dict, wanted: list[str], folder: Path, think=curto, sources=(cenas.commons, cenas.nasa), pause: float = 1.5) -> dict:
    """Etapa 1: divide em cenas, procura e escolhe o que olhar. Guarda em busca.json."""
    began = time.time()
    step = lambda what: print(f"[{time.time() - began:4.0f} s] {what}", file=sys.stderr, flush=True)
    cenas.patience["resta"] = 420.0
    idea = plan(theme["tema"], wanted, think)
    step("cenas: " + "; ".join(f"{s['nome']} {s['buscas']}{'*' if s['principal'] else ''}" for s in idea["cenas"]))
    found, failed = search(idea["cenas"], sources, pause)
    rows = [row | {"n": n} for n, row in enumerate(queue(found, idea["cenas"]), 1)]
    step(f"busca: {len(found)} vídeos, {len(rows)} para olhar, {len(failed)} falhas {failed}")
    state = {"tema": theme["tema"], "comeco": began, "plano": idea, "encontradas": len(found), "falhas": failed, "videos": rows}
    write(folder / "busca.json", state)
    return state


def see_part(folder: Path, part: int = 1, parts: int = 1, think=curto, make=sheet, limit: float = TEMPO, rest=critico.folego) -> list[dict]:
    """Etapa 2: olha e compara uma parte dos vídeos. Cada máquina pega um vídeo sim, outro não, para todas as cenas entrarem nas duas."""
    state = json.loads((folder / "busca.json").read_text(encoding="utf-8"))
    scenes, rows, frames_at, memory = state["plano"]["cenas"], state["videos"][part - 1::parts], folder / "quadros", Memoria().watch()
    look(rows, frames_at, limit, lambda image: blind(image, think), make, memory=memory, rest=rest)
    rest()
    seen = [r for r in rows if "olhar" in r]
    judge(scenes, seen, think)
    second_look(scenes, seen, frames_at, think, rest)
    print(f"comparação pronta; menor memória livre {memory.take()} GB", file=sys.stderr, flush=True)
    write(folder / f"parte-{part}.json", rows)
    return rows


def join(cfg: dict, theme: dict, folder: Path, now: datetime, run_id: str = "", read=demand) -> dict:
    """Etapa 3, sem IA: junta as partes, mede a procura e responde. Parte que não chegou conta como não olhada, nunca como zero."""
    state = json.loads((folder / "busca.json").read_text(encoding="utf-8"))
    if state["tema"] != theme["tema"]:
        raise ValueError("a pasta guarda a conferência de outro tema")
    done = {r["n"]: r for f in sorted(folder.glob("parte-*.json")) for r in json.loads(f.read_text(encoding="utf-8"))}
    idea, failed, began = state["plano"], state["falhas"], state["comeco"]
    rows = [done.get(r["n"]) or r | {"nao_olhado": True} for r in state["videos"]]
    asked = read(cfg, idea["artigo"], now)
    answer, why = verdict(idea["cenas"], rows, failed, idea["marca"], asked)
    good = [r for r in rows if "cenas" in r]
    data = {"versao": 1, "tema": theme["tema"], "resposta": answer, "motivos": why, "avisos": warnings(rows, failed, asked), "cenas": idea["cenas"], "marca": idea["marca"], "encontradas": state["encontradas"],
            "confirmadas": len(good), "procura": asked, "falhas": failed, "minutos": round((time.time() - began) / 60, 1),
            "memoria_minima": min((r["memoria"] for r in rows if r.get("memoria") is not None), default=None),
            "videos": [{k: r[k] for k in ("n", "id", "titulo", "autor", "licenca", "pagina", "duracao", "miniatura", "olhar", "cenas", "recusa", "sem_resposta", "nao_olhado", "memoria", "segundo_olhar") if k in r} for r in rows]}
    text = ""
    if answer in (SERVE, RISCO):
        view = asked["leitura"].get("pt")
        theme |= {"motivo": f"{answer}: {len(good)} filmagens livres confirmadas" + (f" e {view['por_dia']:.0f} leituras por dia na Wikipédia em português." if view else "."),
                  "provas": [*asked["artigos"].values(), *(r["pagina"] for r in good)], "filmagens_livres": len(good), "risco": " ".join(why) if answer == RISCO else None,
                  "origem": "digitado" + (f", conferido na execução {run_id}" if run_id else "")}
        write(folder / "tema.json", theme)
        text = radar.handoff_page(cfg, theme | {"provas": []})
    write(folder / "conferencia.json", data)
    (folder / "tema.md").write_text(page(data, text), encoding="utf-8")
    if (folder / "quadros").is_dir():
        board(rows, folder / "quadros", folder / "quadros.jpg")
    return data


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--saida", type=Path, required=True)
    parser.add_argument("--tema", required=True)
    parser.add_argument("--cenas", default="", help="o que precisa aparecer, separado por vírgula; vazio, a IA local propõe")
    parser.add_argument("--execucao", default="", help="número desta execução, para o registro")
    parser.add_argument("--valendo", action="store_true", help="registra a data da escolha; sem isto é ensaio")
    parser.add_argument("--etapa", choices=("tudo", "procurar", "olhar", "juntar"), default="tudo")
    parser.add_argument("--parte", default="1/1", help="com --etapa olhar: qual metade desta máquina, como 1/2")
    parser.add_argument("--so-validar", action="store_true", help="confere os campos sem usar a rede")
    parser.add_argument("--confirm-network", action="store_true")
    args = parser.parse_args(argv)
    now = datetime.now(timezone.utc).replace(microsecond=0)
    try:
        if not args.tema.strip():
            raise ValueError("escreva o tema")
        cfg, wanted = radar.config(), typed_scenes(args.cenas)
        theme = radar.handoff(cfg, now, typed=args.tema, real=args.valendo)
        if args.so_validar:
            return 0
        part = re.fullmatch(r"([1-9])/([1-9])", args.parte)
        if not part or int(part[1]) > int(part[2]):
            raise ValueError("em parte, use por exemplo 1/2")
        begins = args.etapa in ("tudo", "procurar")
        if not args.confirm_network or begins and args.saida.exists() or not begins and not (args.saida / "busca.json").is_file():
            raise ValueError("use --confirm-network e uma pasta nova; para olhar e juntar, a pasta que guarda a busca")
        args.saida.mkdir(parents=True, exist_ok=True)
        if begins:
            find(theme, wanted, args.saida)
        if args.etapa in ("tudo", "olhar"):
            see_part(args.saida, int(part[1]), int(part[2]))
        if args.etapa not in ("tudo", "juntar"):
            return 0
        data = join(cfg, theme, args.saida, now, args.execucao)
    except (ValueError, OSError, KeyError, RuntimeError) as exc:
        print(f"conferir: {str(exc)[:300]}", file=sys.stderr)
        return 2
    print(json.dumps({"resposta": data["resposta"], "confirmadas": data["confirmadas"], "minutos": data["minutos"]}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
