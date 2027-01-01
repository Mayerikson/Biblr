"""Prévia e storyboard: o Founder vê o caminho e as cenas antes da parte pesada. Cada etapa termina e espera.

A prévia diz o que é o tema, para quem, o ângulo, o gancho e mostra três imagens. O storyboard mostra todas as cenas, com miniatura,
fala, duração e avisos. A aprovação vale só para aquele conteúdo: se roteiro ou cenas mudarem, ela cai.
"""
from __future__ import annotations

import hashlib
import json
import re
from datetime import datetime, timezone
from pathlib import Path

from ..approval import content_hash
from . import corpo, revisor, texto

LETRAS_POR_SEGUNDO = 13.3   # medido em cinco vídeos do motor (12,3 a 14,2), já com as pausas
LENTA = 6.0                 # segundos; cena mais longa que isso cansa
CAMPOS = ("o_que_e", "para_quem", "angulo", "gancho")


# ---------------------------------------------------------------- prévia
def conferir(data: object, facts: list[dict]) -> list[str]:
    """Regras que o código confere na prévia, sem opinião de modelo."""
    if not isinstance(data, dict) or any(not str(data.get(k) or "").strip() for k in CAMPOS):
        return ["preencha " + ", ".join(CAMPOS)]
    errors, hook = [], str(data["gancho"]).strip()
    if len(hook.split()) > 9:
        errors.append("o gancho precisa ter no máximo 9 palavras")
    if re.search(r"\d", hook):
        errors.append("no gancho, escreva os números por extenso")
    if hook[-1:] not in ".!?":
        errors.append("o gancho precisa terminar com ponto")
    if "voce sabia" in texto.fold(hook):
        errors.append("não use 'você sabia'")
    if loose := texto.numbers(f"{data['o_que_e']} {hook}") - texto.proven(facts):
        errors.append("números que não estão nos fatos: " + ", ".join(map(str, sorted(loose))))
    pictures = [p for p in data.get("imagens") or [] if isinstance(p, dict) and str(p.get("mostrar") or "").strip() and p.get("buscas") and str(p.get("legenda") or "").strip()]
    if len(pictures) < 3:
        errors.append("faltam imagens: são três, cada uma com mostrar, buscas e legenda")
    elif len({texto.fold(str(p["mostrar"])) for p in pictures[:3]}) < 3:
        errors.append("as três imagens precisam ser diferentes")
    return errors


def escrever(theme: str, facts: list[dict], way: str, angle: str, tries: int = 3) -> dict:
    listed = "\n".join(f"{f['id']}. {f['fato']}" for f in facts)
    how = {"misterio": "um mistério: a resposta surpreende e fica guardada", "mito": "um erro comum que os fatos derrubam", "analogia": "uma comparação com um objeto do dia a dia"}[way]
    wish = f"O ângulo já foi escolhido pelo autor; escreva-o com estas palavras: \"{angle}\".\n" if angle else ""
    prompt = (f"Você planeja um vídeo de curiosidade em português do Brasil. Tema: \"{theme}\".\nJeito de contar: {how}.\n\nUse somente estes fatos conferidos:\n{listed}\n\n{wish}"
              "Preencha, em português simples, para quem não é da área:\n"
              "- o_que_e: o tema explicado em duas frases curtas, já com a resposta.\n"
              "- para_quem: que pessoa vai parar para ver e por quê, em uma frase. Nada de 'todos os públicos'.\n"
              "- angulo: por onde a história entra e o que a torna diferente de uma aula, em uma frase.\n"
              "- gancho: a primeira frase falada, até 9 palavras, concreta e estranha, sem entregar a resposta. Exemplo de outro vídeo: \"A Lua está indo embora.\"\n"
              "- imagens: três fotos reais, bem diferentes entre si, que existam em acervos públicos: uma que faça parar para olhar, uma que explique e uma para o fim. Nada de diagrama, texto ou rosto.\n"
              "Responda só JSON: {\"o_que_e\": \"...\", \"para_quem\": \"...\", \"angulo\": \"...\", \"gancho\": \"...\", \"imagens\": [{\"mostrar\": \"one precise English sentence describing the photo\", "
              "\"buscas\": [\"specific 2-3 word English search\", \"broader 1-2 word English search\"], \"legenda\": \"o que aparece, em português, até 8 palavras\"}]}")
    extra, errors = "", []
    for _ in range(tries):
        data = texto.ask(prompt + extra, .6)
        errors = conferir(data, facts)
        if not errors:   # segunda leitura: o que é dito como verdade precisa estar nos fatos
            said = {"trechos": [{"fala": str(data["gancho"])}, {"fala": str(data["o_que_e"])}]}
            errors = [f"'{said['trechos'][i]['fala']}' não se sustenta: {why}" for i, why in texto.doubts(said, facts).items()]
        print("prévia", errors or "nas regras", flush=True)
        if not errors:
            return {k: str(data[k]).strip() for k in CAMPOS} | {"imagens": [{"mostrar": str(p["mostrar"]).strip(), "buscas": [str(b).strip() for b in p["buscas"]][:2], "legenda": str(p["legenda"]).strip()}
                                                                            for p in data["imagens"][:3]]}
        extra = "\n\nA versão anterior foi recusada por isto; não repita:\n- " + "\n- ".join(errors[:4])
    raise RuntimeError("a prévia não passou nas regras: " + "; ".join(errors))


