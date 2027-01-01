"""MVP12, tarefa 5: da pasta do vídeo pronto à pasta POSTAR, sem IA e sem rede.

Lê um arquivo único (video.json, `biblr.video.v1`), o vídeo, a legenda e as três artes sem letra. Monta capas, textos, ficha, dossiê
e pacote. O que o código não confere vira pendência do pacote.json: enquanto ela existir, `pacote.aprovar` recusa.
Guia do arquivo: docs/produto/PREENCHER-VIDEO.md
"""
from __future__ import annotations

import json
import re
import shutil
import subprocess
import unicodedata
from datetime import date, datetime, timezone
from pathlib import Path

from . import ficha, pacote, publish, resultados, thumbnail
from .packaging import exageros, tem_trecho
from .state import sha256_file

ARQUIVO, MODELO = "video.json", "biblr.video.v1"
NOTA_MINIMA = 4
MAX_PALAVRAS = 3             # decisão do Founder em 01/01/2027 para a Turma do Polvo; a régua geral continua em 5
AVISO_AOS_PAIS = ("Aviso aos pais: a voz e os desenhos deste vídeo foram feitos com inteligência artificial. A voz é artificial, não é de uma "
                  "criança de verdade. Os fatos foram conferidos nas fontes abaixo.")
# O que só o Founder responde. Cada texto fica no pacote.json até a resposta.
NOTA, OLHOS, BRACOS, FATOS = ("nota do vídeo: falta a sua resposta", "olhos: falta você conferir as imagens ampliadas",
                              "oito braços: falta você conferir as imagens ampliadas", "fatos: falta você conferir se as fontes dizem isso")
PERGUNTAS = (NOTA, OLHOS, BRACOS, FATOS, pacote.CONFERIR_CAPA, pacote.ACEITAR_HORARIO)
LUGARES = {"esquerda": {"area": (26, 60, 662, 640), "faixa": 640}, "alto": {"area": (30, 22, 735, 272), "faixa": 212}}

# campo, tipo, o que é (em português simples: é o que aparece quando falta)
CAMPOS = (
    ("canal", "texto", "o nome do canal no YouTube"),
    ("numero", "numero", "o número do vídeo no canal"),
    ("tema", "texto", "o tema do vídeo"),
    ("idioma", "texto", "o idioma, como pt-BR"),
    ("metodo", "texto", "como o vídeo foi feito"),
    ("estilo_visual", "texto", "o estilo das imagens, em uma frase"),
    ("gancho", "texto", "a frase que abre o vídeo"),
    ("tipo_de_gancho", "texto", "o tipo do gancho, como pergunta"),
    ("mudanca_testada", "opcional", "o que este vídeo testa de novo"),
    ("horario", "horario", "dia e hora sugeridos, como 2027-01-05T10:00:00-03:00"),
    ("arquivos.video", "texto", "o nome do arquivo do vídeo final"),
    ("arquivos.legenda", "texto", "o nome do arquivo .srt da legenda"),
    ("personagem.nome", "texto", "o nome do personagem"),
    ("personagem.cor", "cor", "a cor do corpo do personagem, como #8A4FD0"),
    ("titulos", "lista", "três títulos: o primeiro é o escolhido, os outros são reservas"),
    ("cenas[].fala", "texto", "a fala da cena, igual à legenda"),
    ("cenas[].descricao", "texto", "o que aparece na cena"),
    ("cenas[].inicio", "numero", "o segundo em que a cena começa"),
    ("cenas[].fim", "numero", "o segundo em que a cena termina"),
    ("fatos[].afirmacao", "texto", "o fato que o vídeo ensina"),
    ("fatos[].falas", "lista", "os números das falas que dizem esse fato"),
    ("fatos[].fontes[].nome", "texto", "o nome da fonte, como vai aparecer na descrição"),
    ("fatos[].fontes[].endereco", "texto", "o endereço da fonte, começando com https://"),
    ("fontes_lidas_em", "data", "o dia em que as fontes foram abertas e lidas, como 2027-01-05"),
    ("capas[].arte", "texto", "o nome da imagem sem letra"),
    ("capas[].frase", "texto", "a frase da capa, com até 3 palavras"),
    ("capas[].prova", "texto", "o trecho da fala que sustenta a frase da capa"),
    ("capas[].lugar", "texto", "onde fica a letra: esquerda ou alto"),
    ("capas[].motivo", "texto", "por que esta capa funciona"),
    ("capas[].empurrar", "opcional", "quantos pontos empurrar a imagem para a direita, para caber a letra"),
    ("descricao.texto", "lista", "os parágrafos da descrição"),
    ("descricao.pergunta", "texto", "a pergunta para conversar em família"),
    ("palavras_chave", "lista", "as palavras-chave"),
    ("hashtags", "lista", "as hashtags, começando com #"),
    ("creditos.voz.nome", "texto", "o nome da voz"),
    ("creditos.voz.credito", "texto", "a linha de crédito da voz"),
    ("creditos.voz.licenca", "texto", "a licença de uso da voz"),
    ("creditos.voz.observacao", "opcional", "ressalva ou endereço dos termos, se houver"),
    ("creditos.desenhos.credito", "texto", "a linha de crédito dos desenhos"),
    ("creditos.desenhos.autor", "texto", "quem é o autor dos desenhos"),
    ("creditos.desenhos.licenca", "texto", "a licença dos desenhos"),
    ("creditos.desenhos.ferramenta", "texto", "a ferramenta usada nos desenhos"),
    ("creditos.desenhos.observacao", "opcional", "ressalva ou endereço dos termos, se houver"),
    ("creditos.som.credito", "texto", "a linha de crédito do som ou da música"),
    ("creditos.som.licenca", "texto", "a licença do som ou da música"),
    ("creditos.som.observacao", "opcional", "ressalva ou endereço dos termos, se houver"),
)


class Parou(ValueError):
    """Algo que alguém precisa resolver. `itens` já vem em português simples."""

    def __init__(self, itens: list[str]):
        self.itens = itens
        super().__init__("\n".join("- " + i for i in itens))


# --- O arquivo único ---------------------------------------------------------------------------------------------------

def _vazio(value: object) -> bool:
    return value is None or value == [] or (isinstance(value, str) and not value.strip())


