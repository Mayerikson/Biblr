"""MVP12: pacote de postagem a partir da pasta do vídeo: capas (tarefa 1), textos de packaging.py no pacote.json (tarefa 2), horário sugerido (tarefa 3)
e registro do que o Founder escolheu e aprovou (tarefa 4).

Lê o que os motores já entregam (video.mp4, legendas.srt e dossie.json, ou quadros.zip e roteiro.md do Estúdio)
e um arquivo de ideias. Não prevê clique: barra letra pequena, promessa sem prova, imagem sem licença e capa repetida.
"""
from __future__ import annotations

import base64
import hashlib
import io
import json
import re
import subprocess
import tomllib
import zipfile
from datetime import datetime, time, timedelta, timezone
from functools import lru_cache
from pathlib import Path
from zoneinfo import ZoneInfo

from . import ficha, publish, resultados, thumbnail
from .packaging import _promessa, _raizes, exageros, perguntar, soltar_memoria, tem_trecho
from .obs import StageResult
from .publish import BRASILIA, MAX_DESCRICAO, PACOTE, montar_descricao
from .script import render_template
from .state import sha256_file

SCHEMA = "biblr.capas.v2"
TIPOS = ("acao", "foco", "explicacao")
SEM_GIRO = ("acao", "foco", "foco")      # sem movimento para explicar, a terceira é outro detalhe de perto
MAX_PALAVRAS = 5
MIN_CONTRASTE = 4.5
CELULAR = (168, 94)          # capa pequena, na lista de sugeridos
MIN_LETRA_CELULAR = 11       # altura da letra, em pixels, na capa pequena
MIN_LETRA_SUGESTAO = 9       # frase da IA abaixo disso nem é montada; entre 9 e 11, sai com aviso
# O modelo padrão do rembg (BRIA) não permite uso comercial; este é MIT. Nunca deixar em branco.
MODELO_RECORTE = "birefnet-general-lite"
PONTOS_PALAVRAS = {3: 5, 4: 3}  # até três palavras, 5 pontos; quatro, 3; cinco, nenhum
MIN_BRACOS = 2               # polvo, aranha e parecidos: menos que isto à vista, não dá para reconhecer

# Tabela de docs/checkpoints/MVP2-THUMBNAIL-FIRST-2026-12-22.md. Cada critério: (pontos medidos aqui, pontos julgados).
CRITERIOS = {"leitura": (20, 0), "composicao": (10, 10), "complementa_titulo": (5, 10), "curiosidade": (0, 15),
             "diferente": (5, 5), "contraste_letra": (10, 0), "publico": (0, 10)}
NOMES = {"leitura": "leitura", "composicao": "composição", "complementa_titulo": "complementar o título", "curiosidade": "curiosidade",
         "diferente": "ser diferente", "contraste_letra": "contraste", "publico": "combinar com o público"}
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
    if sorted(str(i.get("tipo")) for i in ideias) not in (sorted(TIPOS), sorted(SEM_GIRO)):
        errors.append("são três capas: acao, foco e explicacao, ou acao e dois focos")
    if len({i.get("quadro") for i in ideias if i.get("tipo") == "foco"}) < sum(i.get("tipo") == "foco" for i in ideias):
        errors.append("dois focos na mesma cena")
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
        # 15 pontos da letra (7 px não se lê; 14 é o dobro) e 5 das palavras. Poucas palavras é hipótese, não prova
        "leitura": (15 * _faixa(facts["letra_no_celular_px"], 7, 14) + PONTOS_PALAVRAS.get(max(3, len(texto.split())), 0)) / 20,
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
    """A capa de maior total entre as que não foram eliminadas nem vetadas. Sem julgamento completo, não recomenda."""
    free = [r for r in rows if not r["vetada"]]
    if free and all("ordem" in r for r in free):      # já medidas e ordenadas sem IA (postagem.py)
        return min(free, key=lambda r: r["ordem"])["capa"]
    if any(r["pontos"]["total"] is None for r in free):
        return None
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
    trocar_capas(out, data["capas"])
    return data


def vetar_titulo(folder: Path) -> str:
    """O Founder veta o título escolhido; entra o próximo da ordem da régua."""
    pack = _ler_pacote(folder)
    now = pack["titulos"].index(pack["titulo_escolhido"]) if pack["titulo_escolhido"] in pack["titulos"] else -1
    if now + 1 >= len(pack["titulos"]):
        raise ValueError("não há outro título: escreva os textos de novo")
    escolher(folder, titulo=now + 2)
    return pack["titulos"][now + 1]


def _compor(ideia: dict, image, size, cut):
    if ideia["tipo"] == "acao":
        return thumbnail.cover_action(image, cut, ideia["texto"], size)
    if ideia["tipo"] == "foco":
        return thumbnail.cover_focus(image, tuple(ideia["alvo"]) if ideia.get("alvo") else None, ideia["texto"], size)
    return thumbnail.cover_steps(cut, ideia["texto"], size, tuple(ideia.get("giros", (180, -65, 0))))


