"""Pacote e envio sem IA e sem o computador do Founder (MVP13, tarefa 4). Roda no GitHub; guia em docs/produto/CONECTAR-O-CANAL.md

python scripts/automatico.py previa AVP PASTA SAIDA    no AVP: monta a página de conferência e o código do pacote
python scripts/automatico.py conferir CODIGO           no Biblr, antes do Approve: confere a trava e mostra o link
python scripts/automatico.py enviar CODIGO             no Biblr, depois do Approve: refaz, compara e envia

O pacote é todo do scripts/postar.py; aqui só se responde às perguntas dele, pela função `ask`: pela entrada padrão, o FFmpeg engole as respostas.
No Biblr a tela é pública: sai só o código e "deu certo" ou "parou". O motivo fica no rascunho "registro-de-envios".
"""
from __future__ import annotations

import base64
import contextlib
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path, PurePosixPath

sys.path[:0] = [str(Path(__file__).resolve().parents[1]), str(Path(__file__).resolve().parent)]
import postar  # noqa: E402
from vbp import divulgar, envio, pacote, postagem, publish  # noqa: E402
from vbp.envio import Parou  # noqa: E402
from vbp.state import sha256_file  # noqa: E402

AVP = "Mayerikson/ai-venture-powerhouse"
VIDEOS = "docs/videos/"
NOTA = "nota.txt"            # primeira linha: a nota do Founder. Segunda, opcional: o que mais incomodou
FLUXO = "enviar-video.yml"
CODIGO = re.compile(r"[0-9a-f]{16}")
LUGAR_DO_CODIGO = "CODIGO-DO-PACOTE"
CHAVES = ("AVP_LEITURA", "YT_CLIENT_ID", "YT_CLIENT_SECRET", "YT_REFRESH_TOKEN", "GH_TOKEN")
relogio = lambda: datetime.now(timezone.utc)  # noqa: E731 - os testes trocam


def origem() -> str:
    return f"https://github.com/{AVP}.git"


@contextlib.contextmanager
def mudo():
    """Nada do que roda aqui dentro chega à tela, nem o que o FFmpeg e o git escrevem por conta própria."""
    sys.stdout.flush()
    sys.stderr.flush()
    saved = os.dup(1), os.dup(2)
    with open(os.devnull, "w", encoding="utf-8") as hole:
        os.dup2(hole.fileno(), 1)
        os.dup2(hole.fileno(), 2)
        try:
            with contextlib.redirect_stdout(hole), contextlib.redirect_stderr(hole):
                yield
        finally:
            for copy, real in zip(saved, (1, 2)):
                os.dup2(copy, real)
                os.close(copy)


def ler_nota(folder: Path) -> tuple[str, str]:
    """A nota que o Founder deu. Abaixo de 4, para antes de montar qualquer coisa."""
    try:
        lines = (folder / NOTA).read_text(encoding="utf-8-sig").splitlines()
    except (OSError, UnicodeDecodeError) as exc:
        raise Parou(f"falta a sua nota no arquivo {NOTA}") from exc
    text = lines[0].strip() if lines else ""
    if not re.fullmatch(r"[0-5](?:[.,]\d+)?", text) or float(text.replace(",", ".")) > 5:
        raise Parou(f"a primeira linha de {NOTA} precisa ser a nota, de 0 a 5")
    if float(text.replace(",", ".")) < postagem.NOTA_MINIMA:
        raise Parou(f"a nota do vídeo está abaixo de {postagem.NOTA_MINIMA}")
    return text, " ".join(" ".join(lines[1:]).split())


def respostas(nota: str, incomodou: str):
    """O seu Approve responde às seis perguntas que a página mostra. Pergunta que não conheço fica sem resposta, e o postar.py para."""
    known = {"1. Que nota": nota, "   O que mais incomodou?": incomodou, "2. Capa 1:": "aceito", "3. Os olhos": "sim", "4. Ele tem oito braços": "sim",
             "5. As fontes": "sim", "6. Dia e hora": "aceito", "Leia a página que abriu. Para aprovar": "APROVO"}

    def ask(text: str) -> str:
        for start, answer in known.items():
            if text.startswith(start):
                return answer
        raise EOFError
    return ask


def rodar_postar(args: list[str], place: Path, ask) -> None:
    """O programa do MVP12, com os arquivos de ajuste dele numa pasta temporária."""
    for name in ("AJUSTES", "HISTORICO", "INICIO"):
        setattr(postar, name, place / f"{name.lower()}.json")
    postar.AJUSTES.write_text(json.dumps({"destino": str(place)}), encoding="utf-8")
    if postar.main(args, ask=ask, show=lambda _: None) != 0:
        raise Parou("o pacote não ficou pronto. Rode o preparo no AVP: lá aparece o que falta")


