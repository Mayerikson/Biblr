"""Crítico do motor: confere a folha de cenas ou o vídeo final e diz em português simples se passou, qual cena, por quê e o que fazer.

As regras e os limites foram fixados antes do primeiro teste (docs/mvp7/REGRAS-DO-CRITICO.md); a da câmera veio depois, das notas de 30/12/2026. Só duas reprovam: assunto claramente errado e
personagem principal que muda de aparência ou de estilo. As outras avisam até existirem notas do Founder que provem o contrário.

A IA descreve cada imagem sem saber o tema, a fala nem o que era esperado. Só depois uma segunda pergunta, sem a imagem, compara a descrição com a fala.
"""
from __future__ import annotations

import hashlib
import json
import re
import subprocess
from pathlib import Path

from . import revisor, texto

OK, AVISO, REPROVA, NAO_SE_APLICA, NAO_CONFERIDO = "OK", "AVISO", "REPROVA", "NÃO SE APLICA", "NÃO CONFERIDO"
PASSOU, NAO_PASSOU, SEM_RESPOSTA = "PASSOU", "NÃO PASSOU", "NÃO CONSEGUI CONFERIR"

# Regra: (nome para o Founder, o máximo que ela pode fazer, depende de voz)
REGRAS = {
    "assunto": ("Assunto certo", REPROVA, False),
    "personagem": ("Personagem principal igual do começo ao fim", REPROVA, False),
    "imagem_fala": ("Imagem faz o que a fala diz", AVISO, True),
    "resposta": ("Resposta só depois da pergunta", AVISO, True),
    "promessa": ("Título e abertura cumprem o que prometem", AVISO, True),
    "repeticao_imagem": ("Sem imagem repetida", AVISO, False),
    "repeticao_fala": ("Sem frase repetida", AVISO, True),
    "comeco": ("Começo rápido", AVISO, True),
    "silencio": ("Sem silêncio longo na fala", AVISO, True),
    "parada": ("Pouca imagem parada", AVISO, False),
    "ritmo": ("Muda algo na tela a cada 6 s", AVISO, False),
    "camera": ("Câmera calma", AVISO, False),
    "final": ("Final sem corte brusco", AVISO, False),
    "molde": ("Título fora do molde gasto", AVISO, False),
}

# Limites fixados antes do teste. Nenhum foi provado com nota; por isso as regras deles só avisam.
COMECO_VOZ = 1.0        # segundos até a primeira palavra
COMECO_PALAVRAS = 9     # palavras do primeiro trecho, o mesmo limite do roteirista
SILENCIO_FALA = 2.0     # segundos entre uma legenda e a próxima
SILENCIO_TOTAL = 1.0    # segundos sem som nenhum, abaixo de -45 dB
PLANO_LONGO = 6.0       # segundos sem corte e sem mudança visível
MUDANCA = 4.0           # diferença média entre dois quadros (0 a 255) para contar como mudança
CONGELADO = 2.0         # segundos de quadro congelado
IGUAIS = 6              # bits diferentes, de 64, para duas cenas parecerem a mesma imagem
MESMA_COR = 20.0        # e a diferença média de cor (0 a 255) tem de ser menor que isto: dois céus lisos têm a mesma forma
FINAL_FALA = .4         # segundos entre a última palavra e o fim
FINAL_SOM = -30.0       # dB nos últimos 0,25 s: acima disso, a trilha foi cortada em vez de sumir
# Câmera: nos salmos de nota 4 ela fica parada (a medida deu até 1,6% de zoom, 0,3% de deslocamento e nenhum tranco). O teto é o pedido do Founder, 4%, mais 1% de folga.
CAMERA_ZOOM, CAMERA_ANDA, CAMERA_TRANCO = .05, .05, .01
MOLDES = (r"^o segredo\b",)   # cinco dos cinco rascunhos do motor começavam assim
RESPOSTA = 700          # tamanho máximo de cada resposta da IA: sem isto, uma resposta sem fim prende a máquina por 40 minutos
FAIXA_LEGENDA, FAIXA_NUMERO = .75, .30   # partes da tela escondidas da IA, para a legenda não contar o que era esperado
# Bichos que a IA já confundiu, ou da mesma família: um olhar cego sozinho não reprova entre eles.
PARENTES = ({"gato", "gato-selvagem", "guepardo", "leao", "tigre", "onca", "leopardo", "puma", "lince"}, {"polvo", "lula"}, {"cachorro", "lobo", "raposa"}, {"golfinho", "baleia", "tubarao"},
            {"cavalo", "zebra"}, {"ovelha", "cabra"}, {"rato", "esquilo"}, {"abelha", "formiga"}, {"crocodilo", "lagarto", "camaleao"}, {"aguia", "coruja", "corvo"}, {"macaco", "gorila"}, {"coelho", "canguru"})


# ---------------------------------------------------------------- leitura das peças
def _json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def legendas(path: Path) -> list[tuple[float, float, str]]:
    """Tempo e texto de cada legenda do vídeo."""
    clock = lambda s: sum(float(x) * k for x, k in zip(s.replace(",", ".").split(":"), (3600, 60, 1)))
    return [(clock(a), clock(b), " ".join(words.split())) for a, b, words in
            re.findall(r"([\d:]+,\d+) --> ([\d:]+,\d+)\n(.+?)(?:\n\n|\Z)", path.read_text(encoding="utf-8").strip() + "\n", re.S)]