def capas(folder: Path, ideias: list[dict], out: Path, recorte=recortar, julgado_por: str | None = None,
          prontos: dict | None = None) -> dict:
    """Grava capa-1 a capa-3, deitadas e em pé, a folha de celular e o capas.json com as medidas."""
    pasta = Pasta(folder)
    conferir_ideias(ideias, pasta.fala)
    out.mkdir(parents=True, exist_ok=True)
    path = out / "capas.json"
    again = path.is_file() and json.loads(path.read_text(encoding="utf-8")).get("nenhuma_passou")
    trocar_capas(out, None)      # antes de mexer nas imagens: se parar no meio, a aprovação já caiu
    rows, prints, cuts = [], [], dict(prontos or {})
    for number, ideia in enumerate(ideias, 1):
        image, credit = pasta.cena(ideia)
        key = ideia["quadro"]
        if key not in cuts:
            try:
                cuts[key] = recorte(image)
            except ValueError:
                if ideia["tipo"] != "foco":
                    raise
                cuts[key] = None      # a capa de perto usa a cena inteira; sem assunto, só perde pontos
        cut = cuts[key]
        image.save(out / f"original-{number}.jpg", quality=88)
        row = {"capa": number, "tipo": ideia["tipo"], "texto": ideia["texto"], "prova": ideia["prova"],
               "quadro": ideia["quadro"], "credito": credit, "avisos": [], "vetada": False,
               "original": f"original-{number}.jpg", "cena": ideia["trecho"] + 1 if "trecho" in ideia else None}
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
        if false := exageros(ideia["texto"], pasta.fala):
            row["vetada"] = True
            row["avisos"].append("a frase promete demais: " + "; ".join(false))
        rows.append(row)
    for i, (row, ideia) in enumerate(zip(rows, ideias)):
        gap = min((prints[i] ^ other).bit_count() for j, other in enumerate(prints) if j != i)
        row["pontos"] = pontuar(row["horizontal"], ideia["texto"], pasta.titulo, gap, ideia.get("julgamento"))
        row["pontos"]["motivo"] = ideia.get("motivo")
    folha(out).save(out / "folha-celular.png")
    data = {"schema": SCHEMA, "video_sha256": sha256_file(pasta.video), "titulo": pasta.titulo or None, "capas": rows,
            "capa_recomendada": recomendar(rows), "capa_escolhida": None, "julgado_por": julgado_por,
            "aviso": "pontos são sugestão: não aprovam capa e não preveem clique. Quem aprova é o Founder; quem prova é o CTR do MVP13",
            "recorte": MODELO_RECORTE + " (MIT)", "fonte": "Montserrat, OFL", "ctr": "NOT_ASSESSED", "rodada": 2 if again else 1}
    (out / "capas.json").write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    trocar_capas(out, rows)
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


# --- Capas sem o Claude: o código escolhe as cenas que servem, o modelo local sugere e julga --------------------

BORDA_ACAO, MIN_ACAO, MIN_FOCO = .05, 10, 25      # medido em 24 cenas: acima disso, o recorte sai com corte reto
GIRO = {"gira", "giram", "girar", "vira", "viram", "virar", "rodar", "roda"}

OLHAR = """Descreva só o que está visível nesta imagem. Não adivinhe o que está fora dela ou escondido.
Responda só JSON: {"assunto": "o que é, em até 4 palavras", "mostra": "uma frase curta com a pose e o lugar", "cabeca": true se a cabeça do animal ou da pessoa aparece claramente, false se não aparece, null se não há animal nem pessoa, "membros_estranhos": true se falta, sobra ou está torta alguma parte do corpo, "nitida": true ou false, "olha_para_camera": true ou false}"""

IDEAR = """Você escreve a frase da capa de vídeos curtos para o YouTube, em português do Brasil.
A NARRAÇÃO é tudo o que o vídeo diz. A capa só pode prometer o que ela entrega.

NARRAÇÃO:
{NARRACAO}

TÍTULO QUE VAI AO LADO DA CAPA: {TITULO}

Crie três capas, cada uma sobre um fato diferente da narração:
{PEDIDOS}

Para cada capa, escreva 3 frases possíveis:
- De 2 a 4 palavras curtas, de no máximo 7 letras cada. Fala de gente, não de livro.
- Mostra um pedaço estranho do fato e deixa a dúvida no ar. Não entrega a explicação.
- Não repete as palavras do título.
Exemplos de tom, de um vídeo sobre flamingo: "Isso não é joelho", "Ele nasceu cinza", "Dorme assim?".
- "prova": copie da narração, letra por letra, o pedaço que sustenta as frases.
{CORRIGIR}
Responda só JSON: {"capas": [{"capa": 1, "cena": número da cena, "prova": "...", "frases": ["...", "...", "..."], "apontar": "parte visível do corpo que a frase cita, ou vazio"}]}"""

APONTAR = """Ache nesta imagem: {PARTE}. Responda só JSON: {"box_2d": [ymin, xmin, ymax, xmax]}, de 0 a 1000. Se não aparecer, responda {"box_2d": null}."""

JULGAR = """Você é um crítico exigente de capas do YouTube. Olhe a capa em anexo, como quem passa o dedo no celular.
TÍTULO AO LADO: {TITULO}
O VÍDEO DIZ: {NARRACAO}

Dê nota de 0 a 10. Capa comum merece 5; 8 ou mais é só para a que se destaca.
- "composicao": um assunto claro e grande, com a cabeça e os olhos fáceis de ver, sem poluição.
- "complementa_titulo": soma informação ao título, sem repetir nem entregar a resposta.
- "curiosidade": dá vontade de saber a resposta.
- "diferente": foge da capa comum desse assunto.
- "publico": combina com crianças de 6 a 9 anos: cores alegres e nada assustador.
Procure também defeito: parte do corpo faltando, sobrando ou cortada, recorte malfeito, seta apontando para o lugar errado.
Responda só JSON: {"composicao": 0, "complementa_titulo": 0, "curiosidade": 0, "diferente": 0, "publico": 0, "defeito": "o defeito, ou vazio", "motivo": "o que mais ajuda e o que mais atrapalha, em uma frase"}"""


