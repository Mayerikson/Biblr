"""MVP12: pacote de postagem a partir da pasta do vídeo: capas (tarefa 1) e, com os textos de packaging.py, o pacote.json (tarefa 2).

Lê o que os motores já entregam (video.mp4, legendas.srt e dossie.json, ou quadros.zip e roteiro.md do Estúdio)
e um arquivo de ideias. Não prevê clique: barra letra pequena, promessa sem prova, imagem sem licença e capa repetida.
"""
from __future__ import annotations

import base64
import io
import json
import re
import subprocess
import zipfile
from functools import lru_cache
from pathlib import Path

from . import thumbnail
from .packaging import exageros, perguntar
from .publish import MAX_DESCRICAO, PACOTE, montar_descricao
from .script import render_template
from .state import sha256_file

SCHEMA = "biblr.capas.v2"
TIPOS = ("acao", "foco", "explicacao")
MAX_PALAVRAS = 5
MIN_CONTRASTE = 4.5
CELULAR = (168, 94)          # capa pequena, na lista de sugeridos
MIN_LETRA_CELULAR = 11       # altura da letra, em pixels, na capa pequena
# O modelo padrão do rembg (BRIA) não permite uso comercial; este é MIT. Nunca deixar em branco.
MODELO_RECORTE = "birefnet-general-lite"

# Tabela de docs/checkpoints/MVP2-THUMBNAIL-FIRST-2026-12-22.md. Cada critério: (pontos medidos aqui, pontos julgados).
CRITERIOS = {"leitura": (20, 0), "composicao": (10, 10), "complementa_titulo": (5, 10), "curiosidade": (0, 15),
             "diferente": (5, 5), "contraste_letra": (10, 0), "publico": (0, 10)}
JULGADOS = tuple(name for name, (_, judged) in CRITERIOS.items() if judged)


def _segundos(value: str) -> float:
    hours, minutes, seconds = value.replace(",", ".").split(":")
    return int(hours) * 3600 + int(minutes) * 60 + float(seconds)


def instantes_limpos(srt: str, fps: float, duracao: float) -> list[float]:
    """Instantes de quadros sem legenda gravada: os vãos entre uma fala e outra.

    vbp/motor/montagem.py mostra e tira cada legenda 0,04 s antes do tempo escrito e escurece os 0,55 s finais.
    """
    cues = [(_segundos(a) - .04, _segundos(b) - .04) for a, b in re.findall(r"([\d:,]+) --> ([\d:,]+)", srt)]
    frames = (n / fps for n in range(int((duracao - .6) * fps)))
    return [round(t, 3) for t in frames if not any(start - 1e-6 <= t < end - 1e-6 for start, end in cues)]


def quadros_por_cena(falas: list[str], srt: str, limpos: list[float], duracao: float) -> dict[int, float]:
    """Um quadro sem legenda para cada cena que tiver algum. A chave é o trecho, a partir de 0.

    O motor troca de cena 0,12 s antes da primeira palavra do trecho, e a legenda nunca mistura dois trechos.
    """
    cues = [(_segundos(a), t.split()) for a, t in re.findall(r"([\d:,]+) --> [\d:,]+\r?\n(.*?)(?:\r?\n\r?\n|\Z)", srt, re.S)]
    starts = []
    for fala in falas:
        if not cues:
            return {}
        starts.append(cues[0][0] - .12 if starts else 0.0)
        left = len(fala.split())
        while left > 0 and cues:
            left -= len(cues.pop(0)[1])
        if left:
            return {}      # legenda e roteiro não batem: melhor nenhum quadro que o quadro da cena errada
    starts.append(duracao)
    out = {}
    for n, (start, end) in enumerate(zip(starts, starts[1:])):
        free = [t for t in limpos if start + .04 <= t < end - .04]
        if free:
            out[n] = free[len(free) // 2]
    return out


def _medir(video: Path) -> tuple[float, float]:
    raw = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                          "stream=r_frame_rate:format=duration", "-of", "json", str(video)],
                         capture_output=True, text=True, check=True, timeout=30).stdout
    data = json.loads(raw)
    top, bottom = data["streams"][0]["r_frame_rate"].split("/")
    return int(top) / int(bottom), float(data["format"]["duration"])