def tempos(lines: list[str], rows: list[tuple[float, float, str]], total: float) -> list[tuple[float, float]]:
    """Começo e fim de cada trecho: cada trecho abre uma legenda nova, e as palavras são as mesmas do roteiro."""
    starts, at = [], 0
    for line in lines:
        if at >= len(rows):
            raise ValueError("a legenda não bate com o roteiro")
        starts.append(rows[at][0])
        need = len(line.split())
        while need > 0 and at < len(rows):
            need -= len(rows[at][2].split())
            at += 1
        if need:
            raise ValueError("a legenda não bate com o roteiro")
    if at != len(rows):
        raise ValueError("a legenda não bate com o roteiro")
    starts[0] = 0.0
    return list(zip(starts, [*starts[1:], total]))


def ler(folder: Path) -> dict:
    """Junta num formato só a folha, o vídeo do motor e o salmo sem voz."""
    if (folder / "dossie.json").is_file():
        old, video = _json(folder / "dossie.json"), folder / "video.mp4"
        if not video.is_file():
            raise ValueError("falta o video.mp4 ao lado do dossiê")
        if hashlib.sha256(video.read_bytes()).hexdigest() != old.get("video_sha256"):
            raise ValueError("o dossiê é de outro vídeo")
        total = duracao(video)
        if "roteiro" not in old:   # salmo: texto na tela, desenho contínuo e nenhuma voz
            data, times = old["dados"], old["tempos"]["trechos"]
            scenes = [{"n": n, "fala": p["fala"], "mostrar": "", "inicio": a, "fim": b, "tipo": "desenho"} for n, (p, (a, b)) in enumerate(zip(data["trechos"], times, strict=True), 1)]
            return {"tipo": "video", "titulo": data["titulo"], "tema": data["titulo"], "voz": False, "cenas": scenes, "legendas": [], "video": video, "total": total, "nota": old.get("nota_do_founder")}
        script, rows = old["roteiro"], legendas(folder / "legendas.srt")
        times = tempos([p["fala"] for p in script["trechos"]], rows, total)
        scenes = [_cena(n, p, c, a, b) for n, (p, c, (a, b)) in enumerate(zip(script["trechos"], old["cenas"], times, strict=True), 1)]
        return {"tipo": "video", "titulo": script["titulo"], "tema": script["tema"], "voz": bool(old.get("voz")), "cenas": scenes, "legendas": rows, "video": video, "total": total, "nota": old.get("nota_do_founder")}
    if (folder / "storyboard.json").is_file():
        board, script, options = _json(folder / "storyboard.json"), _json(folder / "roteiro.json"), _json(folder / "candidatas.json")
        scenes, at = [], 0.0
        for s in board["cenas"]:
            row = next((r for r in options[s["trecho"]] if r["id"] == s["escolhida"]), {}) if s.get("escolhida") else {}
            one = _cena(s["trecho"] + 1, script["trechos"][s["trecho"]], {**row, "titulo": s.get("titulo"), "tipo": s.get("tipo"), "id": s.get("escolhida")}, at, at + s["segundos"])
            one["quadros"] = [folder / "miniaturas" / s["quadro"]] if s.get("quadro") else []
            scenes.append(one)
            at += s["segundos"]
        return {"tipo": "folha", "titulo": board["titulo"], "tema": board["tema"], "voz": True, "cenas": scenes, "legendas": [], "video": None, "total": at, "nota": None}
    raise ValueError("a pasta não tem folha (storyboard.json) nem vídeo (dossie.json)")


def _cena(n: int, part: dict, row: dict, start: float, end: float) -> dict:
    drawn = bool(row.get("gerada")) or row.get("origem") == "gerada"
    return {"n": n, "fala": part["fala"], "mostrar": part.get("mostrar", ""), "passo": part.get("passo"), "numero": bool(part.get("numero")), "inicio": start, "fim": end, "tipo": row.get("tipo"), "id": row.get("id"),
            "elenco": row.get("elenco"), "arquivo": "" if drawn else " . ".join(str(row.get(k) or "") for k in ("titulo", "descricao")).strip(" .")[:300]}


# ---------------------------------------------------------------- medidas do arquivo de vídeo
def _ffmpeg(*args: str) -> str:
    return subprocess.run(["ffmpeg", "-hide_banner", "-nostats", *args, "-f", "null", "-"], capture_output=True, text=True, check=True).stderr


def duracao(video: Path) -> float:
    return float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(video)], capture_output=True, text=True, check=True).stdout)


def quadro(video: Path, at: float, target: Path, scene: dict) -> Path:
    """Um quadro sem a faixa da legenda e sem o cartão de número."""
    top = FAIXA_NUMERO if scene.get("numero") else 0
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", f"{at:.2f}", "-i", str(video), "-frames:v", "1", "-vf", f"crop=iw:ih*{FAIXA_LEGENDA - top:.2f}:0:ih*{top:.2f},scale=960:-2", str(target)], check=True)
    return target


def cortes(video: Path) -> list[float]:
    from scenedetect import AdaptiveDetector, detect
    return [round(a.seconds, 2) for a, _ in detect(str(video), AdaptiveDetector())][1:]