def _certo(value: object, kind: str) -> bool:
    try:
        if kind == "numero":
            return isinstance(value, (int, float)) and not isinstance(value, bool) and value >= 0
        if kind == "lista":
            return isinstance(value, list) and all(isinstance(v, (str, int)) and not _vazio(v) for v in value)
        if kind == "cor":
            return bool(re.fullmatch(r"#[0-9a-fA-F]{6}", value))
        if kind == "data":
            return bool(date.fromisoformat(value))
        if kind == "horario":
            return datetime.fromisoformat(value).utcoffset() is not None
        return isinstance(value, str)
    except (TypeError, ValueError):
        return False


def _campo(data: object, parts: list[str], where: str, kind: str, meaning: str, out: list[str]) -> None:
    head, rest = parts[0], parts[1:]
    name = head.removesuffix("[]")
    value = data.get(name) if isinstance(data, dict) else None
    path = f"{where}{name}"
    if head.endswith("[]"):
        if not isinstance(value, list) or not value:
            out.append(f'Falta "{path}": a lista está vazia.')
        else:
            for n, item in enumerate(value, 1):
                _campo(item, rest, f"{path}, item {n}, ", kind, meaning, out)
    elif rest:
        _campo(value, rest, f"{path}, ", kind, meaning, out)
    elif kind == "opcional":
        return
    elif _vazio(value):
        out.append(f'Falta "{path}": {meaning}.')
    elif not _certo(value, kind):
        out.append(f'"{path}" não está no formato certo. Precisa ser {meaning}.')


def _desconhecidos(data: object, prefix: str, known: set[str], where: str = "") -> list[str]:
    """Nome escrito errado não some calado. O que começa com _ é ajuda do modelo."""
    if isinstance(data, list):
        return [e for n, item in enumerate(data, 1) for e in _desconhecidos(item, prefix + "[]", known, f"{where}, item {n}")]
    if not isinstance(data, dict):
        return []
    out = []
    for key, value in data.items():
        path = f"{prefix}.{key}" if prefix else key
        if key.startswith("_"):
            continue
        if not any(k == path or k.startswith((path + ".", path + "[")) for k in known):
            out.append(f'Não conheço o campo "{(where + ", " if where else "") + key}". O nome pode estar escrito errado.')
        else:
            out += _desconhecidos(value, path, known, f"{where}, {key}" if where else key)
    return out


def ler(folder: Path) -> dict:
    """O arquivo único, completo. Se algo falta, diz tudo de uma vez."""
    path = folder / ARQUIVO
    if not path.is_file():
        raise Parou([f'Não achei o arquivo "{ARQUIVO}" na pasta do vídeo. Peça esse arquivo à conversa que escreveu o roteiro.'])
    try:
        data = json.loads(path.read_text(encoding="utf-8-sig"))
    except json.JSONDecodeError as error:
        raise Parou([f'O arquivo "{ARQUIVO}" está com a escrita quebrada perto da linha {error.lineno}. Costuma ser vírgula ou aspas.']) from error
    except UnicodeDecodeError as error:
        raise Parou([f'O arquivo "{ARQUIVO}" não está salvo em UTF-8.']) from error
    if not isinstance(data, dict) or data.get("schema") != MODELO:
        raise Parou([f'O arquivo "{ARQUIVO}" não segue o modelo {MODELO}.'])
    errors: list[str] = []
    for name, kind, meaning in CAMPOS:
        _campo(data, name.split("."), "", kind, meaning, errors)
    errors += _desconhecidos(data, "", {"schema", *(c[0] for c in CAMPOS)})
    if errors:
        raise Parou(list(dict.fromkeys(errors)))
    return data


def _dentro(folder: Path, name: str) -> Path | None:
    """O arquivo pedido, só se estiver dentro da pasta do vídeo."""
    path = (folder / name).resolve()
    return path if path.is_relative_to(folder.resolve()) and path.is_file() else None


def _blocos(srt: str) -> list[tuple[float, float, str]]:
    found = re.findall(r"(\d+:\d\d:\d\d[,.]\d+) --> (\d+:\d\d:\d\d[,.]\d+)[^\n]*\n(.*?)(?:\n\s*\n|\Z)", srt.replace("\r\n", "\n"), re.S)
    return [(pacote._segundos(a), pacote._segundos(b), " ".join(t.split())) for a, b, t in found]