def _quadro_do_video(video: Path, instante: float):
    from PIL import Image

    # meio quadro antes, para o arredondamento não cair no quadro seguinte
    raw = subprocess.run(["ffmpeg", "-loglevel", "error", "-ss", f"{max(0, instante - .012):.3f}", "-i", str(video),
                          "-frames:v", "1", "-f", "image2pipe", "-c:v", "png", "-"],
                         capture_output=True, check=True, timeout=60).stdout
    if not raw:
        raise ValueError(f"o vídeo não tem quadro em {instante} s")
    return Image.open(io.BytesIO(raw)).convert("RGB")


class Pasta:
    """A pasta de um vídeo pronto, venha do motor do MVP7 ou do Estúdio."""

    def __init__(self, folder: Path):
        self.folder, self.video = folder, folder / "video.mp4"
        dossier = folder / "dossie.json"
        self.dossie = json.loads(dossier.read_text(encoding="utf-8")) if dossier.is_file() else None
        if self.dossie:
            self.titulo = self.dossie["roteiro"].get("titulo", "")
            self.fala = " ".join(p["fala"] for p in self.dossie["roteiro"]["trechos"])
            self.fps, self.duracao = _medir(self.video)
            srt = (folder / "legendas.srt").read_text(encoding="utf-8")
            self.limpos = instantes_limpos(srt, self.fps, self.duracao)
            self.livres = quadros_por_cena([p["fala"] for p in self.dossie["roteiro"]["trechos"]], srt, self.limpos, self.duracao)
        elif (folder / "quadros.zip").is_file() and (folder / "roteiro.md").is_file():
            self.fala = (folder / "roteiro.md").read_text(encoding="utf-8")
            self.titulo = next((x[2:].strip() for x in self.fala.splitlines() if x.startswith("# ")), "")
        else:
            raise ValueError("a pasta precisa ter dossie.json (motor) ou quadros.zip e roteiro.md (Estúdio)")

    def cena(self, ideia: dict):
        """Imagem da cena e a licença dela. Sem licença, não há capa."""
        from PIL import Image

        if self.dossie:
            instante = float(ideia["quadro"])
            if not any(abs(instante - t) < .02 for t in self.limpos):
                raise ValueError(f"quadro {instante} tem legenda gravada; use o comando quadros para ver os livres")
            scene = next((s for s in self.dossie["cenas"] if s["trecho"] == ideia["trecho"]), {})
            image = _quadro_do_video(self.video, instante)
        else:
            name = f"cena_{int(ideia['quadro']):03d}.png"
            with zipfile.ZipFile(self.folder / "quadros.zip") as pack:
                image = Image.open(io.BytesIO(pack.read(name))).convert("RGB")
            report = json.loads((self.folder / "relatorio.json").read_text(encoding="utf-8"))
            scene = next((dict(r) for r in _registros(report) if str(r.get("arquivo", "")).endswith(name)), {})
        if not scene.get("licenca"):
            raise ValueError(f"cena {ideia['quadro']} sem licença registrada: não pode virar capa")
        return image, {k: scene.get(k) for k in ("arquivo", "origem", "licenca", "autor", "pagina") if scene.get(k)}


def _registros(value):
    if isinstance(value, dict):
        if "licenca" in value and "arquivo" in value:
            yield value
        for item in value.values():
            yield from _registros(item)
    elif isinstance(value, list):
        for item in value:
            yield from _registros(item)


@lru_cache(maxsize=1)
def _sessao():
    try:
        from onnxruntime import SessionOptions
        from rembg import new_session
    except ImportError as exc:
        raise RuntimeError('falta o recorte: pip install "rembg[cpu]"') from exc
    options = SessionOptions()
    # sem a reserva de memória, o mesmo recorte cai de 12,5 GB para 7 GB e cabe na máquina gratuita do GitHub
    options.enable_cpu_mem_arena = options.enable_mem_pattern = False
    return new_session(MODELO_RECORTE, sess_opts=options)