def congelados(video: Path) -> list[tuple[float, float]]:
    log = _ffmpeg("-i", str(video), "-an", "-vf", f"scale=480:-2,freezedetect=n=-40dB:d={CONGELADO}")
    found = [(float(a), float(d)) for a, d in re.findall(r"freeze_start: ([\d.]+).*?freeze_duration: ([\d.]+)", log, re.S)]
    starts = re.findall(r"freeze_start: ([\d.]+)", log)
    return found + [(float(a), round(duracao(video) - float(a), 2)) for a in starts[len(found):]]   # congelado até o fim: o FFmpeg não diz a duração


def silencios(video: Path) -> list[tuple[float, float]]:
    log = _ffmpeg("-i", str(video), "-vn", "-af", f"silencedetect=n=-45dB:d={SILENCIO_TOTAL}")
    return [(max(0.0, float(a)), float(d)) for a, d in re.findall(r"silence_start: (-?[\d.]+).*?silence_duration: ([\d.]+)", log, re.S)]


def som_final(video: Path, total: float) -> float:
    log = _ffmpeg("-ss", f"{max(0, total - .25):.3f}", "-i", str(video), "-vn", "-af", "volumedetect")
    found = re.search(r"mean_volume: (-?[\d.]+|-inf)", log)
    if not found:
        raise ValueError("sem som para medir")
    return float(found[1])


def digital(path: Path) -> tuple[int, bytes]:
    """Impressão da imagem: 64 bits de forma (vizinho mais claro ou mais escuro) e as cores bem reduzidas."""
    from PIL import Image
    with Image.open(path) as image:
        small, colors = image.convert("L").resize((9, 8)).tobytes(), image.convert("RGB").resize((16, 9)).tobytes()
    return sum((small[r * 9 + c] > small[r * 9 + c + 1]) << (r * 8 + c) for r in range(8) for c in range(8)), colors


def parecidas(a: tuple[int, bytes], b: tuple[int, bytes]) -> bool:
    return (a[0] ^ b[0]).bit_count() <= IGUAIS and sum(abs(x - y) for x, y in zip(a[1], b[1])) / len(a[1]) < MESMA_COR


def mesmice(video: Path, edges: list[float]) -> list[tuple[float, float]]:
    """Trechos de mais de 6 s sem corte e sem mudança visível entre dois instantes separados por 6 s."""
    import cv2
    import numpy as np
    clip, out = cv2.VideoCapture(str(video)), []

    def small(at: float):
        clip.set(cv2.CAP_PROP_POS_MSEC, at * 1000)
        ok, image = clip.read()
        return cv2.resize(cv2.cvtColor(image[:int(image.shape[0] * FAIXA_LEGENDA)], cv2.COLOR_BGR2GRAY), (160, 68)).astype(np.float32) if ok else None
    for a, b in zip(edges, edges[1:]):
        at = a
        while at + PLANO_LONGO <= b - .1:
            one, two = small(at + .05), small(at + PLANO_LONGO)
            if one is not None and two is not None and float(np.abs(one - two).mean()) < MUDANCA:
                out.append((at, at + PLANO_LONGO))
                at += PLANO_LONGO
            else:
                at += 2
    clip.release()
    return out


def camera(video: Path, scenes: list[dict]) -> list[dict | None]:
    """Movimento da câmera em cada cena, medido no próprio vídeo: quanto a imagem cresce ou encolhe, quanto anda e o tranco logo depois do corte.

    Segue pontos da imagem de um quadro a outro e fica com o movimento comum a quase todos, para um bicho ou uma chuva não contarem como câmera.
    """
    import cv2
    import numpy as np
    clip, out = cv2.VideoCapture(str(video)), []
    fps = clip.get(cv2.CAP_PROP_FPS) or 30.0

    def small(image):
        return cv2.resize(cv2.cvtColor(image[:int(image.shape[0] * FAIXA_LEGENDA)], cv2.COLOR_BGR2GRAY), (960, 405))

    def step(a, b):
        """Escala e deslocamento do centro, em parte da largura, entre dois quadros."""
        points = cv2.goodFeaturesToTrack(a, 400, .01, 8)
        if points is None or len(points) < 12:
            return None
        moved, ok, _ = cv2.calcOpticalFlowPyrLK(a, b, points, None, winSize=(31, 31), maxLevel=4)
        good = ok.ravel() == 1
        if good.sum() < 12:
            return None
        matrix, kept = cv2.estimateAffinePartial2D(points[good], moved[good], method=cv2.RANSAC, ransacReprojThreshold=1.0)
        if matrix is None or kept.mean() < .5:
            return None
        middle = matrix @ np.array([480, 202.5, 1]) - (480, 202.5)
        return float(np.hypot(matrix[0, 0], matrix[1, 0])), middle / 960
    for scene in scenes:
        first, last = max(0, round((scene["inicio"] - .5) * fps)), round((scene["fim"] - .25) * fps)
        clip.set(cv2.CAP_PROP_POS_FRAMES, first)
        frames = []
        for n in range(first, last):
            ok, image = clip.read()
            if not ok:
                break
            frames.append(small(image))
        near = min(len(frames) - 1, round(fps))   # o corte fica perto do começo da fala; o maior salto entre quadros diz onde
        jumps = [float(np.abs(b[::4, ::4].astype(np.int16) - a[::4, ::4]).mean()) for a, b in zip(frames[:near], frames[1:near + 1])]
        cut = int(np.argmax(jumps)) + 1 if jumps and first and max(jumps) > 8 and max(jumps) > 3 * float(np.median(jumps)) else 0
        frames = frames[cut:]
        hop, early = max(1, round(fps / 6)), round(fps / 3)
        if len(frames) < early + 2 * hop:
            out.append(None)
            continue
        steady = [step(frames[k], frames[k + hop]) for k in range(early, len(frames) - hop, hop)]
        if sum(x is None for x in steady) > len(steady) / 3:
            out.append(None)
            continue
        steady = [x for x in steady if x]
        rate = float(np.median([x[0] for x in steady])) ** (early / hop)
        start = step(frames[0], frames[early]) if cut or not first else None
        moves, full = np.array([x[1] for x in steady]), len(frames) / (len(steady) * hop)   # a parte medida vira a cena inteira
        out.append({"zoom": round(abs(float(np.prod([x[0] for x in steady])) ** full - 1), 4), "deslocamento": round(float(np.hypot(*moves.sum(0))) * full, 4),
                    "tranco": round(abs(start[0] / rate - 1), 4) if start and cut else 0.0})
    clip.release()
    return out