def _foto(image, side: int = 768) -> str:
    small = image.convert("RGB")
    small.thumbnail((side, side))
    data = io.BytesIO()
    small.save(data, "JPEG", quality=88)
    return "data:image/jpeg;base64," + base64.b64encode(data.getvalue()).decode("ascii")


def medir_recorte(cut) -> dict:
    """Quanto da cena o assunto ocupa e quanto do contorno dele está cortado pela borda da cena."""
    from PIL import ImageStat

    solid = cut.getchannel("A").point(lambda v: 255 * (v > 128))
    box, (w, h) = solid.getbbox(), solid.size
    if not box:
        return {"assunto_pct": 0.0, "borda": 0.0}
    sides = ((0, 0, 2, h), (w - 2, 0, w, h), (0, 0, w, 2), (0, h - 2, w, h))
    touching = sum(ImageStat.Stat(solid.crop(side)).sum[0] for side in sides) / 255 / 2
    return {"assunto_pct": round(100 * ImageStat.Stat(solid).mean[0] / 255, 1),
            "borda": round(touching / (2 * (box[2] - box[0] + box[3] - box[1])), 3)}


def recortar_cenas(pasta: Pasta, out: Path, sem_cenas: set[int], cortar=None) -> list[dict]:
    """Recorta todas as cenas antes de tudo, para o modelo só receber as que rendem capa. Conta as cenas a partir de 1."""
    if cortar is None:
        from rembg import remove

        session = _sessao()

        def cortar(image):
            return remove(image, session=session).convert("RGBA")

    (out / "recortes").mkdir(parents=True, exist_ok=True)
    rows = []
    for trecho, instante in pasta.livres.items():
        row = {"cena": trecho + 1, "trecho": trecho, "quadro": instante, "serve": [], "recusada": None}
        rows.append(row)
        if trecho + 1 in sem_cenas:
            row["recusada"] = "proibida pelo Founder"
            continue
        try:
            image, _ = pasta.cena(row)
            cut = cortar(image)
            row |= medir_recorte(cut)
            aparar(cut).save(out / "recortes" / f"{trecho}.png")
        except ValueError as error:
            row["recusada"] = str(error)
            continue
        if row["borda"] <= BORDA_ACAO and row["assunto_pct"] >= MIN_ACAO:
            row["serve"].append("acao")
        if row["assunto_pct"] >= MIN_FOCO:
            row["serve"].append("foco")
        if not row["serve"]:
            row["recusada"] = "assunto pequeno ou cortado na borda"
    (out / "recortes.json").write_text(json.dumps(rows, ensure_ascii=False, indent=1), encoding="utf-8")
    return rows


def recortes_prontos(out: Path) -> dict:
    from PIL import Image

    path = out / "recortes.json"
    rows = json.loads(path.read_text(encoding="utf-8")) if path.is_file() else []
    return {r["quadro"]: Image.open(out / "recortes" / f"{r['trecho']}.png").convert("RGBA") for r in rows
            if (out / "recortes" / f"{r['trecho']}.png").is_file()}


def olhar_cenas(pasta: Pasta, rows: list[dict], ask=perguntar) -> None:
    """O modelo olha, sem saber o tema, as maiores de cada tipo. Só recusa; quem aprova é o Founder."""
    big = sorted((r for r in rows if not r["recusada"]), key=lambda r: -r["assunto_pct"])
    chosen = {r["cena"] for kind in ("acao", "foco") for r in [r for r in big if kind in r["serve"]][:5]}
    subject = _raizes(f"{pasta.fala} {pasta.dossie['roteiro'].get('tema') or ''}")
    for count, row in enumerate((r for r in rows if r["cena"] in chosen), 1):
        seen = ask(OLHAR, 0, [_foto(pasta.cena(row)[0])], 400)
        row |= {k: seen.get(k) for k in ("assunto", "mostra", "cabeca", "membros_estranhos", "nitida", "olha_para_camera")}
        bad = [name for name, wrong in (("sem cabeça", seen.get("cabeca") is False), ("sem nitidez", seen.get("nitida") is False),
                                        ("corpo estranho", seen.get("membros_estranhos") is True),
                                        ("outro assunto", not _raizes(str(seen.get("assunto"))) & subject)) if wrong]
        row["recusada"] = "a IA viu: " + ", ".join(bad) if bad else None
        if count % 4 == 0 and ask is perguntar:
            soltar_memoria()
    for row in rows:
        if row["cena"] not in chosen and not row["recusada"]:
            row["recusada"] = "não entrou nas maiores"