def conferir_dados(folder: Path, data: dict) -> dict:
    """O que os campos dizem contra os arquivos de verdade. Devolve os caminhos e o que foi medido."""
    from PIL import Image

    errors: list[str] = []
    paths = {k: _dentro(folder, data["arquivos"][k]) for k in ("video", "legenda")}
    for kind, path in paths.items():
        if not path:
            errors.append(f'Não achei na pasta o arquivo "{data["arquivos"][kind]}", pedido em "arquivos, {kind}".')
    lines = [c["fala"] for c in data["cenas"]]
    spoken = " ".join(" ".join(lines).split())
    measured = ficha.medir(paths["video"]) if paths["video"] else None

    if paths["legenda"]:
        try:
            cues = _blocos(paths["legenda"].read_text(encoding="utf-8-sig"))
        except UnicodeDecodeError:
            cues = []
        if not cues:
            errors.append("A legenda está vazia ou não é um arquivo .srt em UTF-8.")
        else:
            a, b = spoken.split(), " ".join(c[2] for c in cues).split()
            if a != b:
                n = next((i for i, (x, y) in enumerate(zip(a, b)) if x != y), min(len(a), len(b)))
                errors.append(f'A legenda e as falas são diferentes perto de: fala "{" ".join(a[max(0, n - 2):n + 3])}", '
                              f'legenda "{" ".join(b[max(0, n - 2):n + 3])}".')
            if any(s >= e for s, e, _ in cues) or any(x[1] > y[0] + .001 for x, y in zip(cues, cues[1:])):
                errors.append("Os tempos da legenda estão fora de ordem.")
            if measured and cues[-1][1] > measured["duracao_s"] + .1:
                errors.append("A legenda termina depois do fim do vídeo. Pode ser de outra versão.")
    last = 0.0
    for n, scene in enumerate(data["cenas"], 1):
        if scene["fim"] <= scene["inicio"] or scene["inicio"] < last - .05:
            errors.append(f"Os tempos da cena {n} estão fora de ordem.")
        last = scene["fim"]
    if measured and last > measured["duracao_s"] + .1:
        errors.append("A última cena termina depois do fim do vídeo.")

    if len(data["titulos"]) < 3 or len(set(data["titulos"])) != len(data["titulos"]):
        errors.append('Em "titulos", preciso de três títulos diferentes: o escolhido e dois reservas.')
    for title in data["titulos"]:
        if len(str(title)) > publish.MAX_TITULO:
            errors.append(f'O título "{title}" passa de {publish.MAX_TITULO} letras.')
        errors += [f'O título "{title}" tem um problema: {p}.' for p in exageros(str(title), spoken)]
    if not tem_trecho(data["gancho"], lines[0]):
        errors.append("O gancho não está na primeira fala.")

    for n, fact in enumerate(data["fatos"], 1):
        if any(not isinstance(f, int) or not 1 <= f <= len(lines) for f in fact["falas"]):
            errors.append(f"O fato {n} cita uma fala que não existe. As falas vão de 1 a {len(lines)}.")
        for source in fact["fontes"]:
            if not re.fullmatch(r"https://[^\s<>]+\.[^\s<>]+", source["endereco"]):
                errors.append(f"No fato {n}, o endereço da fonte precisa começar com https://.")

    if len(data["capas"]) != 3:
        errors.append(f'Preciso de três capas; há {len(data["capas"])}.')
    for key, label in (("arte", "a mesma arte"), ("frase", "a mesma frase")):
        if len({str(c[key]).casefold() for c in data["capas"]}) != len(data["capas"]):
            errors.append(f"Duas capas usam {label}.")
    for n, cover in enumerate(data["capas"], 1):
        if cover["lugar"] not in LUGARES:
            errors.append(f'Na capa {n}, "lugar" precisa ser esquerda ou alto.')
        if len(cover["frase"].split()) > MAX_PALAVRAS:
            errors.append(f"A frase da capa {n} passa de {MAX_PALAVRAS} palavras.")
        if not tem_trecho(cover["prova"], spoken):
            errors.append(f"A prova da capa {n} não é um trecho das falas.")
        errors += [f"A frase da capa {n} tem um problema: {p}." for p in exageros(cover["frase"], spoken)]
        push = cover.get("empurrar") or 0
        if not isinstance(push, int) or not 0 <= push <= 600:
            errors.append(f'Na capa {n}, "empurrar" precisa ser um número inteiro de 0 a 600.')
        art = _dentro(folder, cover["arte"])
        if not art:
            errors.append(f'Não achei na pasta a arte "{cover["arte"]}", da capa {n}.')
            continue
        try:
            with Image.open(art) as image:
                image.load()
                w, h = image.size
            if w < 1280 or abs(w / h - 16 / 9) > .02:
                errors.append(f"A arte da capa {n} tem {w} por {h}. Precisa ser deitada, 16 por 9, com pelo menos 1280 de largura.")
        except (OSError, ValueError):
            errors.append(f"Não consegui abrir a arte da capa {n}.")
    errors += [f'A hashtag "{t}" precisa começar com # e não ter espaço.' for t in data["hashtags"] if not re.fullmatch(r"#\w+", str(t))]
    if errors:
        raise Parou(errors)
    return {**paths, "medido": measured, "fala": spoken}


# --- Capas -------------------------------------------------------------------------------------------------------------

def _empurrar(image, push: int, band: int):
    """Move a imagem para a direita e estica a faixa da esquerda, que costuma ser céu, para abrir lugar para a letra."""
    from PIL import Image

    if not push:
        return image
    out = Image.new("RGB", image.size)
    out.paste(image, (push, 0))
    out.paste(image.crop((0, 0, band, image.height)).resize((band + push, image.height), Image.Resampling.LANCZOS), (0, 0))
    return out


def _escurecer(picture, place: str):
    from PIL import Image

    if place == "esquerda":
        return thumbnail._fade(picture, "esquerda", .5)
    ramp = Image.new("L", (picture.width, 1))      # só atrás da letra, sem escurecer o lado direito
    ramp.putdata([255 if x < 330 else max(0, round(255 * (1 - (x - 330) / 390))) for x in range(picture.width)])
    return Image.composite(thumbnail._fade(picture, "cima", .5), picture, ramp.resize(picture.size))


# O que a régua do MVP12 pede e o código não mede. Vai para a página como "conferir": o Founder olha e só veta.
CONFERIR = ("A capa deixa curiosidade, sem entregar a resposta?", "Ela completa o título, em vez de repetir a mesma ideia?",
            "Uma criança de 6 a 9 anos entende só de olhar?", "A cena está bonita e equilibrada?", "Ela é diferente do que os outros canais fazem?")
ESPACO = 10      # pontos do espaço livre, somados aos 50 que a régua já mede


def espaco_livre(picture, box: list[int], body) -> dict:
    """Quanto o lugar da letra está livre: sem personagem embaixo (5 pontos) e com fundo calmo (5). `picture` ainda sem letra."""
    from PIL import ImageFilter, ImageStat

    small = tuple(round(v * LARGURA / picture.width) for v in box)
    covered = _conta(body, small) / max(1, (small[2] - small[0]) * (small[3] - small[1]))
    noise = ImageStat.Stat(picture.crop(tuple(box)).convert("L").filter(ImageFilter.FIND_EDGES)).mean[0]
    return {"maximo": ESPACO, "medido": round(5 * (1 - pacote._faixa(covered, 0, .2)) + 5 * (1 - pacote._faixa(noise, 2, 20)), 1),
            "personagem_sob_a_letra_pct": round(100 * covered, 1), "agitacao_do_fundo": round(noise, 1)}