def _unica(place: Path, prefix: str) -> Path:
    found = [p for p in place.iterdir() if p.is_dir() and p.name.startswith(prefix)]
    if len(found) != 1:
        raise Parou("o pacote não ficou pronto")
    return found[0]


def pasta_do_video(avp: Path, pasta: str) -> Path:
    path = PurePosixPath(pasta)
    if not pasta.startswith(VIDEOS) or ".." in path.parts or str(path) != pasta.rstrip("/"):
        raise Parou(f"a pasta do vídeo precisa ficar dentro de {VIDEOS}")
    folder = avp / path
    if not folder.is_dir():
        raise Parou("não achei a pasta do vídeo na main do AVP")
    if folder.resolve() != avp.resolve() / path or any(p.is_symlink() for p in folder.rglob("*")):
        raise Parou("a pasta do vídeo tem atalho para outro lugar")
    return folder


def repetido(avp: Path, folder: Path) -> None:
    """Vídeo postado à mão não está no registro de envios; por isso olho também as pastas prontas do AVP."""
    data = postagem.ler(folder)
    sha = sha256_file(postagem.conferir_dados(folder, data)["video"])
    place = folder.relative_to(avp / VIDEOS).parts[:2]
    own = avp / VIDEOS / Path(*place)
    rows = []
    for path in sorted((avp / VIDEOS).rglob("ficha.json")):
        found = postagem._da_pasta(path.parent)
        # o pacote antigo deste mesmo vídeo só conta se ele já tem endereço no YouTube
        rows += [r for r in found if r.get("endereco") or not path.is_relative_to(own)]
    with tempfile.TemporaryDirectory() as temp:
        known = Path(temp) / "conhecidos.json"
        known.write_text(json.dumps({"ja_postados": rows}), encoding="utf-8")
        if postagem.repetidos(data, sha, folder, None, [known]):
            raise Parou("este vídeo já tem pacote aprovado ou endereço no canal, pelo que está guardado no AVP")


def _cerca(text: str) -> str:
    fence = "`" * (max((len(m) for m in re.findall("`+", text)), default=0) + 3)
    return f"{fence}text\n{text.strip()}\n{fence}"


def _linha(text: object) -> str:
    return re.sub(r"([\\`*_{}\[\]<>#|!])", r"\\\1", " ".join(str(text).split()))


def quadro_do_reel(reel: tuple[Path, str] | None, horario: str, pasta: str) -> str:
    if not reel:
        return "Este vídeo não tem Reel. Nada vai para Instagram, Facebook ou TikTok."
    when = divulgar.quando(horario).astimezone(publish.BRASILIA)
    return (f"**{when:%d/%m/%Y, às %H:%M}**, em Brasília, pelo Buffer, se o vídeo entrar certo no YouTube. Vai para **Instagram, Facebook e TikTok**, nas contas ligadas no Buffer. Aviso de IA do Instagram e do TikTok: sim; no Facebook, só o do texto. "
            f"[Ver o Reel](https://github.com/{AVP}/blob/main/{pasta}/{divulgar.VIDEO})\n\n{_cerca(reel[1])}")