def sugerir_capas(pasta: Pasta, titulo: str, rows: list[dict], prontos: dict, ask=perguntar) -> dict:
    """Três ideias no formato de capas(). A frase só vale se couber grande na capa e passar na conferência da promessa."""
    olhar_cenas(pasta, rows, ask)
    lists = {kind: {r["cena"]: r for r in rows if not r["recusada"] and kind in r["serve"]} for kind in ("acao", "foco")}
    third = "explicacao" if GIRO & set(_normal(pasta.fala).split()) else "foco"
    lists["explicacao"] = lists["acao"]
    kinds = ("acao", "foco", third)
    if not lists["acao"] or len(lists["foco"]) < 1 + (third == "foco"):
        raise ValueError(f"faltam cenas que sirvam: {len(lists['acao'])} para ação e {len(lists['foco'])} para foco")
    what = {"acao": "o assunto inteiro, recortado, em fundo vermelho", "foco": "um detalhe bem de perto",
            "explicacao": "o assunto repetido três vezes, girando no ar, com setas"}
    asked = "\n".join(f"Capa {n}: {what[kind]}. Cenas que servem: " + "; ".join(
        f"{c} ({r.get('mostra')}{', olhando para a câmera' if r.get('olha_para_camera') else ''})" for c, r in lists[kind].items()) for n, kind in enumerate(kinds, 1))
    done: dict[int, dict] = {}
    refused: list[str] = []
    for _ in range(3):
        fix = "\nEstas frases foram recusadas. Não repita o erro:\n" + "\n".join("- " + r for r in refused[-9:]) if refused else ""
        answer = ask(render_template(IDEAR, {"NARRACAO": pasta.fala, "TITULO": titulo, "PEDIDOS": asked, "CORRIGIR": fix}), .7).get("capas")
        waiting = []
        for item in answer if isinstance(answer, list) else []:
            number = item.get("capa") if isinstance(item, dict) else None
            if number not in (1, 2, 3) or number in done:
                continue
            kind, scene = kinds[number - 1], item.get("cena")
            if type(scene) is not int or scene not in lists[kind]:
                refused.append(f"capa {number}: a cena {scene} não serve para ela")
                continue
            for text in item.get("frases") if isinstance(item.get("frases"), list) else []:
                text = " ".join(str(text).split()).rstrip(".")
                row = {"tipo": kind, "texto": text, "prova": str(item.get("prova") or ""), "quadro": lists[kind][scene]["quadro"],
                       "trecho": lists[kind][scene]["trecho"], "apontar": str(item.get("apontar") or ""), "alvo": None}
                problems = _conferir_frase(row, pasta, titulo, prontos)
                if problems:
                    refused.append(f"{text}: {'; '.join(problems)}")
                else:
                    waiting.append((number, row))
        for (number, row), problem in zip(waiting, _promessa([r["texto"] for _, r in waiting], pasta.fala, ask) if waiting else []):
            clash = any(d["texto"].lower() == row["texto"].lower() or (d["tipo"] == row["tipo"] and d["quadro"] == row["quadro"])
                        or _normal(d["prova"]) == _normal(row["prova"]) for d in done.values())
            if problem or clash:
                refused.append(f"{row['texto']}: {problem or 'repete a cena ou o fato de outra capa'}")
            elif number not in done:
                done[number] = row
        if len(done) == 3:
            break
    for line in refused:
        print("capa recusada:", line, flush=True)
    if len(done) < 3:
        raise ValueError(f"passaram {len(done)} de 3 capas. Últimas recusas: " + "; ".join(refused[-4:]))
    for row in done.values():
        # a seta só existe quando a frase ou a prova cita a parte: olho não é coração
        if row["tipo"] == "foco" and _raizes(row["apontar"]) and _raizes(row["apontar"]) <= _raizes(row["texto"] + " " + row["prova"]):
            row["alvo"] = _achar(pasta.cena(row)[0], row["apontar"], ask)
    return {"cenas_vistas": rows, "recusadas": refused, "capas": [done[n] for n in (1, 2, 3)]}


def _conferir_frase(row: dict, pasta: Pasta, titulo: str, prontos: dict) -> list[str]:
    text = row["texto"]
    problems = exageros(text, pasta.fala)
    if not 2 <= len(text.split()) <= MAX_PALAVRAS:
        problems.append(f"precisa ter de 2 a {MAX_PALAVRAS} palavras")
    if not tem_trecho(row["prova"], pasta.fala):
        problems.append("a prova não é um trecho da narração")
    words = _raizes(text)
    if words and len(words & _raizes(titulo)) * 2 > len(words):
        problems.append("repete o título")
    if not problems:      # monta de verdade, sem gravar, para medir a letra
        try:
            facts = _compor(row, pasta.cena(row)[0], thumbnail.HORIZONTAL, prontos.get(row["quadro"]))[1]
            if facts["letra_px"] * .7 * CELULAR[0] / 1280 < MIN_LETRA_SUGESTAO:
                problems.append("palavra comprida demais: a letra fica pequena no celular")
        except ValueError as error:
            problems.append(str(error))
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


def conferir_corpo(path: Path, ask=None) -> dict:
    """Olha o bicho na capa, com a conferência do motor. Na capa, a dúvida também elimina.

    O motor só reprova um desenho quando dois olhares concordam. Aqui basta um olhar não achar a cabeça: há outras capas.
    No polvo e nos outros sem cabeça clara, o que diz qual é o bicho são os braços. Sem eles, a capa parece uma massa estranha.
    """
    from .motor import corpo

    seen = corpo.conferir(path, ask or corpo.perguntar)
    looks, reasons = seen["olhares"], list(seen["motivos"])
    first = looks[0] if looks else {}
    limit, clear_head = corpo.tipo(first.get("kind"))
    if seen["situacao"] == corpo.SEM_CORPO and (corpo.tem_rosto(first) or corpo._conta(first, "legs")):
        reasons.append("há olhos ou patas, mas a IA não reconhece o bicho")
    elif seen["situacao"] == corpo.OK and clear_head and not _cabeca_confirmada(looks):
        reasons.append("a cabeça não aparece com certeza")
    elif seen["situacao"] == corpo.OK and limit and limit > 2 and not clear_head and corpo._conta(first, "legs") < MIN_BRACOS:
        reasons.append("quase não aparecem braços ou patas: não dá para reconhecer o bicho")
    fell = reasons and seen["situacao"] in (corpo.OK, corpo.SEM_CORPO)
    return {"situacao": corpo.DEFEITO if fell else seen["situacao"], "motivos": reasons, "olhares": looks}