def recortar(image):
    """Separa o assunto do fundo com modelo local e livre para uso comercial."""
    session = _sessao()
    from rembg import remove

    return aparar(remove(image, session=session).convert("RGBA"))


def aparar(cut):
    """Tira a sobra em volta e arredonda o corte reto de quem encosta na borda da cena."""
    from PIL import Image, ImageFilter

    pad = 40
    room = Image.new("RGBA", (cut.width + 2 * pad, cut.height + 2 * pad))
    room.paste(cut, (pad, pad))
    alpha = room.getchannel("A")
    soft = alpha.filter(ImageFilter.GaussianBlur(16)).point(lambda v: min(255, max(0, (v - 118) * 12)))
    edge = Image.new("L", room.size, 255)          # o arredondado só vale perto das bordas da cena
    edge.paste(0, (pad + 45, pad + 45, room.width - pad - 45, room.height - pad - 45))
    room.putalpha(Image.composite(Image.composite(soft, Image.new("L", room.size), alpha), alpha, edge))
    box = room.getchannel("A").point(lambda v: 255 * (v > 40)).getbbox()
    if not box:
        raise ValueError("o recorte não achou nenhum assunto na cena")
    return room.crop(box)


def _normal(text: str) -> str:
    return " ".join(re.findall(r"\w+", text.lower()))


def conferir_ideias(ideias: list[dict], fala: str) -> None:
    errors = []
    if sorted(i.get("tipo", "") for i in ideias) != sorted(TIPOS):
        errors.append("são três capas, uma de cada tipo: " + ", ".join(TIPOS))
    if len({_normal(i.get("texto", "")) for i in ideias}) != len(ideias):
        errors.append("duas capas com o mesmo texto")
    for number, ideia in enumerate(ideias, 1):
        words = str(ideia.get("texto", "")).split()
        if not 1 <= len(words) <= MAX_PALAVRAS:
            errors.append(f"capa {number}: o texto precisa ter de 1 a {MAX_PALAVRAS} palavras")
        proof = _normal(str(ideia.get("prova", "")))
        if not proof or proof not in _normal(fala):
            errors.append(f"capa {number}: a prova não é um trecho da narração")
        grades = ideia.get("julgamento") or {}
        wrong = [k for k in grades if k not in JULGADOS]
        wrong += [k for k in JULGADOS if k in grades and not (isinstance(grades[k], (int, float)) and 0 <= grades[k] <= 10)]
        if wrong:
            errors.append(f"capa {number}: julgamento inválido em {', '.join(wrong)}; use de 0 a 10")
    if errors:
        raise ValueError("; ".join(errors))


def _faixa(value: float, zero: float, full: float) -> float:
    return min(1.0, max(0.0, (value - zero) / (full - zero)))


def pontuar(facts: dict, texto: str, titulo: str, distancia: int, julgamento: dict | None) -> dict:
    """Pontos dos sete critérios, separando o que o código mediu do que alguém julgou. Não prevê clique."""
    words = {w for w in _normal(texto).split() if len(w) > 3}
    repeated = len(words & set(_normal(titulo).split())) / len(words) if words else 0
    measured = {
        "leitura": _faixa(facts["letra_no_celular_px"], 7, 14),      # 7 px não se lê; 14 é o dobro
        "composicao": _faixa(facts["assunto_pct"], 5, 25),           # um assunto que enche a capa
        "complementa_titulo": 1 - repeated,                          # não repete as palavras do título
        "diferente": _faixa(distancia, 5, 20),                       # só entre as três; concorrente não foi medido
        "contraste_letra": _faixa(facts["contraste"], 2, 7),         # 7 é o nível mais exigente da WCAG
    }
    rows = {}
    for name, (top, judged) in CRITERIOS.items():
        grade = (julgamento or {}).get(name)
        rows[name] = {"maximo": top + judged, "medido": round(top * measured[name], 1) if top else None,
                      "julgado": round(judged * grade / 10, 1) if judged and grade is not None else None}
    missing = [name for name in JULGADOS if rows[name]["julgado"] is None]
    total = None if missing else round(sum((r["medido"] or 0) + (r["julgado"] or 0) for r in rows.values()), 1)
    return {"criterios": rows, "medido": round(sum(r["medido"] or 0 for r in rows.values()), 1),
            "falta_julgar": missing, "total": total}