def pagina(inner: Path, texts: str, pasta: str, nota: str, incomodou: str, reel: tuple[Path, str] | None = None) -> str:
    """A conferência em Markdown: o GitHub mostra a página inteira, com imagens, sem baixar nada."""
    pack, data = (json.loads((inner / n).read_text(encoding="utf-8")) for n in ("pacote.json", "video.json"))
    shots = sorted(p.name for p in (inner / "imagens").iterdir())

    def images(kind: str) -> str:
        return "\n".join(f'<img src="imagens/{n}" width="380" alt="{n}">' for n in shots if n.startswith(kind + "-"))

    facts = "\n".join(f"- {_linha(f['afirmacao'])}\n" + "\n".join(f"  - {_linha(s['nome'])}: <{s['endereco']}>" for s in f["fontes"]) for f in data["fatos"])
    when = datetime.fromisoformat(pack["horario_sugerido"]).astimezone(publish.BRASILIA)
    video = f"https://github.com/{AVP}/blob/main/{pasta}/{data['arquivos']['video']}".replace(" ", "%20")
    return f"""# Conferir antes do Approve

**Código do pacote: `{LUGAR_DO_CODIGO}`.** Ele precisa ser igual ao da tela do Approve. Nada foi enviado.

O Approve vale como "sim" às seis perguntas, como o seu APROVO e como autorização do Reel, se houver um no fim desta página. Se uma resposta for não, clique em **Reject**.

| | |
| --- | --- |
| Título | {_linha(pack['titulo_escolhido'])} |
| Canal | {_linha(data['canal'])} |
| Fica público em | **{when:%d/%m/%Y, às %H:%M}**, em Brasília. Antes disso, privado |
| Feito para crianças | {'Sim' if pack['infantil'] else 'Não'} |
| Aviso de IA | {'Sim' if pack['aviso_ia'] else 'Não'} |

## 1. A sua nota é {_linha(nota)}?

O que mais incomodou: {_linha(incomodou) or 'nada anotado'}. [Ver o vídeo]({video})

## 2. Aceita esta capa?

<img src="capa-1.jpg" width="640" alt="Capa escolhida">

## 3. Os olhos estão certos, no vídeo e na capa?

{images('olhos')}

## 4. O personagem tem oito braços, no vídeo e na capa?

{images('bracos')}

Capas ampliadas:

{images('capas')}

## 5. As fontes dizem isto?

{facts}

## 6. Aceita o dia e a hora?

{when:%d/%m/%Y, às %H:%M}, em Brasília.

## Textos que vão para o YouTube

{_cerca(texts)}

A legenda do pacote sobe junto, se a chave do canal permitir. Se não, o registro de envios avisa para subir à mão no YouTube Studio.

## Reel no Instagram, no Facebook e no TikTok

{quadro_do_reel(reel, pack['horario_sugerido'], pasta)}
"""


def _codigo(page: Path, folder: Path) -> str:
    """Impressão digital de tudo que a página mostra e de todos os arquivos da pasta do vídeo."""
    rows = [[f"{kind}/{p.relative_to(base).as_posix()}", sha256_file(p)] for kind, base in (("pagina", page), ("video", folder))
            for p in sorted(base.rglob("*")) if p.is_file()]
    return hashlib.sha256(json.dumps(sorted(rows)).encode()).hexdigest()[:16]


def previa(avp: Path, pasta: str, saida: Path) -> str:
    """Monta a conferência em `saida`, uma pasta nova, e devolve o código. Não aprova e não envia."""
    folder = pasta_do_video(avp, pasta)
    pasta = folder.relative_to(avp).as_posix()
    nota, incomodou = ler_nota(folder)
    envio.conferir_data(postagem.ler(folder)["horario"], relogio())
    repetido(avp, folder)
    reel = divulgar.ler(folder)
    saida.mkdir()
    with tempfile.TemporaryDirectory(prefix="biblr-previa-") as temp:
        place = Path(temp)
        rodar_postar([str(folder), "--previa", temp], place, respostas(nota, incomodou))
        ready = _unica(place, "AINDA-NAO-POSTAR")
        inner = ready / "nao-mexer"
        shutil.copytree(inner / "imagens", saida / "imagens")
        shutil.copyfile(inner / "capa-1.jpg", saida / "capa-1.jpg")
        pack = json.loads((inner / "pacote.json").read_text(encoding="utf-8"))
        (saida / "pedido.json").write_text(json.dumps({"pasta": pasta, "pacote": {k: v for k, v in pack.items() if k not in ("pendencias", "aprovado_em")}},
                                                      ensure_ascii=False, indent=1, sort_keys=True), encoding="utf-8")
        text = pagina(inner, (ready / "2-textos.txt").read_text(encoding="utf-8-sig"), pasta, nota, incomodou, reel)
        (saida / "README.md").write_text(text, encoding="utf-8")
    code = _codigo(saida, folder)
    (saida / "README.md").write_text(text.replace(LUGAR_DO_CODIGO, code), encoding="utf-8")
    return code


def git(chave: str, *args: str) -> None:
    """A chave vai pelo ambiente do git: não aparece em comando, endereço nem arquivo."""
    env = {**os.environ, "GIT_TERMINAL_PROMPT": "0", "GIT_LFS_SKIP_SMUDGE": "1"}
    if chave:
        secret = base64.b64encode(f"x-access-token:{chave}".encode()).decode()
        env |= {"GIT_CONFIG_COUNT": "1", "GIT_CONFIG_KEY_0": "http.https://github.com/.extraheader", "GIT_CONFIG_VALUE_0": f"AUTHORIZATION: basic {secret}"}
    done = subprocess.run(["git", *args], env=env, stdin=subprocess.DEVNULL, capture_output=True, timeout=600)
    if done.returncode:
        raise Parou("não consegui ler o AVP: a conferência não existe, ou a chave de leitura venceu")