def _cabeca_confirmada(looks: list[dict]) -> bool:
    """O primeiro olhar viu rosto, e o pedaço que ele apontou como cabeça tem mesmo rosto."""
    from .motor import corpo

    close = looks[1].get("perto_da_cabeca") if len(looks) > 1 and isinstance(looks[1], dict) else None
    parts = close.get("parts") if isinstance(close, dict) else None
    return corpo.tem_rosto(looks[0]) and isinstance(parts, list) and bool({str(p).lower().rstrip("s") for p in parts} & corpo.ROSTO)


def ordenar_titulos(titulos: list[dict], assunto: str) -> list[dict]:
    """O primeiro é o escolhido pela régua: o que mais diz o bicho e a curiosidade do vídeo; no empate, o mais curto.

    A promessa falsa já caiu antes, em packaging.py. Aqui não há IA: a mesma lista dá sempre a mesma ordem.
    """
    roots = _raizes(assunto)
    return sorted(titulos, key=lambda t: (-len(_raizes(t["titulo"]) & roots), len(t["titulo"])))


def julgar(out: Path, titulo: str, fala: str, modelo: str, ask=perguntar, olhar=None) -> dict:
    """O modelo olha cada capa pronta, sozinha, sem ver as medidas nem outra nota. Corpo com defeito ou em dúvida elimina."""
    from PIL import Image

    from .motor import corpo

    path = out / "capas.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    prints = []
    for row in data["capas"]:
        with Image.open(out / row["horizontal"]["arquivo"]) as image:
            prints.append(thumbnail.fingerprint(image))
            seen = ask(render_template(JULGAR, {"TITULO": titulo, "NARRACAO": fala}), 0, [_foto(image)], 500)
        # a capa de explicação repete o bicho três vezes de propósito: nela, olha a cena de onde ele saiu
        body = conferir_corpo(out / (row["original"] if row.get("tipo") == "explicacao" else row["horizontal"]["arquivo"]), olhar)
        row["corpo"] = {k: body[k] for k in ("situacao", "motivos")}
        if body["situacao"] not in (corpo.OK, corpo.SEM_CORPO):
            row["vetada"] = True
            row["avisos"].append("eliminada pelo corpo: " + "; ".join(body["motivos"]))
        if ask is perguntar:
            soltar_memoria()
        row["julgamento"] = {k: seen[k] for k in JULGADOS if type(seen.get(k)) in (int, float) and 0 <= seen[k] <= 10}
        row["pontos"]["motivo"] = str(seen.get("motivo") or "")[:240]
        defect = str(seen.get("defeito") or "").strip()
        if defect and _normal(defect) not in ("vazio", "nenhum", "não há", "sem defeito", "nenhum defeito"):
            row["avisos"].append(f"a IA viu defeito: {defect[:160]}")
    for i, row in enumerate(data["capas"]):
        gap = min((prints[i] ^ other).bit_count() for j, other in enumerate(prints) if j != i)
        row["pontos"] = {**pontuar(row["horizontal"], row["texto"], titulo, gap, row["julgamento"]), "motivo": row["pontos"]["motivo"]}
    data |= {"titulo": titulo, "julgado_por": modelo + ", sem ver medidas nem a nota do Founder", "capa_recomendada": recomendar(data["capas"]),
             "nenhuma_passou": all(r["vetada"] for r in data["capas"])}
    path.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    _proibir_cenas(out, {r["quadro"] for r in data["capas"] if r["corpo"]["situacao"] not in (corpo.OK, corpo.SEM_CORPO)})
    trocar_capas(out, data["capas"])
    return data


def _proibir_cenas(out: Path, quadros: set[float]) -> None:
    """Cena que rendeu capa com defeito não volta na rodada seguinte."""
    path = out / "recortes.json"
    if quadros and path.is_file():
        rows = json.loads(path.read_text(encoding="utf-8"))
        for row in rows:
            if row["quadro"] in quadros:
                row["recusada"] = "rendeu capa com defeito no corpo"
        path.write_text(json.dumps(rows, ensure_ascii=False, indent=1), encoding="utf-8")


def motivo(row: dict) -> str:
    """Uma linha, tirada dos próprios pontos: onde a capa foi melhor."""
    rows = row["pontos"]["criterios"]
    best = sorted(rows, key=lambda k: -((rows[k]["medido"] or 0) + (rows[k]["julgado"] or 0)) / rows[k]["maximo"])[:2]
    return f"maior nota entre as que passaram, {row['pontos']['total']} de 100; melhor em " + " e ".join(NOMES[k] for k in best)


# --- Horário: hipótese da tabela "Melhor dia e horário" de docs/mvp7/MVP7-PRODUCT-SCOPE.md, sem IA ----------------