# ---------------------------------------------------------------- olhar da IA
CEGO = ("Describe this picture. You are not told what it is for. Answer JSON only: {\"shows\": \"what is really visible, one short sentence\", \"doing\": \"the visible action, or none\", "
        "\"animals\": [\"common English name of each animal clearly visible, be specific about the species\"], \"sure\": true or false, "
        "\"cartoon_character\": true only if the main animal or person is a cartoon or 3D animated character, false for a real picture, a scientific drawing or a diagram, "
        "\"look\": \"main color and pattern of the main animal or person, in a few words, or none\"}")


def olhar(image: Path) -> dict | None:
    from . import cenas
    try:
        seen = texto.ask(CEGO, 0, [cenas.picture(image)], RESPOSTA)
    except (RuntimeError, OSError):
        return None
    if not isinstance(seen, dict) or not str(seen.get("shows") or "").strip():
        return None
    animals = seen.get("animals") if isinstance(seen.get("animals"), list) else []
    return {"mostra": str(seen["shows"]), "acao": str(seen.get("doing") or "none"), "animais": [str(a) for a in animals], "certeza": seen.get("sure") is True, "desenho": seen.get("cartoon_character") is True, "aparencia": str(seen.get("look") or "none")}


def folego() -> None:
    """Tira o modelo da memória. Ele guarda cada imagem que vê, e a máquina gratuita parou no meio de três vídeos em 30/12/2026."""
    import urllib.request
    try:
        body = json.dumps({"model": texto.MODEL, "keep_alive": 0}).encode()
        urllib.request.urlopen(urllib.request.Request(texto.OLLAMA.removesuffix("/v1") + "/api/generate", body, {"Content-Type": "application/json"}), timeout=60).read()
    except OSError:
        pass


def memoria() -> str:
    try:
        return re.search(r"MemAvailable:\s+(\d+)", Path("/proc/meminfo").read_text())[1][:-6] + " GB livres"
    except (OSError, TypeError):
        return "memória não lida"


def perguntar(prompt: str) -> dict | None:
    try:
        answer = texto.ask(prompt, 0, None, RESPOSTA)
    except (RuntimeError, OSError):
        return None
    return answer if isinstance(answer, dict) else None


def comparar(piece: dict, looks: dict[int, list[dict]], ask=perguntar) -> dict[int, dict]:
    """Segunda pergunta, só com texto: a descrição cega e o nome do arquivo combinam com a fala? Quatro cenas por vez."""
    out, scenes = {}, [s for s in piece["cenas"] if looks.get(s["n"])]
    for k in range(0, len(scenes), 4):
        listed = "\n".join(json.dumps({"n": s["n"], "narrator": s["fala"], "planned": s["mostrar"] or None, "picture": [v["mostra"] for v in looks[s["n"]]], "action": [v["acao"] for v in looks[s["n"]]], "file": s.get("arquivo") or None}, ensure_ascii=False) for s in scenes[k:k + 4])
        answer = ask(f"A documentary is about \"{piece['tema']}\" (Portuguese). For each scene you get the narrator's line, the planned picture, a neutral description of the picture and the name of the source file.\n{listed}\n"
                     "\"picture\": \"different\" only if the description is clearly about another kind of thing, which a viewer would call a mistake; a related place, detail, object or a comparison made by the narrator is \"same\"; otherwise \"unsure\".\n"
                     "\"file\": the same judgement for the file name alone; \"none\" if there is no file or the name says nothing.\n"
                     "\"action\": \"no\" only if the line describes a visible action and the picture clearly shows something else happening; \"yes\" if it matches; \"none\" if the line has no visible action.\n"
                     "Answer JSON only: {\"scenes\": [{\"n\": 1, \"picture\": \"same|different|unsure\", \"file\": \"same|different|unsure|none\", \"action\": \"yes|no|unsure|none\"}]}")
        for row in (answer or {}).get("scenes") or []:
            if isinstance(row, dict) and row.get("n") in {s["n"] for s in scenes[k:k + 4]} and row.get("picture") in ("same", "different", "unsure"):
                out[row["n"]] = row
    return out


# ---------------------------------------------------------------- regras
def achado(rule: str, scene: int | None, why: str, do: str, status: str = AVISO) -> dict:
    return {"regra": rule, "cena": scene, "efeito": status, "porque": why, "fazer": do}


def parentes(a: set[str], b: set[str]) -> bool:
    return any(a & group and b & group for group in PARENTES)