def recomendar(rows: list[dict]) -> int | None:
    """A capa de maior total que o Founder não vetou. Sem julgamento completo, não recomenda."""
    if any(r["pontos"]["total"] is None for r in rows):
        return None
    free = [r for r in rows if not r["vetada"]]
    return max(free, key=lambda r: (r["pontos"]["total"], -r["capa"]))["capa"] if free else None


def vetar(out: Path, capa: int) -> dict:
    """O Founder veta uma capa; o sistema passa para a próxima."""
    path = out / "capas.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    row = next((r for r in data["capas"] if r["capa"] == capa), None)
    if not row:
        raise ValueError(f"não existe capa {capa}")
    row["vetada"] = True
    data["capa_recomendada"] = recomendar(data["capas"])
    path.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    return data


def _compor(ideia: dict, image, size, cut):
    if ideia["tipo"] == "acao":
        return thumbnail.cover_action(image, cut, ideia["texto"], size)
    if ideia["tipo"] == "foco":
        return thumbnail.cover_focus(image, tuple(ideia["alvo"]) if ideia.get("alvo") else None, ideia["texto"], size)
    return thumbnail.cover_steps(cut, ideia["texto"], size, tuple(ideia.get("giros", (180, -65, 0))))


def capas(folder: Path, ideias: list[dict], out: Path, recorte=recortar, julgado_por: str | None = None) -> dict:
    """Grava capa-1 a capa-3, deitadas e em pé, a folha de celular e o capas.json com as medidas."""
    pasta = Pasta(folder)
    conferir_ideias(ideias, pasta.fala)
    out.mkdir(parents=True, exist_ok=True)
    rows, prints, cuts = [], [], {}
    for number, ideia in enumerate(ideias, 1):
        image, credit = pasta.cena(ideia)
        sequence = ideia.get("sequencia") or [ideia]
        found, originals = [], []
        for part in sequence:
            key = part["quadro"]
            picture = image if key == ideia["quadro"] else pasta.cena(part)[0]
            originals.append(picture)
            if key not in cuts:
                try:
                    cuts[key] = recorte(picture)
                except ValueError:
                    if ideia["tipo"] != "foco":
                        raise
                    cuts[key] = None      # a capa de perto usa a cena inteira; sem assunto, só perde pontos
            found.append(cuts[key])
        cut = found if len(found) > 1 else found[0]
        for i, picture in enumerate(originals):
            picture.save(out / f"original-{number}{'' if not i else f'-{i + 1}'}.jpg", quality=88)
        row = {"capa": number, "tipo": ideia["tipo"], "texto": ideia["texto"], "prova": ideia["prova"],
               "quadro": ideia["quadro"], "credito": credit, "avisos": [], "vetada": False,
               "originais": [f"original-{number}{'' if not i else f'-{i + 1}'}.jpg" for i in range(len(originals))],
               "cenas": [p["trecho"] + 1 for p in sequence if "trecho" in p] or None}
        for name, size in (("", thumbnail.HORIZONTAL), ("-vertical", thumbnail.VERTICAL)):
            picture, facts = _compor(ideia, image, size, cut)
            if ideia["tipo"] == "foco":
                # quanto da cena o assunto ocupa; a capa mostra quase a cena toda
                facts["assunto_pct"] = thumbnail.coverage(cut, cut.width, image.size) if cut else 0.0
            path = out / f"capa-{number}{name}.jpg"
            picture.save(path, quality=92, subsampling=0)
            if facts["contraste"] < MIN_CONTRASTE:
                row["avisos"].append(f"{path.name}: contraste {facts['contraste']}, abaixo de {MIN_CONTRASTE}")
            if not name:
                left, top, *_ = thumbnail.SELO
                if facts["caixa"][2] > left and facts["caixa"][3] > top:
                    row["avisos"].append(f"{path.name}: texto embaixo do selo de duração")
                facts["letra_no_celular_px"] = round(facts["letra_px"] * .7 * CELULAR[0] / size[0], 1)
                if facts["letra_no_celular_px"] < MIN_LETRA_CELULAR:
                    row["avisos"].append(f"{path.name}: letra pequena no celular")
                mark = thumbnail.fingerprint(picture)
                if any(thumbnail.similar(mark, other) for other in prints):
                    row["avisos"].append(f"{path.name}: parecida demais com outra capa")
                prints.append(mark)
            row["vertical" if name else "horizontal"] = {"arquivo": path.name, "sha256": sha256_file(path), **facts}
        rows.append(row)
    for i, (row, ideia) in enumerate(zip(rows, ideias)):
        gap = min((prints[i] ^ other).bit_count() for j, other in enumerate(prints) if j != i)
        row["pontos"] = pontuar(row["horizontal"], ideia["texto"], pasta.titulo, gap, ideia.get("julgamento"))
        row["pontos"]["motivo"] = ideia.get("motivo")
    folha(out).save(out / "folha-celular.png")
    data = {"schema": SCHEMA, "video_sha256": sha256_file(pasta.video), "titulo": pasta.titulo or None, "capas": rows,
            "capa_recomendada": recomendar(rows), "capa_escolhida": None, "julgado_por": julgado_por,
            "aviso": "pontos são sugestão: não aprovam capa e não preveem clique. Quem aprova é o Founder; quem prova é o CTR do MVP13",
            "recorte": MODELO_RECORTE + " (MIT)", "fonte": "Montserrat, OFL", "ctr": "NOT_ASSESSED"}
    (out / "capas.json").write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    return data