def fazer(theme: str, way: str = "misterio", angle: str = "") -> dict:
    pages = texto.research(theme)
    facts = texto.find_facts(theme, pages, brief=True)
    data = {"tema": theme, "jeito": way, "angulo_do_autor": angle} | escrever(theme, facts, way, angle)
    data["avisos"] = []
    if len(facts) < 6:
        data["avisos"].append(f"Só {len(facts)} fatos com prova até aqui. O vídeo pode ficar curto.")
    if not any("//pt." in f["url"] for f in facts):
        data["avisos"].append("As provas estão só em inglês.")
    return data | {"fatos": facts, "paginas": pages}


def ilustrar(data: dict, folder: Path, eyes=None) -> dict:
    """Três fotos reais e livres, uma para cada imagem pedida. Só foto: vídeo demora para abrir e fica para o storyboard."""
    from . import cenas
    script = {"tema": data["tema"], "trechos": data["imagens"]}
    rows = cenas.photos(script, folder / "miniaturas")
    options = cenas.rank(script, rows, folder / "miniaturas", eyes)
    for picture, found in zip(data["imagens"], options):
        found = [r for r in found if not revisor.conferir_cena(revisor.assunto(script), r)]
        picture["achada"] = found[0] if found else None
        print(picture["mostrar"], "|", found and (found[0]["titulo"][:60], found[0]["semelhanca"]), flush=True)
        if not found:
            data["avisos"].append(f"Não achei foto livre para: {picture['legenda']}.")
    return data


# ---------------------------------------------------------------- storyboard
def montar(script: dict, options: list[list[dict]], folder: Path, look=None, hook: str = "", prove=None) -> dict:
    """Escolhe uma cena por fala e diz o que há de errado com cada uma. `look` é o olhar da IA sobre a miniatura; `prove` confere o arquivo."""
    from . import cenas
    wanted, scenes, used = revisor.assunto(script), [], {}
    for n, (part, rows) in enumerate(zip(script["trechos"], options)):
        seen = []
        rows = [r for r in rows if not revisor.conferir_cena(wanted, r)]
        for row in rows[:3] if look else []:
            view = look(part, script["tema"], folder / "miniaturas" / row["quadro"])
            if prove and cenas.accepted(view) and (why := prove(folder, script, n, row, part)):
                view = view | {"reprovada": why}
            seen.append((row, view))
            print(f"cena {n + 1}", row["titulo"][:50], view, flush=True)
            if cenas.accepted(view):
                break
        row, view = next(((r, v) for r, v in seen if cenas.accepted(v)), max(seen, key=lambda rv: nota(rv[1]), default=(rows[0] if rows else None, {})))
        if row and seen and not cenas.accepted(view) and nota(view) < 5:
            row = None   # nenhuma serve nem de longe
        scene = cena(n, part, row, view, script["tema"], folder)
        if row:
            if (twin := used.get(serie(row))) is not None:
                at = next((k for k, a in enumerate(scene["avisos"]) if a.startswith("Cena longa")), len(scene["avisos"]))
                scene["avisos"].insert(at, f"Parecida com a cena {twin + 1}.")
            used.setdefault(serie(row), n)
        scenes.append(scene)
    general = gerais(scenes)
    if hook and texto.fold(hook) != texto.fold(script["trechos"][0]["fala"]):
        general.append(f"O gancho mudou em relação à prévia (era: {hook}).")
    return {"titulo": script["titulo"], "tema": script["tema"], "duracao_estimada": round(sum(s["segundos"] for s in scenes), 1), "avisos": general, "cenas": scenes, "opcoes_sha256": marca(options)}


