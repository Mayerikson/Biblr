"""MVP12: pacote de postagem a partir da pasta do vídeo. Por enquanto só as capas (tarefa 1).

Lê o que os motores já entregam (video.mp4, legendas.srt e dossie.json, ou quadros.zip e roteiro.md do Estúdio)
e um arquivo de ideias. Não prevê clique: barra letra pequena, promessa sem prova, imagem sem licença e capa repetida.
"""
from __future__ import annotations

import io
import json
import re
import subprocess
import zipfile
from pathlib import Path

from . import thumbnail
from .state import sha256_file

SCHEMA = "biblr.capas.v1"
TIPOS = ("acao", "foco", "explicacao")
MAX_PALAVRAS = 5
MIN_CONTRASTE = 4.5
CELULAR = (168, 94)          # capa pequena, na lista de sugeridos
MIN_LETRA_CELULAR = 11       # altura da letra, em pixels, na capa pequena
# O modelo padrão do rembg (BRIA) não permite uso comercial; este é MIT. Nunca deixar em branco.
MODELO_RECORTE = "birefnet-general-lite"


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
            self.fala = " ".join(p["fala"] for p in self.dossie["roteiro"]["trechos"])
            self.fps, self.duracao = _medir(self.video)
            self.limpos = instantes_limpos((folder / "legendas.srt").read_text(encoding="utf-8"), self.fps, self.duracao)
        elif (folder / "quadros.zip").is_file() and (folder / "roteiro.md").is_file():
            self.fala = (folder / "roteiro.md").read_text(encoding="utf-8")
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


def recortar(image):
    """Separa o assunto do fundo com modelo local e livre para uso comercial."""
    try:
        from rembg import new_session, remove
    except ImportError as exc:
        raise RuntimeError('falta o recorte: pip install "rembg[cpu]"') from exc
    cut = remove(image, session=new_session(MODELO_RECORTE)).convert("RGBA")
    return aparar(cut)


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
    if errors:
        raise ValueError("; ".join(errors))


def _compor(ideia: dict, image, size, cut):
    if ideia["tipo"] == "acao":
        return thumbnail.cover_action(image, cut, ideia["texto"], size)
    if ideia["tipo"] == "foco":
        return thumbnail.cover_focus(image, tuple(ideia["alvo"]), ideia["texto"], size)
    return thumbnail.cover_steps(cut, ideia["texto"], size, tuple(ideia.get("giros", (180, -65, 0))))


def capas(folder: Path, ideias: list[dict], out: Path, recorte=recortar) -> dict:
    """Grava capa-1 a capa-3, deitadas e em pé, a folha de celular e o capas.json com as medidas."""
    pasta = Pasta(folder)
    conferir_ideias(ideias, pasta.fala)
    out.mkdir(parents=True, exist_ok=True)
    rows, prints, cuts = [], [], {}
    for number, ideia in enumerate(ideias, 1):
        image, credit = pasta.cena(ideia)
        cut = None
        if ideia["tipo"] != "foco":
            key = ideia["quadro"]
            cut = cuts[key] = cuts.get(key) or recorte(image)
        row = {"capa": number, "tipo": ideia["tipo"], "texto": ideia["texto"], "prova": ideia["prova"],
               "quadro": ideia["quadro"], "credito": credit, "avisos": []}
        for name, size in (("", thumbnail.HORIZONTAL), ("-vertical", thumbnail.VERTICAL)):
            picture, facts = _compor(ideia, image, size, cut)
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
    folha(out).save(out / "folha-celular.png")
    data = {"schema": SCHEMA, "video_sha256": sha256_file(pasta.video), "capas": rows, "capa_escolhida": None,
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