def folha(out: Path):
    """As três capas em tamanho de celular: na página inicial, na lista de sugeridos e em pé."""
    from PIL import Image, ImageDraw, ImageFont

    scale, wide = 2, 390      # tela de 390 pontos, em dobro para ficar nítida
    page = Image.new("RGB", (wide * 3 * scale, 690 * scale), (255, 255, 255))
    draw = ImageDraw.Draw(page)
    font = ImageFont.truetype(str(thumbnail.CAPA_FONT), 15 * scale)
    for i in range(3):
        x = i * wide * scale
        flat, tall = (Image.open(out / f"capa-{i + 1}{n}.jpg") for n in ("", "-vertical"))
        draw.text((x + 14 * scale, 10 * scale), f"CAPA {i + 1}", font=font, fill=(15, 15, 15))
        for image, size, at in ((flat, (366, 206), (12, 38)), (flat, CELULAR, (12, 262)), (tall, (186, 331), (192, 262))):
            page.paste(image.resize((size[0] * scale, size[1] * scale), Image.Resampling.LANCZOS),
                       (x + at[0] * scale, at[1] * scale))
            if image is flat:       # selo de duração simulado, para ver o que ele esconde
                right, bottom = x + (at[0] + size[0] - 4) * scale, (at[1] + size[1] - 4) * scale
                draw.rounded_rectangle((right - 34 * scale, bottom - 16 * scale, right, bottom), 4 * scale, fill=(20, 20, 20))
                draw.text((right - 17 * scale, bottom - 8 * scale), "0:00", font=ImageFont.truetype(str(thumbnail.CAPA_FONT), 10 * scale),
                          fill=(255, 255, 255), anchor="mm")
    return page.crop((0, 0, page.width, 606 * scale))


# --- Capas sem o Claude: o modelo local sugere e julga ----------------------------------------------------------

OLHAR = """Descreva só o que está visível nesta imagem. Não adivinhe o que está fora dela ou escondido.
Responda só JSON: {"assunto": "o que é, em até 4 palavras", "mostra": "uma frase curta com a pose e o lugar", "cabeca": true se a cabeça do animal ou da pessoa aparece claramente, false se não aparece, null se não há animal nem pessoa, "olhos": quantos olhos aparecem, "membros_estranhos": true se falta, sobra ou está torta alguma parte do corpo, "nitida": true ou false, "olha_para_camera": true ou false}"""