def cena(n: int, part: dict, row: dict | None, view: dict, theme: str, folder: Path) -> dict:
    """Uma linha da folha: a cena escolhida e o que há de errado com ela."""
    from . import cenas
    seconds, notes = round(len(part["fala"]) / LETRAS_POR_SEGUNDO, 1), []
    if not row:
        notes.append(f"Sem cena real. Use a etapa trocar; para a IA desenhar, escreva no pedido: {n + 1}: desenhar.")
    else:
        if view and not cenas.accepted(view):
            notes.append("A IA não gostou: " + motivo(view) + ".")
        if row["tipo"] == "image":
            notes.append("Desenho da IA, parado." if row.get("gerada") else "Foto parada.")
        if wrong := corpo.defeito(row.get("gerada")):
            notes.insert(0, f"DESENHO COM DEFEITO: {wrong}. Troque a cena ou aprove a folha assim.")
        elif row.get("gerada") and (row["gerada"].get("corpo") or {}).get("situacao") == corpo.NAO_CONFERIDO:
            notes.append("Não consegui conferir o corpo no desenho.")
        if row.get("no_lugar_do_desenho"):
            notes.append(f"Cena real no lugar do desenho, que saiu com defeito: {row['no_lugar_do_desenho']}.")
        if other := estranha(row, f"{part['mostrar']} {theme}"):
            notes.append(f"O arquivo é sobre {other}. Confira.")
        if barras(folder / "miniaturas" / row["quadro"]):
            notes.append("Tem barra preta na borda.")
    if seconds > LENTA:
        notes.append(f"Cena longa: {seconds:.0f} s.")
    return {"trecho": n, "fala": part["fala"], "segundos": seconds, "planejada": part["mostrar"], "escolhida": row and row["id"], "em": row and row["em"], "tipo": row and row["tipo"],
            "quadro": row and row["quadro"], "titulo": row and row["titulo"], "autor": row and row["autor"], "licenca": row and row["licenca"], "pagina": row and row["pagina"],
            "miniatura": row and row.get("miniatura"), "visto": view, "avisos": notes} | ({"gerada": True} if row and row.get("gerada") else {})


def gerais(scenes: list[dict]) -> list[str]:
    """Avisos da folha inteira."""
    still, out = sum(s["segundos"] for s in scenes if s["tipo"] != "video") / sum(s["segundos"] for s in scenes), []
    if still > revisor.MAX_PARADO:
        out.append(f"{still:.0%} do vídeo é imagem parada; o revisor final recusa acima de {revisor.MAX_PARADO:.0%}.")
    if empty := [s["trecho"] + 1 for s in scenes if not s["escolhida"]]:
        out.append("Sem cena real: " + ", ".join(map(str, empty)) + ".")
    return out


def nota(view: dict) -> float:
    try:
        return 0.0 if view.get("reprovada") or view.get("text") is True or view.get("wrong_subject") is True else float(view["fit"])
    except (KeyError, TypeError, ValueError):
        return 0.0


def motivo(view: dict) -> str:
    said = ([view["reprovada"]] if view.get("reprovada") else []) + [name for key, name in (("wrong_subject", "mostra outra coisa"), ("other_world", "parece outro planeta ou a Lua"), ("dark", "escura demais"), ("animated", "é animação"), ("text", "tem texto na imagem"), ("face", "tem pessoa em destaque")) if view.get(key) is True]
    try:
        said += ["combina pouco com a fala"] * (float(view["fit"]) < 7) + ["imagem fraca"] * (float(view["beauty"]) < 6)
    except (KeyError, TypeError, ValueError):
        said.append("não conseguiu avaliar")
    return ", ".join(said) or "sem motivo claro"