def _troque(piece: dict, n: int) -> str:
    return f"Rode a etapa trocar com a cena {n}." if piece["tipo"] == "folha" else f"Volte à folha, troque a cena {n} e faça o vídeo de novo."


def assunto(piece: dict, looks: dict, compared: dict) -> tuple[str, list[dict]]:
    """Reprova só com prova forte: o arquivo diz outro bicho, dois olhares cegos concordam, ou imagem e arquivo apontam para outro assunto."""
    wanted, found, missing = revisor.assunto(piece), [], []
    names = lambda animals: ", ".join(sorted(animals))
    for s in piece["cenas"]:
        views, row, n = looks.get(s["n"]) or [], compared.get(s["n"]) or {}, s["n"]
        allowed = wanted | revisor.bichos(s["fala"]) | revisor.bichos(s["mostrar"])
        file = revisor.animal_errado(allowed, s.get("arquivo")) if wanted else set()
        blind = [revisor.animal_errado(allowed, *v["animais"]) if wanted and v["certeza"] else set() for v in views]
        sure = len(blind) >= 2 and all(blind) and not any(parentes(b, allowed) for b in blind)
        if file:
            found.append(achado("assunto", n, f"o arquivo é de {names(file)}, e o vídeo é de {names(wanted)}", _troque(piece, n), REPROVA))
        elif sure:
            found.append(achado("assunto", n, f"a imagem mostra {names(set.union(*blind))}, e o vídeo é de {names(wanted)}", _troque(piece, n), REPROVA))
        elif not wanted and row.get("picture") == "different" and row.get("file") == "different":
            found.append(achado("assunto", n, f"a imagem e o nome do arquivo são de outro assunto: {views[0]['mostra']}", _troque(piece, n), REPROVA))
        elif any(blind) or row.get("picture") == "different":
            found.append(achado("assunto", n, f"a imagem pode ser de outro assunto: {views[0]['mostra']}", f"Olhe a cena. Se estiver errada: {_troque(piece, n)}"))
        elif not views or not row:
            missing.append(n)
    empty = [s["n"] for s in piece["cenas"] if s["n"] in missing and s["tipo"] is None]
    for n in empty:
        found.append(achado("assunto", n, "ainda não tem imagem; a IA só vai desenhar na hora do vídeo", f"Rode a etapa trocar com a cena {n} ou confira no vídeo final.", NAO_CONFERIDO))
    if rest := [n for n in missing if n not in empty]:
        found.append(achado("assunto", None, "não consegui ver " + ", ".join(f"a cena {n}" for n in rest), "Olhe essas cenas ou rode o crítico de novo.", NAO_CONFERIDO))
    return _pior(found), found


def personagem(piece: dict, looks: dict) -> tuple[str, list[dict]]:
    """Filmagem, foto e animação podem se misturar. O que não pode mudar é o personagem principal."""
    found, cast = [], next((s["elenco"] for s in piece["cenas"] if s.get("elenco")), None)
    if cast:
        found += [achado("personagem", s["n"], "o personagem não é o mesmo das outras cenas", _troque(piece, s["n"]), REPROVA) for s in piece["cenas"] if s.get("elenco") != cast]
    wanted = revisor.assunto(piece)
    styles = {}
    for s in piece["cenas"]:
        views = [v for v in looks.get(s["n"]) or [] if wanted and revisor.bichos(" . ".join(v["animais"])) & wanted]
        if views and len({v["desenho"] for v in views}) == 1:
            styles[s["n"]] = views[0]["desenho"]
    drawn, real = [n for n, d in styles.items() if d], [n for n, d in styles.items() if not d]
    if drawn and real:
        odd, kind = (drawn, "vira desenho animado") if len(drawn) <= len(real) else (real, "vira imagem real")
        found += [achado("personagem", n, f"o personagem principal {kind} só em parte do vídeo", _troque(piece, n), REPROVA) for n in odd]
    if not cast and not drawn:
        return NAO_SE_APLICA, []   # tema sem personagem fixo: vários gatos num vídeo sobre gatos não são defeito
    return _pior(found), found


def imagem_fala(piece: dict, looks: dict, compared: dict) -> tuple[str, list[dict]]:
    if not compared:
        return NAO_CONFERIDO, []
    found = [achado("imagem_fala", s["n"], f"a fala é “{s['fala']}”, mas a imagem mostra: {looks[s['n']][0]['mostra']}", _troque(piece, s["n"])) for s in piece["cenas"] if (compared.get(s["n"]) or {}).get("action") == "no"]
    return _pior(found), found


def resposta(piece: dict, ask=perguntar) -> tuple[str, list[dict]]:
    scenes = piece["cenas"]
    asked = next((s for s in scenes if s.get("passo") == "pergunta"), None) or next((s for s in scenes if s["fala"].rstrip().endswith("?")), None)
    if not asked:
        return NAO_SE_APLICA, []
    question = piece["tema"] if piece["tema"].rstrip().endswith("?") else asked["fala"]
    answer = ask("These are the lines of a short video, in order (Portuguese):\n" + "\n".join(f"{s['n']}. {s['fala']}" for s in scenes) +
                 f"\nQuestion of the video: \"{question}\"\nWhich is the first line that already explains the answer to this question, even in part? A line that only repeats the surprising fact inside the question does not count. "
                 "Answer JSON only: {\"line\": number, or 0 if no line answers it}")
    first = answer.get("line") if answer else None
    if type(first) is not int or not 0 <= first <= len(scenes):
        return NAO_CONFERIDO, []
    if first == 0:
        found = [achado("resposta", None, "nenhuma frase responde à pergunta do vídeo", "Refaça o roteiro com outra prévia.")]
    elif first < asked["n"]:
        found = [achado("resposta", first, f"“{scenes[first - 1]['fala']}” já explica, e a pergunta só vem na cena {asked['n']}", "Refaça o roteiro com outra prévia: a explicação deve vir depois da pergunta.")]
    else:
        found = []
    return _pior(found), found