IDEAR = """Você cria capas de vídeos curtos para o YouTube, em português do Brasil.
A NARRAÇÃO é tudo o que o vídeo diz. A capa só pode prometer o que ela entrega.

NARRAÇÃO:
{NARRACAO}

TÍTULO QUE VAI AO LADO DA CAPA: {TITULO}

CENAS QUE PODEM VIRAR CAPA:
{CENAS}

Crie três capas com ideias diferentes, uma de cada tipo:
- "acao": o assunto em movimento, recortado sobre fundo vermelho.
- "foco": um detalhe bem de perto, que ocupe quase a tela. Em "apontar", diga em até 3 palavras a parte visível de que a frase fala, para uma seta.
- "explicacao": três figuras com setas, mostrando um processo. "jeito" é "gira" quando o assunto vira no ar (use uma cena), ou "sequencia" para três cenas diferentes em ordem.
Regras do texto da capa:
- De 2 a 5 palavras, fácil de ler em um segundo. Frase que uma pessoa diria, sem ponto final.
- Abre uma dúvida que o título não responde. Não repita as palavras do título.
- Cada capa fala de um fato diferente da narração e usa cena diferente das outras.
- "prova": copie da narração, letra por letra, o pedaço que sustenta a frase.
{CORRIGIR}
Responda só JSON: {"capas": [{"tipo": "acao", "texto": "...", "prova": "...", "cena": 1, "motivo": "..."}, {"tipo": "foco", "texto": "...", "prova": "...", "cena": 2, "apontar": "...", "motivo": "..."}, {"tipo": "explicacao", "texto": "...", "prova": "...", "jeito": "sequencia", "cenas": [3, 4, 5], "motivo": "..."}]}"""

APONTAR = """Ache nesta imagem: {PARTE}. Responda só JSON: {"box_2d": [ymin, xmin, ymax, xmax]}, de 0 a 1000. Se não aparecer, responda {"box_2d": null}."""

JULGAR = """Você é um crítico exigente de capas do YouTube. Olhe a capa em anexo, como quem passa o dedo no celular.
TÍTULO AO LADO: {TITULO}
O VÍDEO DIZ: {NARRACAO}

Dê nota de 0 a 10. Capa comum merece 5; 8 ou mais é só para a que se destaca.
- "composicao": um assunto claro, grande e sem poluição.
- "complementa_titulo": soma informação ao título, sem repetir nem entregar a resposta.
- "curiosidade": dá vontade de saber a resposta.
- "diferente": foge da capa comum desse assunto.
- "publico": combina com quem gosta de curiosidades sobre o tema.
Procure também defeito: parte do corpo faltando, sobrando ou cortada, recorte malfeito, seta apontando para o lugar errado.
Responda só JSON: {"composicao": 0, "complementa_titulo": 0, "curiosidade": 0, "diferente": 0, "publico": 0, "defeito": "o defeito, ou vazio", "motivo": "o que mais ajuda e o que mais atrapalha, em uma frase"}"""


def _foto(image, side: int = 768) -> str:
    small = image.convert("RGB")
    small.thumbnail((side, side))
    data = io.BytesIO()
    small.save(data, "JPEG", quality=88)
    return "data:image/jpeg;base64," + base64.b64encode(data.getvalue()).decode("ascii")


def olhar_cenas(pasta: Pasta, sem_cenas: set[int], ask=perguntar) -> list[dict]:
    """O que cada cena mostra de verdade, visto pelo modelo. As cenas são contadas a partir de 1, como na página."""
    rows = []
    for trecho, instante in pasta.livres.items():
        row = {"cena": trecho + 1, "trecho": trecho, "quadro": instante, "recusada": None}
        rows.append(row)
        if trecho + 1 in sem_cenas:
            row["recusada"] = "proibida pelo Founder"
            continue
        try:
            image, _ = pasta.cena(row)
        except ValueError as error:
            row["recusada"] = str(error)
            continue
        seen = ask(OLHAR, 0, [_foto(image)], 400)
        row |= {k: seen.get(k) for k in ("assunto", "mostra", "cabeca", "olhos", "membros_estranhos", "nitida", "olha_para_camera")}
        if seen.get("cabeca") is False or seen.get("nitida") is False or seen.get("membros_estranhos") is True:
            row["recusada"] = "a IA viu: " + ", ".join(n for n, bad in (("sem cabeça", seen.get("cabeca") is False), ("sem nitidez", seen.get("nitida") is False),
                                                                         ("corpo estranho", seen.get("membros_estranhos") is True)) if bad)
    return rows