UTEIS = (0, 1, 2, 3, 4)      # segunda é 0
HORARIOS = {"longo": (((6,), 10), (UTEIS, 15)), "short": (((4,), 12), ((4,), 18))}      # dias e hora, no fuso do público
# Só os públicos do escopo. Idioma sem país não diz o fuso: fica vazio, sem adivinhar.
FUSOS = {"pt-br": ("Brasil", "America/Sao_Paulo"), "en-us": ("Estados Unidos, costa leste", "America/New_York"),
         "es-mx": ("México, região central", "America/Mexico_City"), "es-es": ("Espanha", "Europe/Madrid"),
         "zh-tw": ("Taiwan", "Asia/Taipei")}
ANTECEDENCIA = timedelta(hours=24)      # tempo para o Founder revisar


def estudo(canal: str | None, segundos: float | None) -> tuple[str, tuple] | None:
    """Data do estudo e as opções da duração do vídeo, para canal que tem estudo em config/horarios.toml."""
    table = tomllib.loads((Path(__file__).resolve().parents[1] / "config" / "horarios.toml").read_text(encoding="utf-8"))
    found = next((v for k, v in table.items() if _normal(k) == _normal(canal or "")), None)
    if not found or segundos is None:
        return None
    row = next((f for f in found["faixas"] if segundos <= f["ate_s"]), None)
    return (found["estudo_em"], tuple((tuple(o["dias"]), o["hora"]) for o in row["opcoes"])) if row else None


def sugerir_horarios(idioma: str, formato: str | None, agora: datetime | None = None, canal: str | None = None,
                     segundos: float | None = None) -> dict | None:
    """Os dois horários da tabela, o mais próximo primeiro, com o fuso do público. Sem fuso ou formato, não sugere."""
    audience = FUSOS.get(idioma.strip().lower().replace("_", "-"))
    if not audience or formato not in HORARIOS:
        return None
    place, zone = audience[0], ZoneInfo(audience[1])
    earliest = (agora or datetime.now(timezone.utc)).astimezone(timezone.utc) + ANTECEDENCIA
    first_day = earliest.astimezone(zone).date()
    study, found = estudo(canal, segundos), []
    for days, hour in study[1] if study else HORARIOS[formato]:
        options = (datetime.combine(first_day + timedelta(days=n), time(hour), zone) for n in range(8))
        found.append(next(o for o in options if o.weekday() in days and o.astimezone(timezone.utc) >= earliest))
    return {"publico": place, "formato": formato, "opcoes": [o.isoformat() for o in sorted(found)],
            "estudo_em": study[0] if study else None}


def _idioma(folder: Path) -> str:
    record = folder / "ficha.json"
    return (json.loads(record.read_text(encoding="utf-8")).get("idioma") if record.is_file() else None) or "pt-BR"


def horarios_da_pasta(folder: Path, agora: datetime | None = None) -> dict | None:
    """Mede o vídeo para saber a linha da tabela e lê o idioma na ficha."""
    record, measured = folder / "ficha.json", ficha.medir(folder / "video.mp4")
    channel = json.loads(record.read_text(encoding="utf-8")).get("canal") if record.is_file() else None
    return sugerir_horarios(_idioma(folder), resultados.formato(measured), agora, channel, measured["duracao_s"])


def montar(folder: Path, out: Path, textos: dict, capas_feitas: dict | None, falha: str | None = None,
           horarios: dict | None = None, refazer: bool = False) -> dict:
    """pacote.json no contrato biblr.pacote.v1. A régua põe um título e uma capa; infantil sai nulo, e nada sai aprovado."""
    if (out / "pacote.json").is_file() and not refazer and _tem_escolha(out, _ler_pacote(out)):
        raise ValueError("este pacote já tem escolhas suas. Montar de novo apaga as escolhas e a aprovação; se for isso mesmo, use --refazer")
    language = _idioma(folder)
    text = textos["descricao"]
    if textos["fontes"]:
        text += "\n\nFontes:\n" + "\n".join("- " + url for url in textos["fontes"])
    size = len(montar_descricao(text, textos["hashtags"], textos["creditos"]))
    issues = list(textos["pendencias"])
    if size > MAX_DESCRICAO:
        issues.append(f"a descrição com os créditos tem {size} letras; o YouTube aceita {MAX_DESCRICAO}")
    rows = [r for r in capas_feitas["capas"] if not r["vetada"]] if capas_feitas else []
    if not rows:
        issues.append(f"{SEM_CAPA}: {falha or 'não foi feita'}")
    elif not _corpo_ok(out, rows, _da_regua(rows)):
        issues.append(CONFERIR_CAPA)
    if horarios:
        issues.append(ACEITAR_HORARIO)
    else:
        issues.append(f"{SEM_HORARIO}: o idioma {language} não diz o país do público, ou ele não está na tabela")
    if textos["imagem_gerada"]:
        issues.append(CONFIRMAR_AVISO)
    data = {"schema": PACOTE, "video_sha256": textos["video_sha256"], "idioma": language, "plataforma": "youtube",
            "titulos": [t["titulo"] for t in textos["titulos"]], "titulo_escolhido": textos["titulos"][0]["titulo"],
            "capas": [r["horizontal"]["arquivo"] for r in rows], "capa_escolhida": _da_regua(rows), "descricao": text,
            "palavras_chave": textos["palavras_chave"], "hashtags": textos["hashtags"], "creditos": textos["creditos"],
            "aviso_ia": True if textos["imagem_gerada"] else None, "infantil": None, "horario_sugerido": horarios["opcoes"][0] if horarios else None,
            "pendencias": issues, "aprovado_em": None}
    (out / APROVACAO).unlink(missing_ok=True)
    _gravar_pacote(out, data)
    return data