def fazer_capas(folder: Path, data: dict, out: Path, sha: str) -> list[dict]:
    """Três capas, na ordem do que o código mede. A ordem de quem fez o vídeo só desempata."""
    from PIL import Image

    rows, pictures, prints = [], [], []
    for n, cover in enumerate(data["capas"], 1):
        place = LUGARES[cover["lugar"]]
        image = Image.open(_dentro(folder, cover["arte"])).convert("RGB")
        image = image if image.size == (1920, 1080) else image.resize((1920, 1080), Image.Resampling.LANCZOS)
        image = _empurrar(image, cover.get("empurrar") or 0, place["faixa"])
        picture = _escurecer(thumbnail._vivid(image).resize(thumbnail.HORIZONTAL, Image.Resampling.LANCZOS), cover["lugar"])
        clean = picture.copy()
        try:
            facts = thumbnail.lettering(picture, cover["frase"], place["area"])
        except ValueError as error:
            raise Parou([f"A frase da capa {n} não cabe no lugar da letra. Use palavras menores."]) from error
        body = mascaras(image, data["personagem"]["cor"], 7, 95)[0]
        facts["assunto_pct"] = round(100 * max((b[0] for b in _manchas(body)), default=0) / (LARGURA * ALTURA), 1)
        facts["letra_no_celular_px"] = round(facts["letra_px"] * .7 * pacote.CELULAR[0] / 1280, 1)
        room, notes = espaco_livre(clean, facts["caixa"], body), []
        if facts["contraste"] < pacote.MIN_CONTRASTE:
            notes.append("a letra contrasta pouco com o fundo")
        if facts["letra_no_celular_px"] < pacote.MIN_LETRA_CELULAR:
            notes.append("a letra fica pequena no celular")
        if room["personagem_sob_a_letra_pct"] > 5:
            notes.append("a letra passa por cima do personagem")
        prints.append(thumbnail.fingerprint(picture))
        pictures.append((image, picture))
        rows.append({"preferencia": n, "tipo": "arte", "texto": cover["frase"], "prova": cover["prova"], "motivo": cover["motivo"],
                     "arte": cover["arte"], "credito": data["creditos"]["desenhos"]["licenca"], "avisos": notes, "vetada": False,
                     "espaco_livre": room, "horizontal": facts})
    for i, row in enumerate(rows):
        gap = min((prints[i] ^ other).bit_count() for k, other in enumerate(prints) if k != i)
        row["pontos"] = pacote.pontuar(row["horizontal"], row["texto"], data["titulos"][0], gap, None)
        row["medido_total"] = round(row["pontos"]["medido"] + row["espaco_livre"]["medido"], 1)
    rows.sort(key=lambda r: (bool(r["avisos"]), -r["medido_total"], r["preferencia"]))      # com aviso vai para o fim
    for n, row in enumerate(rows, 1):
        image, picture = pictures[row["preferencia"] - 1]
        image.save(out / f"original-{n}.jpg", quality=92)
        path = out / f"capa-{n}.jpg"
        picture.save(path, quality=93, subsampling=0)
        row |= {"capa": n, "ordem": n, "original": f"original-{n}.jpg", "horizontal": {"arquivo": path.name, "sha256": sha256_file(path), **row["horizontal"]}}
    (out / "capas.json").write_text(json.dumps({
        "schema": pacote.SCHEMA, "video_sha256": sha, "titulo": data["titulos"][0], "capas": rows, "capa_recomendada": pacote.recomendar(rows),
        "ordem": "pelo que o código mede; a preferência de quem fez o vídeo só desempata", "conferir": CONFERIR,
        "aviso": "pontos não preveem clique", "fonte": "Montserrat, OFL", "ctr": "NOT_ASSESSED"},
        ensure_ascii=False, indent=1), encoding="utf-8")
    return rows


# --- Olhos e braços: achar onde ampliar, sem IA. Quem julga é o Founder ------------------------------------------------

LARGURA, ALTURA = 640, 360


def _faixa(channel, low: int, high: int):
    return channel.point([255 if low <= v <= high else 0 for v in range(256)])


def mascaras(image, color: str, before: int = 14, darkest: int = 60):
    """Onde está a cor do corpo, o claro e o escuro, em tamanho pequeno."""
    from PIL import Image, ImageChops, ImageColor

    hue, sat, val = image.resize((LARGURA, ALTURA), Image.Resampling.BILINEAR).convert("HSV").split()
    center = Image.new("RGB", (1, 1), ImageColor.getrgb(color)).convert("HSV").getpixel((0, 0))[0]
    near = hue.point([255 if (v - center + before) % 256 <= before + 22 else 0 for v in range(256)])      # a cor dá a volta no 255
    body = ImageChops.darker(ImageChops.darker(near, _faixa(sat, 70, 255)), _faixa(val, darkest, 255))
    return body, ImageChops.darker(_faixa(sat, 0, 75), _faixa(val, 125, 255)), _faixa(val, 0, 70)


def _manchas(mask) -> list[tuple[int, int, int, int, int]]:
    """(tamanho, caixa) de cada pedaço ligado."""
    w, h = mask.size
    left, out = bytearray(mask.tobytes()), []
    start = left.find(255)
    while start >= 0:
        left[start] = 0
        stack, size, x0, y0, x1, y1 = [start], 0, w, h, 0, 0
        while stack:
            at = stack.pop()
            y, x = divmod(at, w)
            size, x0, y0, x1, y1 = size + 1, min(x0, x), min(y0, y), max(x1, x), max(y1, y)
            for near, ok in ((at - 1, x > 0), (at + 1, x < w - 1), (at - w, y > 0), (at + w, y < h - 1)):
                if ok and left[near]:
                    left[near] = 0
                    stack.append(near)
        out.append((size, x0, y0, x1 + 1, y1 + 1))
        start = left.find(255, start)
    return out


def _conta(mask, box) -> int:
    return mask.crop(box).histogram()[255]


def olhar(image, color: str) -> dict:
    """Caixa dos olhos, para onde olham e caixa do corpo. O que não achou fica nulo."""
    from PIL import ImageChops

    body, light, dark = mascaras(image, color)
    eyes = []
    for size, x0, y0, x1, y1 in _manchas(ImageChops.lighter(light, dark)):
        w, h = x1 - x0, y1 - y0
        if min(w, h) < 9 or not .45 < w / h < 2.1 or size < .55 * w * h:
            continue
        box, pad = (x0, y0, x1, y1), max(3, round(.22 * max(w, h)))
        if _conta(light, box) < .25 * w * h or _conta(dark, box) < .06 * w * h:
            continue
        big = (max(0, x0 - pad), max(0, y0 - pad), min(LARGURA, x1 + pad), min(ALTURA, y1 + pad))
        ring = (big[2] - big[0]) * (big[3] - big[1]) - w * h
        if ring <= 0 or _conta(body, big) - _conta(body, box) < .5 * ring:      # olho fica cercado pela cor do corpo
            continue
        pupil = [divmod(i, w) for i, v in enumerate(dark.crop(box).tobytes()) if v]
        eyes.append((box, sum(x for _, x in pupil) / len(pupil) / w - .5, sum(y for y, _ in pupil) / len(pupil) / h - .5))
    eyes = sorted(eyes, key=lambda e: -(e[0][2] - e[0][0]) * (e[0][3] - e[0][1]))[:2]
    # cor mais justa, para o céu não colar no corpo; mancha baixa demais costuma ser a marca do canal no canto
    blob = max((b for b in _manchas(mascaras(image, color, 7, 95)[0]) if b[0] > 150 and b[4] - b[2] > .15 * ALTURA), default=None)
    return {"olhos": _juntar([e[0] for e in eyes], .25) if eyes else None, "quantos": len(eyes),
            "olhar": (sum(e[1] for e in eyes) / len(eyes), sum(e[2] for e in eyes) / len(eyes)) if eyes else None,
            "corpo": _juntar([blob[1:]], .12) if blob else None,
            "inteiro": bool(blob and blob[1] > 0 and blob[2] > 0 and blob[3] < LARGURA and blob[4] < ALTURA)}