def buscar(chave: str, codigo: str, work: Path) -> tuple[Path, Path, str]:
    """(AVP na main de agora, página que o Founder viu, pasta do vídeo). Só baixa a pasta do vídeo e as fichas."""
    seen, avp = work / "vista", work / "avp"
    git(chave, "clone", "-q", "--depth", "1", "--single-branch", "--branch", f"conferencia/{codigo}", origem(), str(seen))
    shutil.rmtree(seen / ".git")
    try:
        pasta = json.loads((seen / "pedido.json").read_text(encoding="utf-8"))["pasta"]
    except (OSError, ValueError, KeyError, TypeError) as exc:
        raise Parou("a página de conferência está incompleta") from exc
    if not isinstance(pasta, str) or not pasta.startswith(VIDEOS) or re.search(r"[*?\[\]!\\\n]", pasta):
        raise Parou("a pasta do vídeo na conferência não é válida")
    git(chave, "clone", "-q", "--depth", "1", "--single-branch", "--branch", "main", "--filter=blob:none", "--no-checkout", origem(), str(avp))
    git(chave, "-C", str(avp), "sparse-checkout", "set", "--no-cone", f"/{pasta}/", f"/{VIDEOS}**/ficha.json", f"/{VIDEOS}**/pacote.json")
    git(chave, "-C", str(avp), "checkout", "-q", "main")
    return avp, seen, pasta


def _conteudo(folder: Path) -> dict[str, str]:
    return {p.relative_to(folder).as_posix(): sha256_file(p) for p in folder.rglob("*") if p.is_file()}


def preparar_envio(chave: str, codigo: str, work: Path) -> tuple[Path, dict, tuple[Path, str] | None]:
    """Refaz tudo a partir da main e compara com o que foi visto. Devolve a pasta POSTAR aprovada, o ensaio dela e o Reel, se houver."""
    avp, seen, pasta = buscar(chave, codigo, work)
    again = work / "refeita"
    if previa(avp, pasta, again) != codigo or _conteudo(again) != _conteudo(seen):
        raise Parou("o pacote mudou depois da página que você viu. Prepare de novo e confira a página nova")
    place = work / "pronto"
    place.mkdir()
    folder = pasta_do_video(avp, pasta)
    rodar_postar([str(folder)], place, respostas(*ler_nota(folder)))
    ready = _unica(place, "POSTAR")
    plan = json.loads((ready / "nao-mexer" / "ensaio.json").read_text(encoding="utf-8"))
    pack = json.loads((ready / "nao-mexer" / "pacote.json").read_text(encoding="utf-8"))
    told = json.loads((seen / "pedido.json").read_text(encoding="utf-8"))["pacote"]
    if plan["situacao"] != "PRONTO" or {k: pack.get(k) for k in told} != told or sha256_file(ready / "3-capa.jpg") != sha256_file(seen / "capa-1.jpg"):
        raise Parou("o pacote final não é igual ao da página que você viu")
    if sha256_file(ready / "1-video.mp4") != plan["video_sha256"]:
        raise Parou("o vídeo do pacote final não confere")
    return ready, plan, divulgar.ler(folder)


def _resumo(text: str) -> None:
    if path := os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(path, "a", encoding="utf-8") as file:
            file.write(text + "\n")


def conferir(codigo: str) -> int:
    """Antes do Approve, sem chave nenhuma do AVP nem do Google. Deixa o link da página na tela da execução."""
    try:
        if not CODIGO.fullmatch(codigo) or os.environ.get("GITHUB_REF") != "refs/heads/main" or not publish.envio_ligado():
            raise Parou("pedido inválido ou envio desligado")
        envio.conferir_ambiente(envio.GitHub(os.environ["GITHUB_REPOSITORY"], os.environ["GH_TOKEN"], envio.pedir))
    except Exception:  # noqa: BLE001 - a tela é pública: nenhum detalhe sai
        print("parou")
        return 1
    _resumo(f"## Pacote `{codigo}`\n\n### [Abra a página de conferência antes do Approve](https://github.com/{AVP}/blob/conferencia/{codigo}/README.md)\n\n"
            "O código da página precisa ser igual a este. Algo errado: **Reject**.")
    print(f"{codigo}: deu certo")
    return 0