def serie(row: dict) -> str:
    """Cenas do mesmo ensaio ou da mesma gravação costumam repetir o começo do título e mudar só o número."""
    return texto.fold(re.sub(r"\d+|\.\w{3,4}$", " ", str(row.get("titulo"))))[:42].strip()


ASTROS = {"a Lua": r"\bmoon|\blunar\b", "Marte": r"\bmars\b|\bmartian\b", "Vênus": r"\bvenus\b", "Júpiter": r"\bjupiter\b", "Saturno": r"\bsaturn\b"}


def estranha(row: dict, planned: str) -> str:
    """O título do arquivo fala de outro astro que ninguém pediu. A IA que olha a miniatura confunde a Lua com o Sol."""
    return next((name for name, words in ASTROS.items() if re.search(words, str(row.get("titulo")), re.I) and not re.search(words, planned, re.I)), "")


def barras(path: Path) -> bool:
    """Faixa preta dos dois lados, ou em cima e embaixo, com imagem clara logo ao lado."""
    from PIL import Image, ImageStat
    try:
        with Image.open(path) as image:
            image = image.convert("L").resize((200, 112))
    except OSError:
        return False
    tone = lambda box: ImageStat.Stat(image.crop(box)).mean[0]
    sides = max(tone((0, 0, 6, 112)), tone((194, 0, 200, 112))) < 10 and min(tone((20, 0, 40, 112)), tone((160, 0, 180, 112))) > 30
    ends = max(tone((0, 0, 200, 5)), tone((0, 107, 200, 112))) < 10 and min(tone((0, 16, 200, 30)), tone((0, 82, 200, 96))) > 30
    return sides or ends


def marca(options: list[list[dict]]) -> str:
    return hashlib.sha256(json.dumps(options, ensure_ascii=False, sort_keys=True).encode()).hexdigest()


# ---------------------------------------------------------------- aprovação
def aprovar(folder: Path, who: str, files: dict | None = None) -> dict:
    """Registra o sim do Founder e põe a cena aprovada na frente. Reaproveita a marca de conteúdo do gate do Estúdio."""
    load = lambda name: json.loads((folder / name).read_text(encoding="utf-8"))
    if not who.strip():
        raise ValueError("falta dizer quem aprovou")
    if not (folder / "roteiro.json").is_file() or not (folder / "storyboard.json").is_file():
        raise ValueError("esta execução não tem storyboard; rode a etapa storyboard antes")
    board, options, script = load("storyboard.json"), load("candidatas.json"), load("roteiro.json")
    if marca(options) != board["opcoes_sha256"] or [s["fala"] for s in board["cenas"]] != [p["fala"] for p in script["trechos"]]:
        raise ValueError("o conteúdo mudou depois do storyboard; gere a folha de novo")
    for scene, rows in zip(board["cenas"], options):
        chosen = [r | {"aprovada": True} for r in rows if r["id"] == scene["escolhida"]]
        rows[:] = chosen + [r for r in rows if r["id"] != scene["escolhida"]] if chosen else []
    done = {"por": who.strip(), "em": datetime.now(timezone.utc).isoformat(timespec="seconds"), "conteudo_sha256": content_hash(folder), "opcoes_sha256": marca(options), "arquivos_sha256": files or {}}
    (folder / "candidatas.json").write_text(json.dumps(options, ensure_ascii=False, indent=1), encoding="utf-8")
    (folder / "aprovacao.json").write_text(json.dumps(done, ensure_ascii=False, indent=1), encoding="utf-8")
    return done


def exigir(folder: Path) -> dict:
    """Barra a parte pesada sem aprovação, ou com aprovação de outro conteúdo."""
    path = folder / "aprovacao.json"
    if not path.is_file():
        raise ValueError("storyboard sem aprovação; a parte pesada não roda")
    done = json.loads(path.read_text(encoding="utf-8"))
    if done["conteudo_sha256"] != content_hash(folder):
        raise ValueError("o conteúdo mudou depois da aprovação; aprove de novo")
    if (folder / "candidatas.json").is_file() and marca(json.loads((folder / "candidatas.json").read_text(encoding="utf-8"))) != done["opcoes_sha256"]:
        raise ValueError("as cenas mudaram depois da aprovação; aprove de novo")
    return done