# --- Escolha e aprovação do Founder (tarefa 4). A conferência é a do MVP13: aqui só se registra --------------------

APROVACAO = "aprovacao-pacote.json"      # só do MVP12: guarda o código do que o Founder viu. Não faz parte do contrato
CONFERIR_CAPA = "conferir na imagem original se a capa tem defeito de corpo: a régua não confirmou esta"
ACEITAR_HORARIO = "horário: é só sugestão; aceite ou troque"
CONFIRMAR_AVISO = "aviso de IA: sugerido como sim, porque há imagem gerada; confirme"
CAMPOS = ("titulos", "titulo_escolhido", "capas", "capa_escolhida", "infantil", "aviso_ia", "horario_sugerido", "pendencias", "aprovado_em")
SEM_CAPA, SEM_HORARIO = "capa sem o Claude", "horário sem sugestão"
SEM_APROVACAO = "o pacote ainda não foi aprovado por você"      # texto do ensaio; se mudar lá, aqui nada é aprovado


def _ler_pacote(folder: Path) -> dict:
    data = json.loads((folder / "pacote.json").read_text(encoding="utf-8"))
    if not isinstance(data, dict) or data.get("schema") != PACOTE:
        raise ValueError("pacote.json de outro modelo")
    if missing := [k for k in CAMPOS if k not in data]:
        raise ValueError("pacote.json fora do contrato; falta: " + ", ".join(missing))
    return data


def _gravar_pacote(folder: Path, data: dict) -> None:
    (folder / "pacote.json").write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")


def _da_regua(rows: list[dict] | None) -> str | None:
    """Arquivo da capa que a régua escolheu, ou nada."""
    best = recomendar(rows or [])
    return next((r["horizontal"]["arquivo"] for r in rows or [] if r["capa"] == best), None)


def _corpo_ok(out: Path, rows: list[dict] | None, name: str | None) -> bool:
    """A régua conferiu esta mesma imagem e achou o corpo inteiro. Sem bicho reconhecido ou imagem trocada, alguém precisa olhar."""
    row = next((r for r in rows or [] if r["horizontal"]["arquivo"] == name), None)
    return bool(row and (row.get("corpo") or {}).get("situacao") == "OK" and (out / name).is_file()
                and row["horizontal"].get("sha256") == sha256_file(out / name))


def _tem_escolha(out: Path, pack: dict) -> bool:
    """O que o Founder já respondeu ou trocou. O que a régua escolheu sozinha não conta."""
    issues = pack.get("pendencias") or []
    path = out / "capas.json"
    ruled = _da_regua(json.loads(path.read_text(encoding="utf-8"))["capas"]) if path.is_file() else None
    return (pack.get("infantil") is not None or pack.get("aprovado_em") is not None
            or pack.get("titulo_escolhido") not in (None, *pack["titulos"][:1]) or pack.get("capa_escolhida") not in (None, ruled)
            or (pack.get("horario_sugerido") is not None and ACEITAR_HORARIO not in issues)
            or (pack.get("aviso_ia") is not None and CONFIRMAR_AVISO not in issues))


def trocar_capas(out: Path, rows: list[dict] | None) -> None:
    """As capas mudaram: cai a aprovação, a régua põe a próxima e ela volta a ser conferida. Sem pacote na pasta, nada a fazer."""
    if not (out / "pacote.json").is_file():
        return
    pack = _ler_pacote(out)
    left = [i for i in pack["pendencias"] if i != CONFERIR_CAPA and not i.startswith(SEM_CAPA)]
    names = [r["horizontal"]["arquivo"] for r in rows or [] if not r["vetada"]]
    # capa vetada que não era a escolhida: a escolha fica, só a aprovação cai
    keep = pack["capa_escolhida"] if pack["capa_escolhida"] in names and rows is not None else None
    chosen = keep or _da_regua(rows)
    checked = (keep is not None and CONFERIR_CAPA not in pack["pendencias"]) or _corpo_ok(out, rows, chosen)
    if not checked:
        left.append(CONFERIR_CAPA if names else f"{SEM_CAPA}: " + ("todas foram barradas ou vetadas" if rows else "as capas estão sendo refeitas"))
    pack |= {"capas": names, "capa_escolhida": chosen, "pendencias": left, "aprovado_em": None}
    _gravar_pacote(out, pack)
    (out / APROVACAO).unlink(missing_ok=True)