def _juntar(boxes: list[tuple], extra: float) -> tuple[float, float, float, float]:
    """Uma caixa com folga, em fração da imagem."""
    x0, y0, x1, y1 = (min(b[0] for b in boxes), min(b[1] for b in boxes), max(b[2] for b in boxes), max(b[3] for b in boxes))
    pad = extra * max(x1 - x0, y1 - y0)
    return max(0, x0 - pad) / LARGURA, max(0, y0 - pad) / ALTURA, min(LARGURA, x1 + pad) / LARGURA, min(ALTURA, y1 + pad) / ALTURA


def _ampliar(image, box, path: Path) -> None:
    from PIL import Image

    if box:
        image = image.crop((round(box[0] * image.width), round(box[1] * image.height), round(box[2] * image.width), round(box[3] * image.height)))
    scale = min(1100 / image.width, 800 / image.height)
    image.resize((max(1, round(image.width * scale)), max(1, round(image.height * scale))), Image.Resampling.LANCZOS).save(path, quality=88)


def imagens(video: Path, data: dict, out: Path, work: Path, fps: int = 3) -> dict:
    """Recortes ampliados, em out/imagens: olhos em cada direção e em cada cena, corpo em cada cena, e o mesmo nas três capas."""
    from PIL import Image

    color, shots = data["personagem"]["cor"], []
    frames, folder = work / "quadros", out / "imagens"
    frames.mkdir()
    folder.mkdir()
    subprocess.run(["ffmpeg", "-v", "error", "-i", str(video), "-vf", f"fps={fps}", "-q:v", "3", str(frames / "%05d.jpg")], check=True, timeout=900)
    for n, path in enumerate(sorted(frames.glob("*.jpg"))):
        second = n / fps
        scene = next((i for i, c in enumerate(data["cenas"], 1) if c["inicio"] <= second < c["fim"]), None)
        if scene:
            with Image.open(path) as image:
                shots.append({"quadro": path, "segundo": round(second, 1), "cena": scene, **olhar(image.convert("RGB"), color)})

    def area(box) -> float:
        return (box[2] - box[0]) * (box[3] - box[1]) if box else 0

    seen = [s for s in shots if s["olhos"]]
    picked: list[tuple[dict, str]] = []
    if seen:
        sides = (("olhando para cima", lambda s: -s["olhar"][1]), ("olhando para baixo", lambda s: s["olhar"][1]),
                 ("olhando para a esquerda", lambda s: -s["olhar"][0]), ("olhando para a direita", lambda s: s["olhar"][0]),
                 ("olhando para a frente", lambda s: -abs(s["olhar"][0]) - abs(s["olhar"][1])))
        both = [s for s in seen if s["quantos"] == 2] or seen
        for label, rank in sides:
            picked.append((max(both, key=rank), label))
    for number in range(1, len(data["cenas"]) + 1):
        here = [s for s in shots if s["cena"] == number]
        best = max((s for s in here if s["olhos"]), key=lambda s: (s["quantos"], area(s["olhos"])), default=None)
        if best:
            picked.append((best, "maior olho da cena"))
        elif body := max((s for s in here if s["corpo"]), key=lambda s: area(s["corpo"]), default=None):
            picked.append((body | {"olhos": body["corpo"]}, "olhos pequenos nesta cena: veja o corpo ampliado"))

    result: dict = {"olhos": [], "bracos": [], "capas": [], "sem_personagem": []}

    def keep(kind: str, image, box, label: str) -> None:
        name = f"{kind}-{len(result[kind]) + 1:02}.jpg"
        _ampliar(image, box, folder / name)
        result[kind].append({"arquivo": name, "legenda": label})

    done: dict[Path, int] = {}
    for shot, label in picked:
        if shot["quadro"] in done:
            result["olhos"][done[shot["quadro"]]]["legenda"] += f"; {label}"
            continue
        done[shot["quadro"]] = len(result["olhos"])
        with Image.open(shot["quadro"]) as image:
            keep("olhos", image.convert("RGB"), shot["olhos"], f"Cena {shot['cena']}, segundo {shot['segundo']}: {label}".replace(".", ","))
    for number in range(1, len(data["cenas"]) + 1):
        here = [s for s in shots if s["cena"] == number and s["corpo"]]
        if not here:
            result["sem_personagem"].append(number)
            continue
        best = max(here, key=lambda s: (s["inteiro"], s["quantos"], area(s["corpo"])))
        with Image.open(best["quadro"]) as image:
            keep("bracos", image.convert("RGB"), best["corpo"] if best["inteiro"] else None,
                 f"Cena {number}, segundo {best['segundo']}".replace(".", ",") + ("" if best["inteiro"] else ": o corpo não cabe inteiro na tela"))
    for n in (1, 2, 3):
        with Image.open(out / f"original-{n}.jpg") as image:
            image = image.convert("RGB")
            found = olhar(image, color)
            keep("capas", image, found["olhos"], f"Capa {n}, olhos" + ("" if found["olhos"] else ": não achei onde ampliar, veja a imagem inteira"))
            keep("capas", image, found["corpo"], f"Capa {n}, corpo")
    result["quadros"], result["com_olhos"] = len(shots), len(seen)
    return result


# --- Dossiê, ficha e pacote --------------------------------------------------------------------------------------------