# ---------------------------------------------------------------- folhas para o Founder
class Folha:
    """Página simples, legível no celular: fundo claro, letra grande, uma coisa por linha."""

    WIDTH, INK, SOFT, RED = 1200, "#1d1d1f", "#5c5a55", "#b3261e"

    def __init__(self) -> None:
        from PIL import Image, ImageDraw
        self.image = Image.new("RGB", (self.WIDTH, 12000), "#fffdf8")
        self.pen, self.y = ImageDraw.Draw(self.image), 40

    def font(self, size: int, strong: bool = False):
        from PIL import ImageFont
        for name in (("DejaVuSans-Bold.ttf",) if strong else ("DejaVuSans.ttf",)):
            try:
                return ImageFont.truetype(name, size)
            except OSError:
                pass
        return ImageFont.truetype(str(Path(__file__).with_name("fontes") / "Montserrat-ExtraBold.ttf"), size)

    def text(self, words: str, size: int = 28, strong: bool = False, color: str = INK, x: int = 40, width: int = 1120) -> None:
        font, line = self.font(size, strong), ""
        for word in [*str(words).split(), None]:
            if word is not None and font.getlength(f"{line} {word}".strip()) <= width:
                line = f"{line} {word}".strip()
                continue
            self.pen.text((x, self.y), line, font=font, fill=color)
            self.y += int(size * 1.38)
            line = word or ""

    def picture(self, path: Path | None, x: int, y: int, size: tuple[int, int]) -> None:
        from PIL import Image, ImageOps
        if path and path.is_file():
            with Image.open(path) as image:
                self.image.paste(ImageOps.fit(image.convert("RGB"), size), (x, y))
        else:
            self.pen.rectangle((x, y, x + size[0], y + size[1]), fill="#e9e5da")
            self.pen.text((x + size[0] / 2, y + size[1] / 2), "sem cena real", font=self.font(24), fill=self.SOFT, anchor="mm")

    def save(self, path: Path) -> Path:
        self.image.crop((0, 0, self.WIDTH, self.y + 40)).save(path)
        return path


def folha_previa(data: dict, folder: Path) -> Path:
    page, size = Folha(), (360, 203)
    page.text("Prévia: " + data["tema"], 40, True)
    page.y += 16
    for name, key in (("O que é", "o_que_e"), ("Para quem é", "para_quem"), ("Ângulo", "angulo"), ("Gancho", "gancho")):
        page.text(name, 24, True, Folha.SOFT)
        page.text(f"“{data[key]}”" if key == "gancho" else data[key], 34 if key == "gancho" else 28, key == "gancho")
        page.y += 16
    top, ends = page.y, []
    for k, picture in enumerate(data["imagens"]):
        found, x = picture.get("achada"), 40 + k * 380
        page.picture(folder / "miniaturas" / found["quadro"] if found else None, x, top, size)
        page.y = top + size[1] + 10
        page.text("Ideia: " + picture["legenda"], 22, True, x=x, width=size[0])
        if found:
            page.text(f"{found['autor'][:40]}, {found['licenca']}", 16, color=Folha.SOFT, x=x, width=size[0])
        ends.append(page.y)
    page.y = max(ends) + 16
    for note in data["avisos"]:
        page.text("Aviso: " + note, 24, color=Folha.RED)
    page.text("Gostou? Rode a etapa “storyboard” com o número desta execução. Se não gostou, mude o ângulo e peça outra prévia.", 22, color=Folha.SOFT)
    return page.save(folder / "previa.png")