def promessa(piece: dict, looks: dict, ask=perguntar) -> tuple[str, list[dict]]:
    if not looks:
        return NAO_CONFERIDO, []
    shown = "\n".join(f"{n}. {views[0]['mostra']}" for n, views in sorted(looks.items()) if views)
    answer = ask(f"Title of a short video (Portuguese): \"{piece['titulo']}\". Its first line: \"{piece['cenas'][0]['fala']}\".\nWhat the scenes show:\n{shown}\n"
                 "Does the title or the first line promise one concrete thing that a viewer expects to SEE and that no scene shows? Ideas, numbers and explanations told by the voice do not count. "
                 "Answer JSON only: {\"missing\": true or false, \"thing\": \"what is missing, in Portuguese, a few words\"}")
    if not answer or type(answer.get("missing")) is not bool:
        return NAO_CONFERIDO, []
    found = [achado("promessa", None, f"o título ou a abertura promete algo que não aparece: {str(answer.get('thing') or 'não informado')[:120]}", "Mude o título ou coloque uma cena que mostre isso.")] if answer["missing"] else []
    return _pior(found), found


def repeticao_imagem(piece: dict, images: dict[int, Path]) -> tuple[str, list[dict]]:
    if all(s["tipo"] == "desenho" for s in piece["cenas"]):
        return NAO_SE_APLICA, []   # um desenho contínuo é o próprio estilo
    if not images:
        return NAO_CONFERIDO, []
    found, prints = [], {n: digital(p) for n, p in images.items()}
    for s in piece["cenas"]:
        for t in piece["cenas"][:s["n"] - 1]:
            same = s["id"] and s["id"] == t["id"]
            if same or (s["n"] in prints and t["n"] in prints and parecidas(prints[s["n"]], prints[t["n"]])):
                found.append(achado("repeticao_imagem", s["n"], f"parece a mesma imagem da cena {t['n']}", _troque(piece, s["n"])))
                break
    return _pior(found), found


def repeticao_fala(piece: dict) -> tuple[str, list[dict]]:
    found, before = [], []
    for s in piece["cenas"]:
        mine = {w[:6] for w in texto.fold(s["fala"]).split() if len(w) > 3}
        twin = next((n for n, theirs in before if len(mine) >= 2 and len(theirs) >= 2 and len(mine & theirs) / min(len(mine), len(theirs)) >= .7), None)
        if twin:
            found.append(achado("repeticao_fala", s["n"], f"a frase repete a ideia da cena {twin}", "Refaça o roteiro com outra prévia."))
        before.append((s["n"], mine))
    return _pior(found), found


def comeco(piece: dict) -> tuple[str, list[dict]]:
    found, size = [], len(piece["cenas"][0]["fala"].split())
    if size > COMECO_PALAVRAS:
        found.append(achado("comeco", 1, f"a primeira frase tem {size} palavras; o limite é {COMECO_PALAVRAS}", "Refaça a prévia com um gancho mais curto."))
    if piece["legendas"] and piece["legendas"][0][0] > COMECO_VOZ:
        found.append(achado("comeco", 1, f"a voz só começa em {_n(piece['legendas'][0][0])} s", "Faça o vídeo de novo; a voz precisa entrar no primeiro segundo."))
    return _pior(found), found


def silencio(piece: dict, quiet: list[tuple[float, float]]) -> tuple[str, list[dict]]:
    gaps = [(a[1], b[0] - a[1]) for a, b in zip(piece["legendas"], piece["legendas"][1:]) if b[0] - a[1] > SILENCIO_FALA] + [(a, d) for a, d in quiet if a + d < piece["total"] - 1]
    found = [achado("silencio", _onde(piece, a), f"{_n(d)} s sem fala ou sem som, a partir de {_n(a)} s", "Faça o vídeo de novo para gerar outra tomada da voz.") for a, d in sorted(set(gaps))]
    return _pior(found), found


def parada(piece: dict, frozen: list[tuple[float, float]]) -> tuple[str, list[dict]]:
    """Os limites de 40% e 6 s são os do revisor. Lá eles barram a montagem; aqui só avisam, porque nenhuma nota os provou."""
    found = [achado("parada", _onde(piece, a), f"a tela congela por {_n(d)} s, a partir de {_n(a)} s", _troque(piece, _onde(piece, a))) for a, d in frozen]
    if all(s["tipo"] == "desenho" for s in piece["cenas"]):
        return _pior(found), found
    still, run, best = 0.0, [], []
    for s in piece["cenas"]:
        run = [*run, s] if s["tipo"] != "video" else []
        still += (s["fim"] - s["inicio"]) * (s["tipo"] != "video")
        best = max(best, run, key=lambda r: sum(x["fim"] - x["inicio"] for x in r))
    worst = sum(x["fim"] - x["inicio"] for x in best)
    if still / piece["total"] > revisor.MAX_PARADO:
        found.append(achado("parada", None, f"{still / piece['total']:.0%} do vídeo é foto ou desenho parado; o ideal é até {revisor.MAX_PARADO:.0%}", "Troque algumas dessas cenas por filmagem."))
    if worst > revisor.MAX_PARADO_SEGUIDO:
        found.append(achado("parada", best[0]["n"], f"{_n(worst)} s seguidos sem filmagem, da cena {best[0]['n']} à {best[-1]['n']}", "Troque uma cena do meio desse trecho por filmagem."))
    return _pior(found), found