def fontes(data: dict) -> list[dict]:
    return list({s["endereco"]: s for f in data["fatos"] for s in f["fontes"]}.values())


def descricao(data: dict) -> str:
    """Texto do arquivo, com o aviso aos pais e as fontes postos pelo código: não dá para esquecer."""
    credits = [data["creditos"][k]["credito"] for k in ("voz", "desenhos", "som")]
    return "\n\n".join([*data["descricao"]["texto"], f"Para conversar em família: {data['descricao']['pergunta']}", AVISO_AOS_PAIS,
                        "Fontes:\n" + "\n".join(f"- {s['nome']}: {s['endereco']}" for s in fontes(data)),
                        "Créditos:\n" + "\n".join(f"- {c}" for c in credits)])


def dossie(data: dict, sha: str) -> dict:
    voice, art, sound = (data["creditos"][k] for k in ("voz", "desenhos", "som"))
    return {"schema": "biblr.dossie-externo.v1", "video_sha256": sha, "tema": data["tema"],
            "origem": f"{data['metodo']}. Montado pelo código a partir do {ARQUIVO}, sem IA",
            "roteiro": {"titulo": data["titulos"][0], "tema": data["tema"], "gancho": data["gancho"], "jeito": data["tipo_de_gancho"],
                        "trechos": [{"fala": c["fala"]} for c in data["cenas"]]},
            "cenas": [{"cena": n, "descricao": c["descricao"], "inicio_s": c["inicio"], "fim_s": c["fim"], "origem": "gerada",
                       "situacao": "GENERATED", "licenca": art["licenca"], "autor": art["autor"]} for n, c in enumerate(data["cenas"], 1)],
            "fatos": [{"falas": f["falas"], "afirmacao": f["afirmacao"], "fontes": [s["endereco"] for s in f["fontes"]]} for f in data["fatos"]],
            "fontes_lidas_em": data["fontes_lidas_em"], "voz": {"nome": voice["nome"], "artificial": True, "licenca": voice["licenca"], "observacao": voice.get("observacao") or None},
            "som": {"credito": sound["credito"], "licenca": sound["licenca"], "observacao": sound.get("observacao") or None}, "ferramenta": {"nome": art["ferramenta"], "observacao": art.get("observacao") or None},
            "fonte_da_capa": "Montserrat, OFL"}


def montar(folder: Path, out: Path, work: Path) -> dict:
    """Tudo que não depende de resposta. `out` é uma pasta nova e vazia; a pasta do vídeo só é lida."""
    data = ler(folder)
    found = conferir_dados(folder, data)
    shutil.copyfile(found["video"], out / "video.mp4")
    shutil.copyfile(found["legenda"], out / "legendas.srt")
    sha = sha256_file(out / "video.mp4")
    (out / "dossie.json").write_text(json.dumps(dossie(data, sha), ensure_ascii=False, indent=1), encoding="utf-8")
    fazer_capas(folder, data, out, sha)
    ficha.criar(out / "video.mp4", projeto="MVP12", metodo=data["metodo"], idioma=data["idioma"], voz=data["creditos"]["voz"]["nome"],
                estilo_visual=data["estilo_visual"], canal=data["canal"], mudanca_testada=data.get("mudanca_testada"))
    pack = {"schema": publish.PACOTE, "video_sha256": sha, "idioma": data["idioma"], "plataforma": "youtube", "titulos": data["titulos"],
            "titulo_escolhido": data["titulos"][0], "capas": [f"capa-{n}.jpg" for n in (1, 2, 3)], "capa_escolhida": "capa-1.jpg",
            "descricao": descricao(data), "palavras_chave": data["palavras_chave"], "hashtags": data["hashtags"],
            "creditos": [data["creditos"][k]["credito"] for k in ("voz", "desenhos", "som")],
            # regra do canal: sempre infantil e sempre com aviso de IA. Não é pergunta
            "aviso_ia": True, "infantil": True, "horario_sugerido": data["horario"], "pendencias": list(PERGUNTAS), "aprovado_em": None}
    pacote._gravar_pacote(out, pack)
    atualizar_ficha(out)
    shutil.copyfile(folder / ARQUIVO, out / ARQUIVO)
    other = [i for i in pacote.conferir(out)["impede"] if not any(i.endswith(p) for p in PERGUNTAS) and not i.startswith("horário inválido")]
    if other:
        raise Parou([f"O ensaio recusou: {i}." for i in other])
    text = " ".join(data["descricao"]["texto"])      # "duas" e um nome como Oito não são promessa de número
    return {"dados": data, "imagens": imagens(out / "video.mp4", data, out, work),
            "avisos": [f"Descrição: {p}" for p in exageros(text, found["fala"])
                       if not p.startswith("o número") or re.search(rf"(?<!\d){p.split()[2]}(?!\d)", text)]}


# --- Respostas do Founder ----------------------------------------------------------------------------------------------

def atualizar_ficha(out: Path, **fields: str) -> None:
    """A ficha acompanha a capa e o horário que valem agora."""
    pack, record = pacote._ler_pacote(out), json.loads((out / ficha.NOME).read_text(encoding="utf-8"))
    rows = json.loads((out / "capas.json").read_text(encoding="utf-8"))["capas"]
    row = next((r for r in rows if r["horizontal"]["arquivo"] == pack["capa_escolhida"]), None)
    record["capa"] = f"{pack['capa_escolhida']}: {row['texto']}" if row else None
    record["horario"] = pack["horario_sugerido"]
    for name, value in fields.items():
        ficha.anotar(record, name, value)
    ficha.salvar(out / ficha.NOME, record)


def _resolver(out: Path, old: str, new: str | None = None) -> None:
    pack = pacote._ler_pacote(out)
    pack["pendencias"] = [i for i in pack["pendencias"] if i != old] + ([new] if new else [])
    pacote._gravar_pacote(out, pack)


def dar_nota(out: Path, text: str) -> float:
    """Registra a nota. Abaixo de 4, o pacote fica travado."""
    if not re.fullmatch(r"\s*[0-5](?:[.,]\d+)?\s*", text) or float(text.replace(",", ".")) > 5:
        raise ValueError("a nota vai de 0 a 5, como 4 ou 4,2")
    score = float(text.replace(",", "."))
    atualizar_ficha(out, nota_do_founder=text.strip())
    _resolver(out, NOTA, None if score >= NOTA_MINIMA else f"nota {text.strip()}: abaixo de {NOTA_MINIMA}, o vídeo não é postado")
    return score