def agendar_reel(record: envio.Registro, chave: str, reel: tuple[Path, str], plan: dict, codigo: str, wrong: list[str]) -> tuple[bool, str]:
    """Depois do YouTube. O que acontece aqui não desfaz nem repete o vídeo, que já está lá."""
    try:
        if any(not w.startswith(("a capa não entrou", "a legenda não entrou", "não consegui anotar")) for w in wrong):
            raise Parou("o vídeo não ficou certo no YouTube")
        if not chave:
            raise Parou(f"falta a chave {divulgar.CHAVE} no ambiente {envio.AMBIENTE}")
        when, done, bad = divulgar.agendar(envio.pedir, record, chave, reel, plan["metadata"]["status"]["publishAt"], plan["video_sha256"], codigo, relogio())
        said = f". Reel agendado para {when.astimezone(publish.BRASILIA):%d/%m/%Y %H:%M}: {', '.join(done)}" if done else ""
        return not bad, said + (f". REEL NÃO CONFIRMADO: {'; '.join(bad)}" if bad else "")
    except Parou as error:
        return False, f". REEL NÃO CONFIRMADO: {error}"
    except Exception as error:  # noqa: BLE001
        return False, f". REEL NÃO CONFIRMADO: erro inesperado ({type(error).__name__}); confira a fila do Buffer"


def enviar(codigo: str) -> int:
    """Depois do Approve. Na tela, só o código e a situação."""
    keys = {name: os.environ.pop(name, "") for name in CHAVES}      # o FFmpeg e o git não herdam chave
    buffer = os.environ.pop(divulgar.CHAVE, "")      # opcional: sem ela, o vídeo sai igual e o registro avisa
    record, captioned, wrong, reel_ok, reel_said = None, False, ["algo deu errado antes do envio"], True, ""
    with mudo():
        try:
            if not CODIGO.fullmatch(codigo) or not all(keys.values()) or os.environ.get("GITHUB_REF") != "refs/heads/main":
                raise Parou("pedido inválido, ou falta uma chave no ambiente")
            github = envio.GitHub(os.environ["GITHUB_REPOSITORY"], keys["GH_TOKEN"], envio.pedir)
            envio.conferir_approve(github, os.environ["GITHUB_RUN_ID"], os.environ["GITHUB_REPOSITORY_OWNER"])
            if not publish.envio_ligado():
                raise Parou(f"o envio está desligado ({publish.INTERRUPTOR})")
            record = envio.Registro(github, FLUXO)
            record.abrir()
            with tempfile.TemporaryDirectory(prefix="biblr-envio-") as temp:
                ready, plan, reel = preparar_envio(keys["AVP_LEITURA"], codigo, Path(temp))
                wrong, captioned = envio.enviar(envio.pedir, record, (keys["YT_CLIENT_ID"], keys["YT_CLIENT_SECRET"], keys["YT_REFRESH_TOKEN"]),
                                     ready / "1-video.mp4", ready / "3-capa.jpg", ready / "4-legendas.srt", plan["video_sha256"], plan["metadata"], plan["canal"], codigo, relogio)
                if reel:
                    reel_ok, reel_said = agendar_reel(record, buffer, reel, plan, codigo, wrong)
        except (Parou, postagem.Parou) as error:
            wrong = [str(error)]
        except Exception as error:  # noqa: BLE001 - nem o tipo do erro vai para a tela
            wrong = [f"erro inesperado ({type(error).__name__}). Confira o YouTube Studio antes de tentar de novo"]
        said = "PAROU: " + "; ".join(wrong) if wrong else f"DEU CERTO: privado e agendado. {'A legenda subiu junto' if captioned else 'Falta a legenda: ' + envio.LEGENDA_A_MAO}"
        said += reel_said
        if record:
            with contextlib.suppress(Exception):
                record.dizer(f"Última execução, pacote `{codigo}`, {relogio().astimezone(publish.BRASILIA):%d/%m/%Y %H:%M}. {said}.")
    print(f"{codigo if CODIGO.fullmatch(codigo) else 'pedido'}: {'deu certo' if reel_ok and not wrong else 'parou'}")
    return 0 if reel_ok and not wrong else 1


def main(argv: list[str]) -> int:
    if len(argv) == 4 and argv[0] == "previa":
        try:
            print(f"codigo={previa(Path(argv[1]).resolve(), argv[2].strip().rstrip('/'), Path(argv[3]))}")
            return 0
        except (Parou, postagem.Parou) as error:
            print(f"PAROU: {error}", file=sys.stderr)
            return 1
    if len(argv) == 2 and argv[0] in ("conferir", "enviar"):
        return {"conferir": conferir, "enviar": enviar}[argv[0]](argv[1])
    print(__doc__, file=sys.stderr)
    return 2


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