def ritmo(piece: dict, dull: list[tuple[float, float]]) -> tuple[str, list[dict]]:
    if piece["tipo"] == "folha":
        found = [achado("ritmo", s["n"], f"cena de {_n(s['fim'] - s['inicio'])} s", "Confira no vídeo se algo muda na tela.") for s in piece["cenas"] if s["fim"] - s["inicio"] > PLANO_LONGO]
    else:
        found = [achado("ritmo", _onde(piece, a), f"quase nada muda na tela de {_n(a)} a {_n(b)} s", "Divida a cena ou use uma com mais movimento.") for a, b in dull]
    return _pior(found), found


def camera_calma(piece: dict, moves: list[dict | None]) -> tuple[str, list[dict]]:
    """Regra 8. Em filmagem, a câmera pode ser do próprio cinegrafista: ali só conta o tranco no corte, que é da montagem."""
    rows = [(s, m) for s, m in zip(piece["cenas"], moves, strict=True) if m]
    if len(rows) < len(moves) * 2 / 3:
        return NAO_CONFERIDO, []
    found = []
    for key, limit, words, do in (("zoom", CAMERA_ZOOM, "a imagem cresce ou encolhe até {}", "Deixe a foto parada ou com zoom lento de até 4%."),
                                  ("deslocamento", CAMERA_ANDA, "a imagem anda até {} da largura da tela", "Deixe a foto parada ou com movimento lento de até 4%, em uma direção só."),
                                  ("tranco", CAMERA_TRANCO, "a imagem dá um tranco de até {} logo depois do corte", "Tire o tranco da montagem.")):
        bad = [(s["n"], m[key]) for s, m in rows if m[key] > limit and (key == "tranco" or s["tipo"] != "video")]
        if bad:
            found.append(achado("camera", bad[0][0] if len(bad) == 1 else None, f"{words.format(f'{max(v for _, v in bad):.0%}')} ({'cena' if len(bad) == 1 else 'cenas'} {', '.join(str(n) for n, _ in bad)})", do))
    return _pior(found), found


def final(piece: dict, level: float) -> tuple[str, list[dict]]:
    found = []
    if piece["voz"] and piece["legendas"] and piece["total"] - piece["legendas"][-1][1] < FINAL_FALA:
        found.append(achado("final", piece["cenas"][-1]["n"], "o vídeo acaba junto com a última palavra", "Deixe um respiro depois da última fala."))
    if level > FINAL_SOM:
        found.append(achado("final", piece["cenas"][-1]["n"], "a música é cortada em vez de sumir aos poucos", "Baixe a música no último segundo."))
    return _pior(found), found


def molde(piece: dict) -> tuple[str, list[dict]]:
    title = texto.fold(piece["titulo"])
    found = [achado("molde", None, "o título começa como os cinco primeiros rascunhos do motor: “O segredo…”", "Escolha outro começo de título.")] if any(re.search(m, title) for m in MOLDES) else []
    return _pior(found), found


def _n(value: float) -> str:
    return f"{value:.1f}".replace(".", ",")


def _onde(piece: dict, at: float) -> int:
    return next((s["n"] for s in reversed(piece["cenas"]) if s["inicio"] <= at + .05), 1)


def _pior(found: list[dict]) -> str:
    return next((s for s in (REPROVA, NAO_CONFERIDO, AVISO) if any(f["efeito"] == s for f in found)), OK)


# ---------------------------------------------------------------- parecer
def tentar(work):
    """Uma medida que falha vira "não conferido", nunca "passou"."""
    try:
        return work()
    except (OSError, ValueError, RuntimeError, ImportError, subprocess.CalledProcessError) as exc:
        print("medida não feita:", type(exc).__name__, str(exc)[:200], flush=True)
        return None