def confirmar(out: Path, item: str) -> None:
    """O Founder olhou e disse sim. Com olhos e braços certos, a capa escolhida também foi vista."""
    if item not in (OLHOS, BRACOS, FATOS):
        raise ValueError("resposta desconhecida")
    _resolver(out, item)
    if not {OLHOS, BRACOS} & set(pacote._ler_pacote(out)["pendencias"]):
        pacote.escolher(out, capa_conferida=True)


def vetar_capa(out: Path) -> int | None:
    """Passa para a próxima capa da ordem. Olhos e braços precisam ser vistos de novo na capa nova."""
    chosen = pacote._ler_pacote(out)["capa_escolhida"]
    data = pacote.vetar(out, int(Path(chosen).stem.rpartition("-")[2]))
    pack = pacote._ler_pacote(out)
    pack["pendencias"] = list(dict.fromkeys([*pack["pendencias"], OLHOS, BRACOS]))
    pacote._gravar_pacote(out, pack)
    atualizar_ficha(out)
    return data["capa_recomendada"]


def aceitar_horario(out: Path, text: str = "aceito") -> None:
    """Aceita a sugestão ou troca por "05/01/2027 10:00", em Brasília."""
    if text != "aceito":
        try:
            text = datetime.strptime(text.strip(), "%d/%m/%Y %H:%M").replace(tzinfo=publish.BRASILIA).isoformat()
        except ValueError as error:
            raise ValueError("escreva o dia e a hora assim: 05/01/2027 10:00") from error
    pacote.escolher(out, horario=text)
    atualizar_ficha(out)


# --- Vídeo que já foi preparado ou postado -----------------------------------------------------------------------------

def _registro(path: Path) -> list[dict]:
    """Lista de vídeos já preparados. Arquivo estragado para tudo: sem ele, o aviso de repetido não vale."""
    if not path.is_file():
        return []
    try:
        rows = json.loads(path.read_text(encoding="utf-8-sig"))["ja_postados"]
        if isinstance(rows, list) and all(isinstance(r, dict) for r in rows):
            return rows
    except (OSError, ValueError, KeyError, TypeError):
        pass
    raise Parou([f"Não consegui ler a lista de vídeos já postados: {path}. Sem ela, não sei se este vídeo é repetido."])


def _da_pasta(folder: Path) -> list[dict]:
    """Vídeo com pacote aprovado ou com link, pelo que está escrito em uma pasta já pronta."""
    out = []
    for place in (folder, folder / "nao-mexer"):
        try:
            record = json.loads((place / ficha.NOME).read_text(encoding="utf-8"))
            pack = json.loads((place / "pacote.json").read_text(encoding="utf-8")) if (place / "pacote.json").is_file() else {}
            if record.get("endereco") or pack.get("aprovado_em"):
                out.append({k: record.get(k) for k in ("canal", "titulo", "video_sha256", "horario", "endereco")} | {"pasta": str(folder)})
        except (OSError, ValueError, AttributeError):
            continue
    return out


def repetidos(data: dict, sha: str, folder: Path, base: Path | None, lists: list[Path], now: datetime | None = None) -> list[str]:
    """Por que este vídeo parece já ter sido programado ou publicado. Compara arquivo, número no canal e título."""
    known = [r for path in lists for r in _registro(path)] + _da_pasta(folder)
    if base:
        known += [r for path in sorted(base.iterdir()) if path.is_dir() for r in _da_pasta(path)]
    out, now = {}, now or datetime.now(timezone.utc)
    for row in known:
        same = [] if row.get("video_sha256") != sha else ["é o mesmo arquivo"]
        if pacote._normal(str(row.get("canal") or "")) == pacote._normal(data["canal"]):
            if row.get("numero") is not None and row["numero"] == data["numero"]:
                same.append(f"é o mesmo número, vídeo {data['numero']}")
            if row.get("titulo") and pacote._normal(row["titulo"]) == pacote._normal(data["titulos"][0]):
                same.append("é o mesmo título")
        if not same:
            continue
        name = f'"{row["titulo"]}"' if row.get("titulo") else f"o vídeo {row.get('numero')}"
        posted = row.get("endereco") or row.get("postado")
        try:
            when = datetime.fromisoformat(row["horario"])
            said = f"{when.astimezone(publish.BRASILIA):%d/%m/%Y às %H:%M}"
            state = f"foi preparado para {said}" if not posted else f"está programado para {said}" if when > now else f"está publicado desde {said}"
            if when <= now and not posted:
                state += ", e essa hora já passou: pode estar publicado"
        except (KeyError, TypeError, ValueError):
            state = "já foi postado" if posted else "já foi preparado"
        # o mesmo vídeo costuma estar na lista e na pasta pronta: uma linha basta
        out.setdefault(f"{name} {state}", f"{name} {state} ({', '.join(same)})." + (f" {row['endereco']}" if row.get("endereco") else ""))
    return list(out.values())


def anotar_preparado(path: Path, data: dict, out: Path, target: Path) -> None:
    """Depois do APROVO, guarda que este vídeo já tem pacote."""
    pack = pacote._ler_pacote(out)
    rows = [*_registro(path), {"canal": data["canal"], "numero": data["numero"], "titulo": pack["titulo_escolhido"],
                               "video_sha256": pack["video_sha256"], "horario": pack["horario_sugerido"], "endereco": None, "pasta": str(target)}]
    fresh = path.with_name(path.name + ".novo")
    fresh.write_text(json.dumps({"ja_postados": rows}, ensure_ascii=False, indent=1), encoding="utf-8")
    fresh.replace(path)


# --- A pasta POSTAR ----------------------------------------------------------------------------------------------------

INCOMPLETA = "NAO-POSTE-COPIA-INCOMPLETA.txt"
TECNICOS = (ARQUIVO, "pacote.json", "dossie.json", ficha.NOME, "capas.json", "ensaio.json", "ensaio.html", "conferencia.html",
            pacote.APROVACAO)


def nome_da_pasta(title: str, prefix: str = "POSTAR") -> str:
    plain = unicodedata.normalize("NFKD", title).encode("ascii", "ignore").decode().lower()
    return f"{prefix}-" + ("-".join(re.findall(r"[a-z0-9]+", plain))[:60].strip("-") or "video")