def escolher(folder: Path, titulo: int | None = None, capa: int | None = None, infantil: bool | None = None,
             aviso_ia: bool | None = None, horario: str | None = None, capa_conferida: bool = False) -> list[str]:
    """Grava só o que o Founder disse. Qualquer mudança derruba a aprovação. Devolve os avisos."""
    pack = _ler_pacote(folder)
    before, issues = json.dumps(pack), list(pack["pendencias"])
    if all(v is None for v in (titulo, capa, infantil, aviso_ia, horario)) and not capa_conferida:
        raise ValueError("diga pelo menos uma escolha")
    if titulo is not None:
        if not 1 <= titulo <= len(pack["titulos"]):
            raise ValueError(f"não existe título {titulo}; há {len(pack['titulos'])}")
        pack["titulo_escolhido"] = pack["titulos"][titulo - 1]
    if capa is not None:
        # pelo número escrito na página, não pela posição: com a capa 2 barrada, a lista tem só a 1 e a 3
        name = next((c for c in pack["capas"] if Path(c).stem == f"capa-{capa}"), None)
        if not name:
            raise ValueError(f"a capa {capa} não está no pacote; há: {', '.join(pack['capas']) or 'nenhuma'}")
        if not (folder / name).is_file():
            raise ValueError(f"a imagem {name} não está na pasta")
        if name != pack["capa_escolhida"]:
            path = folder / "capas.json"
            rows = json.loads(path.read_text(encoding="utf-8"))["capas"] if path.is_file() else None
            issues = [i for i in issues if i != CONFERIR_CAPA] + ([] if _corpo_ok(folder, rows, name) else [CONFERIR_CAPA])
        pack["capa_escolhida"] = name
    if capa_conferida:
        if not pack["capa_escolhida"]:
            raise ValueError("escolha a capa antes de dizer que ela foi conferida")
        issues = [i for i in issues if i != CONFERIR_CAPA]
    if infantil is not None:
        pack["infantil"] = infantil
    if aviso_ia is not None:
        pack["aviso_ia"] = aviso_ia
        issues = [i for i in issues if i != CONFIRMAR_AVISO]
    if horario is not None:
        value = pack["horario_sugerido"] if horario == "aceito" else horario
        if not value:
            raise ValueError("não há horário sugerido para aceitar; informe a data com fuso")
        try:
            publish.normalize_publish_at(value)
        except StageResult as error:
            raise ValueError(f"horário inválido, sem fuso ou no passado: {value}") from error
        pack["horario_sugerido"] = value
        issues = [i for i in issues if i != ACEITAR_HORARIO and not i.startswith(SEM_HORARIO)]
    pack["pendencias"] = issues
    notes = []
    if json.dumps(pack) != before:
        if pack["aprovado_em"]:
            notes.append("a aprovação anterior caiu, porque uma escolha mudou")
        pack["aprovado_em"] = None
        _gravar_pacote(folder, pack)
        (folder / APROVACAO).unlink(missing_ok=True)
    return notes


def _capa(folder: Path, pack: dict) -> str | None:
    """Código da imagem escolhida. O contrato aceita o nome ou o número da opção."""
    name = publish._escolha(pack["capa_escolhida"], publish._lista(pack["capas"]))
    return sha256_file(folder / name) if name and (folder / name).is_file() else None


def codigo(folder: Path) -> str:
    """Impressão digital do que o Founder vê: escolhas, textos, imagem da capa, vídeo, legenda e licenças."""
    pack = {k: v for k, v in _ler_pacote(folder).items() if k != "aprovado_em"}
    files = {"capa": _capa(folder, pack)}
    for name in ("video.mp4", "legendas.srt", "dossie.json"):
        files[name] = sha256_file(folder / name) if (folder / name).is_file() else None
    return hashlib.sha256(json.dumps([pack, files], ensure_ascii=False, sort_keys=True).encode()).hexdigest()


def conferir(folder: Path, registro: Path | None = None) -> dict:
    """O ensaio do MVP13 mais a situação da aprovação. Aprovação de outro conteúdo cai aqui."""
    pack, code, fell = _ler_pacote(folder), codigo(folder), None
    if pack["aprovado_em"]:
        seen = {}
        try:
            seen = json.loads((folder / APROVACAO).read_text(encoding="utf-8"))
            valid = seen["codigo"] == code and seen["aprovado_em"] == pack["aprovado_em"]
        except (OSError, ValueError, KeyError, TypeError):
            valid = False
        if not valid:
            fell = "a aprovação caiu: algo mudou depois do seu APROVO, ou ela não foi registrada por este comando"
            pack["aprovado_em"] = None
            if CONFERIR_CAPA not in pack["pendencias"] and not (isinstance(seen, dict) and seen.get("capa") == _capa(folder, pack)):
                pack["pendencias"] = [*pack["pendencias"], CONFERIR_CAPA]      # a imagem é outra: precisa ser olhada de novo
            _gravar_pacote(folder, pack)
            code = codigo(folder)
            (folder / APROVACAO).unlink(missing_ok=True)
    plan = publish.ensaiar(folder, registro)
    record = set(publish.NA_FICHA.values())      # canal, nota e gancho são da ficha: impedem o envio, não o pacote
    stops = [f for f in [plan["recusa"], *plan["faltas"]] if f and f != SEM_APROVACAO and f not in record]
    return {"plano": plan, "codigo": code[:12], "impede": stops, "da_ficha": [f for f in plan["faltas"] if f in record],
            "aprovado": SEM_APROVACAO not in plan["faltas"], "caiu": fell}


def aprovar(folder: Path, visto: str, registro: Path | None = None) -> dict:
    """Registra o APROVO do Founder. `visto` é o código da página que ele leu; se algo mudou desde então, não vale."""
    now = conferir(folder, registro)
    if now["impede"]:
        raise ValueError("não dá para aprovar ainda:\n" + "\n".join("- " + f for f in now["impede"]))
    if visto != now["codigo"]:
        raise ValueError("o pacote mudou depois da página que você viu. Rode conferir, leia a página nova e aprove de novo")
    if not now["aprovado"]:
        when = datetime.now(BRASILIA).isoformat(timespec="seconds")
        (folder / APROVACAO).write_text(json.dumps({"aprovado_em": when, "codigo": codigo(folder),
                                                       "capa": _capa(folder, _ler_pacote(folder))}, indent=1), encoding="utf-8")
        _gravar_pacote(folder, _ler_pacote(folder) | {"aprovado_em": when})
    return conferir(folder, registro)