def criticar(folder: Path, look=olhar, ask=perguntar) -> dict:
    piece, work = ler(folder), folder / "critico"
    work.mkdir(exist_ok=True)
    video, sheet = piece["video"], piece["tipo"] == "folha"
    looks, images = {}, {}
    for s in piece["cenas"]:
        if video:   # dois instantes por cena, longe dos cortes
            s["quadros"] = [p for k, x in enumerate((.3, .7)) if (p := tentar(lambda: quadro(video, s["inicio"] + (s["fim"] - s["inicio"]) * x, work / f"cena-{s['n']:02d}-{k}.jpg", s)))]
        files = [p for p in s["quadros"] if p.is_file()]
        if files:
            images[s["n"]] = files[0]
        views = [v for p in files if (v := look(p))]
        if views:
            looks[s["n"]] = views
        print("cena", s["n"], "vista", len(views), "vez(es);", memoria(), flush=True)
        if look is olhar and s["n"] % 4 == 0:
            folego()
    compared = comparar(piece, looks, ask)
    edges = tentar(lambda: cortes(video)) if video else []
    moves = tentar(lambda: camera(video, piece["cenas"])) if video else None
    measured = lambda value, rule: (NAO_CONFERIDO, []) if value is None else rule(value)
    results = {
        "assunto": assunto(piece, looks, compared), "personagem": personagem(piece, looks) if looks else (NAO_CONFERIDO, []),
        "imagem_fala": imagem_fala(piece, looks, compared), "resposta": resposta(piece, ask), "promessa": promessa(piece, looks, ask),
        "repeticao_imagem": repeticao_imagem(piece, images), "repeticao_fala": repeticao_fala(piece), "comeco": comeco(piece),
        "silencio": measured(tentar(lambda: silencios(video)), lambda q: silencio(piece, q)) if video else (NAO_SE_APLICA, []),
        "parada": measured(tentar(lambda: congelados(video)) if video else [], lambda z: parada(piece, z)),
        "ritmo": measured(None if edges is None else tentar(lambda: mesmice(video, [0.0, *edges, piece["total"]])) if video else [], lambda d: ritmo(piece, d)),
        "camera": measured(moves, lambda m: camera_calma(piece, m)) if video else (NAO_SE_APLICA, []),
        "final": measured(tentar(lambda: som_final(video, piece["total"])), lambda v: final(piece, v)) if video else (NAO_SE_APLICA, []),
        "molde": molde(piece),
    }
    if not piece["voz"]:   # as regras de fala não valem para vídeo sem voz, e a nota dele não prova nada sobre elas
        results |= {k: (NAO_SE_APLICA, []) for k, (_, _, spoken) in REGRAS.items() if spoken}
    return parecer(piece, results, looks) | {"cortes_achados": None if edges is None else len(edges), "camera": moves}


def parecer(piece: dict, results: dict, looks: dict) -> dict:
    found = [f for k in REGRAS for f in results[k][1]]
    for f in found:   # trava: regra que só avisa nunca reprova, mesmo por engano no código
        if f["efeito"] == REPROVA and REGRAS[f["regra"]][1] != REPROVA:
            raise ValueError(f"a regra {f['regra']} não pode reprovar")
    status = {k: results[k][0] for k in REGRAS}
    if REPROVA in status.values():
        verdict = NAO_PASSOU
    elif any(status[k] == NAO_CONFERIDO for k in REGRAS if REGRAS[k][1] == REPROVA):
        verdict = SEM_RESPOSTA
    else:
        verdict = PASSOU
    return {"schema": "biblr.critica.v1", "tipo": piece["tipo"], "titulo": piece["titulo"], "tema": piece["tema"], "resultado": verdict, "regras": status, "achados": found, "nota_do_founder": piece["nota"],
            "video_sha256": hashlib.sha256(piece["video"].read_bytes()).hexdigest() if piece["video"] else None, "olhares": {str(n): v for n, v in looks.items()}}


def relatorio(review: dict, run: str = "") -> str:
    """O que o Founder lê."""
    clean = lambda words: re.sub(r"\s+", " ", str(words)).replace("|", "/")
    place = lambda f: str(f["cena"]) if f["cena"] else "vídeo todo" if review["tipo"] == "video" else "folha toda"
    table = lambda rows: ["| Cena | Por quê | O que fazer |", "| --- | --- | --- |", *(f"| {place(f)} | {clean(f['porque'])} | {clean(f['fazer'])} |" for f in rows)]
    bad, warn, blank = ([f for f in review["achados"] if f["efeito"] == e] for e in (REPROVA, AVISO, NAO_CONFERIDO))
    out = [f"# {review['resultado']}: {clean(review['titulo'])}", "", f"Crítico do motor, {'vídeo final' if review['tipo'] == 'video' else 'folha de cenas'}{f', origem {run}' if run else ''}. **Sua nota:** {str(review['nota_do_founder']).replace('.', ',') if review['nota_do_founder'] is not None else 'sem nota'}."]
    for title, rows in (("Reprovou", bad), ("Não consegui conferir", blank), ("Avisos: não reprovam, confira se incomodam", warn)):
        if rows:
            out += ["", f"## {title}", "", *table(rows)]
    if not review["achados"]:
        out += ["", "Nenhum defeito encontrado nas regras abaixo."]
    out += ["", "## Regras", "", "| Regra | Resultado |", "| --- | --- |", *(f"| {REGRAS[k][0]} | {v} |" for k, v in review["regras"].items())]
    out += ["", "**Passou não quer dizer bom.** O crítico procura defeito; não mede gosto, nem se a voz combina com o público. A nota é sua."]
    return "\n".join(out) + "\n"


def lacrar(review: dict, folder: Path, run: str = "") -> str:
    """Guarda o parecer sem mostrar o resultado, para o Founder dar a nota antes. O código prova depois que nada mudou."""
    data = json.dumps(review, ensure_ascii=False, indent=1).encode("utf-8")
    (folder / "critica-lacrada.json").write_bytes(data)
    return "\n".join([f"# LACRADO: {review['titulo']}", "", f"O crítico rodou{f' na origem {run}' if run else ''}, e o resultado está guardado. Assista ao vídeo e dê a nota antes de abrir `critica-lacrada.json`.", "",
                      "**Sua nota:** sem nota.", "", f"**Código do lacre (SHA-256):** `{hashlib.sha256(data).hexdigest()}`"]) + "\n"