def sugerir_capas(pasta: Pasta, titulo: str, sem_cenas: set[int] = frozenset(), ask=perguntar) -> dict:
    """Ideias no formato de capas(), escolhidas pelo modelo local entre as cenas que passaram."""
    seen = olhar_cenas(pasta, set(sem_cenas), ask)
    free = {r["cena"]: r for r in seen if not r["recusada"]}
    if len(free) < 2:
        raise ValueError(f"só {len(free)} cena serve para capa")
    listed = "\n".join(f"{n}. {r.get('assunto')}: {r.get('mostra')}" + (" Olha para a câmera." if r.get("olha_para_camera") else "") for n, r in free.items())
    fix, problems = "", []
    for turn in range(3):
        prompt = render_template(IDEAR, {"NARRACAO": pasta.fala, "TITULO": titulo, "CENAS": listed, "CORRIGIR": fix})
        rows = ask(prompt, .6).get("capas")
        ideas = [dict(r) for r in rows if isinstance(r, dict)] if isinstance(rows, list) else []
        problems = _conferir_sugestao(ideas, free, pasta.fala, titulo)
        if not problems:
            break
        fix = "\nA resposta anterior foi recusada. Corrija:\n" + "\n".join("- " + p for p in problems)
    if problems:
        raise ValueError("o modelo não chegou a três capas válidas: " + "; ".join(problems))
    out = []
    for idea in sorted(ideas, key=lambda i: TIPOS.index(i["tipo"])):
        numbers = idea["cenas"] if idea.get("jeito") == "sequencia" and idea["tipo"] == "explicacao" else [_cena(idea)]
        parts = [{"quadro": free[n]["quadro"], "trecho": free[n]["trecho"]} for n in numbers]
        row = {"tipo": idea["tipo"], "texto": idea["texto"], "prova": idea["prova"], **parts[0], "motivo": str(idea.get("motivo") or "")[:200]}
        if len(parts) > 1:
            row["sequencia"] = parts
        if idea["tipo"] == "foco" and isinstance(idea.get("apontar"), str) and idea["apontar"].strip():
            row |= {"apontar": idea["apontar"], "alvo": _achar(pasta.cena(row)[0], idea["apontar"], ask)}
        out.append(row)
    return {"cenas_vistas": seen, "capas": out}


def _cena(idea: dict):
    value = idea.get("cena") or (idea.get("cenas") or [None])[0]
    return value if type(value) is int else None


def _conferir_sugestao(ideas: list[dict], free: dict, fala: str, titulo: str) -> list[str]:
    problems, used = [], set()
    try:
        conferir_ideias(ideas, fala)
    except ValueError as error:
        problems.append(str(error))
    for idea in ideas:
        text, kind = str(idea.get("texto") or ""), idea.get("tipo")
        problems += [f"'{text}': {p}" for p in exageros(text, fala)]
        words = {w for w in _normal(text).split() if len(w) > 3}
        if words and len(words & set(_normal(titulo).split())) * 2 > len(words):
            problems.append(f"'{text}' repete o título")
        numbers = [_cena(idea)]
        if kind == "explicacao" and idea.get("jeito") == "sequencia":
            numbers = idea.get("cenas") if isinstance(idea.get("cenas"), list) else []
            if len(numbers) != 3 or len(set(map(str, numbers))) != 3:
                problems.append("a sequência precisa de três cenas diferentes")
        elif kind == "explicacao" and idea.get("jeito") != "gira":
            problems.append("jeito da explicação precisa ser gira ou sequencia")
        if any(type(n) is not int or n not in free for n in numbers):
            problems.append(f"'{text}' usa cena fora da lista: {numbers}")
        if kind != "explicacao":
            if numbers[0] in used:
                problems.append("ação e foco usam a mesma cena")
            used.add(numbers[0])
    return problems