def folha_storyboard(board: dict, folder: Path) -> Path:
    from . import provas
    page, size = Folha(), (400, 225)
    page.text(board["titulo"], 40, True)
    page.text(f"{len(board['cenas'])} cenas, cerca de {board['duracao_estimada']:.0f} segundos. A duração é estimada: a voz ainda não foi gravada.", 24, color=Folha.SOFT)
    for k, note in enumerate(provas.frase(board["prova"]) if board.get("prova") else []):
        page.text(note, 26, k == 0, page.INK if board["prova"]["aprovado"] and not board["prova"]["perto_do_limite"] else page.RED)
    for note in board["avisos"]:
        page.text("Aviso: " + note, 24, color=Folha.RED)
    page.y += 16
    start = 0.0
    for scene in board["cenas"]:
        top = page.y
        page.picture(folder / "miniaturas" / scene["quadro"] if scene["quadro"] else None, 40, top, size)
        page.text(f"{scene['trecho'] + 1}. {scene['fala']}", 28, True, x=470, width=690)
        page.text(f"{scene['segundos']:.1f} s, começa em {start:.0f} s. {'Filmagem' if scene['tipo'] == 'video' else 'Foto' if scene['tipo'] and not scene.get('gerada') else 'Desenho'}.", 22, color=Folha.SOFT, x=470, width=690)
        if scene["titulo"]:
            page.text("Arquivo: " + scene["titulo"][:90], 17, color=Folha.SOFT, x=470, width=690)
        if scene.get("olhada_por"):
            page.text(f"{scene['autor']}, {scene['licenca']}. Movimento: {scene['movimento']}.", 17, color=Folha.SOFT, x=470, width=690)
        for note in scene["avisos"]:
            page.text(note, 22, color=Folha.RED, x=470, width=690)
        start += scene["segundos"]
        page.y = max(page.y, top + size[1]) + 22
    page.text("Rode a etapa “trocar” com as cenas reprovadas antes do vídeo." if board.get("prova") and not board["prova"]["aprovado"] else "Gostou? Rode a etapa “video” com o número desta execução: isso vale como a sua aprovação.", 22, color=Folha.SOFT)
    return page.save(folder / "storyboard.png")


def resumo(folder: Path, minutes: float, run: str) -> str:
    """Texto da página da execução no GitHub, com as imagens direto do acervo."""
    show = lambda row, words: f'<img src="{row["miniatura"]}" width="260" alt="{words}">' if row and str(row.get("miniatura") or "").startswith("https://") else "desenho da IA; veja a folha" if row and row.get("gerada") else "filmagem; veja a folha" if row and row.get("tipo") == "video" else "sem cena real"
    if (folder / "storyboard.json").is_file():
        board = json.loads((folder / "storyboard.json").read_text(encoding="utf-8"))
        out = [f"# Storyboard: {board['titulo']}", "", f"{len(board['cenas'])} cenas, cerca de {board['duracao_estimada']:.0f} segundos (estimativa, antes da voz)."]
        from . import provas
        proof = board.get("prova")
        out += ["", *[f"> **{a}**" for a in (provas.frase(proof) if proof else [])], *[f"> **Aviso:** {a}" for a in board["avisos"]], "", "| Nº | Cena | Fala | Tempo | Avisos |", "| --- | --- | --- | --- | --- |"]
        out += [f"| {s['trecho'] + 1} | {show(s, 'cena')} | {s['fala']} | {s['segundos']:.1f} s | {' '.join(s['avisos']) or 'nenhum'} |" for s in board["cenas"]]
        if board.get("trocas"):
            from . import troca
            out += troca.texto_resumo(board)
        approve = "**Aprovar:** só depois da troca." if proof and not proof["aprovado"] else f"**Aprovar:** rode de novo com etapa **video** e origem **{run}**."
        after = f"**Trocar cenas:** etapa **trocar**, origem **{run}** e os números em *cenas*. {approve} **Recusar:** não faça nada. Nenhuma voz ou montagem foi gasta."
    else:
        data = json.loads((folder / "previa.json").read_text(encoding="utf-8"))
        out = [f"# Prévia: {data['tema']}", "", f"**O que é:** {data['o_que_e']}", "", f"**Para quem é:** {data['para_quem']}", "", f"**Ângulo:** {data['angulo']}", "", f"**Gancho:** “{data['gancho']}”", ""]
        out += ["| " + " | ".join(show(p.get("achada"), p["legenda"]) for p in data["imagens"]) + " |", "| --- | --- | --- |", "| " + " | ".join("Ideia: " + p["legenda"] for p in data["imagens"]) + " |", ""]
        out += [f"> **Aviso:** {a}" for a in data["avisos"]]
        after = f"**Gostou:** rode de novo com etapa **storyboard** e origem **{run}**. **Não gostou:** mude o ângulo e peça outra prévia."
    return "\n".join([*out, "", after, "", f"Tempo desta etapa: {minutes:.1f} minutos. Custo: R$ 0. Sem assistente pago. Nada publicado."]) + "\n"