def _novo(path: Path, text: str) -> None:
    """Arquivo de texto novo, do jeito que o Bloco de Notas abre com acento. Recusa se já existir."""
    with path.open("x", encoding="utf-8-sig", newline="\r\n") as file:
        file.write(text)


def _pasta_nova(base: Path, name: str) -> Path:
    """Sempre uma pasta nova: se o nome já existe, usa -2, -3... O mkdir recusa pasta existente, mesmo criada agora."""
    for n in range(1, 1000):
        path = base / (name if n == 1 else f"{name}-{n}")
        try:
            path.mkdir()
            return path
        except FileExistsError:
            continue
    raise ValueError("há pastas demais com o mesmo nome")


def textos(out: Path) -> str:
    plan = publish.ensaiar(out)
    when = datetime.fromisoformat(pacote._ler_pacote(out)["horario_sugerido"]).astimezone(publish.BRASILIA)
    days = ("segunda-feira", "terça-feira", "quarta-feira", "quinta-feira", "sexta-feira", "sábado", "domingo")
    line = "-" * 40
    return (f"TÍTULO (copie a linha de baixo)\n\n{plan['metadata']['snippet']['title']}\n\n\nDESCRIÇÃO (copie tudo entre as linhas)\n\n{line}\n"
            f"{plan['metadata']['snippet']['description']}\n{line}\n\n\nDATA E HORA\n\n{days[when.weekday()]}, {when:%d/%m/%Y}, às {when:%H:%M}, horário de Brasília\n")


def como_postar(out: Path, data: dict, approved: bool, repeated: list[str] = ()) -> str:
    pack = pacote._ler_pacote(out)
    when = datetime.fromisoformat(pack["horario_sugerido"]).astimezone(publish.BRASILIA)
    seconds = int(json.loads((out / ficha.NOME).read_text(encoding="utf-8"))["duracao_s"])
    length = f"{seconds // 60} min e {seconds % 60} s"
    state = "Você já digitou APROVO para este pacote." if approved else "AINDA NÃO POSTE: falta o seu APROVO."
    if repeated:
        state += "\n\nATENÇÃO: ESTE VÍDEO PODE JÁ ESTAR NO CANAL.\n" + "\n".join("- " + r for r in repeated) + "\nConfira em Conteúdo, no YouTube Studio, antes de enviar."
    first = _blocos((out / "legendas.srt").read_text(encoding="utf-8-sig"))[0][2]
    language = {"pt-BR": "Português (Brasil)"}.get(data["idioma"], data["idioma"])
    return f"""COMO POSTAR: {pack['titulo_escolhido']}
{data['canal']}, vídeo {data['numero']}. Não precisa de IA: são só cliques, no computador.

{state}

NO YOUTUBE
1. Abra https://studio.youtube.com e confira se aparece "{data['canal']}" à esquerda.
   Se aparecer outro canal, pare e troque de conta.
2. Clique em Criar > Enviar vídeos e escolha 1-video.mp4. Ele tem {length}.
3. Título: apague o que estiver lá e cole o título do 2-textos.txt.
4. Descrição: cole a descrição inteira do 2-textos.txt.
5. Miniatura: clique em Enviar arquivo e escolha 3-capa.jpg.
6. Público: marque "Sim, é conteúdo para crianças".
7. Clique em Mostrar mais.
   - Uso de IA (ou "conteúdo alterado ou gerado por IA"): Sim.
   - Idioma do vídeo: {language}.
   - Deixe o resto como está, sem tags.
8. Clique em Avançar. Em "Adicionar legendas", clique em Adicionar >
   Enviar arquivo > Com marcação de tempo > Continuar > 4-legendas.srt.
   Confira se aparece "{first}" e salve.
9. Clique em Avançar até Verificações. Se aparecer algum problema, PARE.
10. Clique em Avançar até Visibilidade e escolha Programar. NUNCA "Público".
    - Data: {when:%d/%m/%Y}    Hora: {when:%H:%M}    Fuso: Brasília (GMT-3)
    - DESMARQUE "Definir como Estreia", que costuma vir marcado.
11. Clique em Programar.

COMO SEI QUE TERMINOU
Em Conteúdo, o vídeo aparece como "Programado", {when:%d/%m/%Y}.
Copie o link do vídeo: ele entra na ficha.

PODE IGNORAR
- Borda vermelha na descrição, "Para ativar os links externos":
  os links das fontes só não ficam clicáveis.
- Tags, playlists, capítulos, lugares e conceitos automáticos.

Os nomes dos botões podem mudar um pouco. Não abra a pasta nao-mexer:
são os registros técnicos.
"""


def entregar(out: Path, base: Path, data: dict, previa: bool = False, repeated: list[str] = ()) -> Path:
    """Copia para uma pasta nova em `base`. Sem APROVO, só sai como prévia, com outro nome."""
    resultados.fora_do_git(base)
    now = pacote.conferir(out)
    if not previa and (now["impede"] or not now["aprovado"]):
        raise ValueError("o pacote ainda não foi aprovado")
    approved = now["aprovado"] and not now["impede"]
    target = _pasta_nova(base, nome_da_pasta(data["titulos"][0], "POSTAR" if approved else "AINDA-NAO-POSTAR"))
    _novo(target / INCOMPLETA, "A cópia desta pasta não terminou. Não poste. Rode o programa de novo: ele cria outra pasta.\n")
    inner = target / "nao-mexer"
    inner.mkdir()
    chosen = pacote._ler_pacote(out)["capa_escolhida"]
    pairs = [(out / "video.mp4", target / "1-video.mp4"), (out / chosen, target / "3-capa.jpg"), (out / "legendas.srt", target / "4-legendas.srt")]
    pairs += [(out / n, inner / n) for n in (*TECNICOS, *(f"{k}-{i}.jpg" for k in ("capa", "original") for i in (1, 2, 3))) if (out / n).is_file()]
    for source, copy in pairs:
        shutil.copyfile(source, copy)
        if sha256_file(source) != sha256_file(copy):
            raise OSError(f"a cópia de {copy.name} saiu diferente")
    _novo(target / "2-textos.txt", textos(out))
    _novo(target / "COMO-POSTAR.txt", como_postar(out, data, approved, repeated))
    (target / INCOMPLETA).unlink()      # criado aqui em cima, nesta mesma pasta nova
    return target