def _achar(image, parte: str, ask) -> list[float] | None:
    """Centro da parte apontada, de 0 a 1. Resposta duvidosa tira a seta."""
    box = ask(render_template(APONTAR, {"PARTE": parte}), 0, [_foto(image)], 200).get("box_2d")
    if not (isinstance(box, list) and len(box) == 4 and all(isinstance(v, (int, float)) and 0 <= v <= 1000 for v in box)):
        return None
    top, left, bottom, right = (v / 1000 for v in box)
    if not (0 < bottom - top and 0 < right - left and (bottom - top) * (right - left) < .4):
        return None
    return [round((left + right) / 2, 3), round((top + bottom) / 2, 3)]


def julgar(out: Path, titulo: str, fala: str, modelo: str, ask=perguntar) -> dict:
    """O modelo olha cada capa pronta, sozinha, sem ver as medidas nem outra nota. Só sugere; não aprova."""
    from PIL import Image

    path = out / "capas.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    prints = []
    for row in data["capas"]:
        with Image.open(out / row["horizontal"]["arquivo"]) as image:
            prints.append(thumbnail.fingerprint(image))
            seen = ask(render_template(JULGAR, {"TITULO": titulo, "NARRACAO": fala}), 0, [_foto(image)], 500)
        row["julgamento"] = {k: seen[k] for k in JULGADOS if type(seen.get(k)) in (int, float) and 0 <= seen[k] <= 10}
        row["pontos"]["motivo"] = str(seen.get("motivo") or "")[:240]
        defect = str(seen.get("defeito") or "").strip()
        if defect and _normal(defect) not in ("vazio", "nenhum", "não há", "sem defeito", "nenhum defeito"):
            row["avisos"].append(f"a IA viu defeito: {defect[:160]}")
    for i, row in enumerate(data["capas"]):
        gap = min((prints[i] ^ other).bit_count() for j, other in enumerate(prints) if j != i)
        row["pontos"] = {**pontuar(row["horizontal"], row["texto"], titulo, gap, row["julgamento"]), "motivo": row["pontos"]["motivo"]}
    data |= {"titulo": titulo, "julgado_por": modelo + ", sem ver medidas nem a nota do Founder", "capa_recomendada": recomendar(data["capas"])}
    path.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    return data


def montar(folder: Path, out: Path, textos: dict, capas_feitas: dict | None, falha: str | None = None) -> dict:
    """pacote.json no contrato biblr.pacote.v1. O que só o Founder decide sai nulo, e nada sai aprovado."""
    record = folder / "ficha.json"
    language = (json.loads(record.read_text(encoding="utf-8")).get("idioma") if record.is_file() else None) or "pt-BR"
    text = textos["descricao"]
    if textos["fontes"]:
        text += "\n\nFontes:\n" + "\n".join("- " + url for url in textos["fontes"])
    size = len(montar_descricao(text, textos["hashtags"], textos["creditos"]))
    issues = list(textos["pendencias"])
    if size > MAX_DESCRICAO:
        issues.append(f"a descrição com os créditos tem {size} letras; o YouTube aceita {MAX_DESCRICAO}")
    rows = capas_feitas["capas"] if capas_feitas else []
    issues.append("conferir na imagem original se a capa tem defeito de corpo: a IA não aprova capa" if rows else f"capa sem o Claude: {falha or 'não foi feita'}")
    data = {"schema": PACOTE, "video_sha256": textos["video_sha256"], "idioma": language, "plataforma": "youtube",
            "titulos": [t["titulo"] for t in textos["titulos"]], "titulo_escolhido": None,
            "capas": [r["horizontal"]["arquivo"] for r in rows], "capa_escolhida": None, "descricao": text,
            "palavras_chave": textos["palavras_chave"], "hashtags": textos["hashtags"], "creditos": textos["creditos"],
            "aviso_ia": True if textos["imagem_gerada"] else None, "infantil": None, "horario_sugerido": None,
            "pendencias": issues, "aprovado_em": None}
    (out / "pacote.json").write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    return data
