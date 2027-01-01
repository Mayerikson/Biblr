"""MVP13, tarefa 4: envio de um pacote aprovado ao YouTube e registro contra repetição. Escopo: docs/produto/MVP13-PUBLICACAO.md

Só a biblioteca padrão: nenhum pacote de terceiros fala com a rede nem recebe chave. Toda chamada passa por `pedir`, que os testes trocam.
As mensagens de Parou são privadas: vão para o rascunho do registro, nunca para a tela, que é pública no Biblr.
"""
from __future__ import annotations

import hashlib
import json
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Callable

from . import publish

API = "https://api.github.com"
GOOGLE = "https://www.googleapis.com"
AMBIENTE = "youtube-envio"
REGISTRO = "registro-de-envios"
# Agendar no passado publica na hora (documentação de status.publishAt). O envio tem limite de 30 min no fluxo; a folga é o dobro.
FOLGA = timedelta(minutes=60)
# Pedida pelo Founder em 01/01/2027, para a legenda subir sozinha. Também deixaria editar e apagar: aqui ela só abre `enviar_legenda`,
# e a chave só existe na etapa depois do Approve. Sem ela, tudo funciona igual e a legenda sobe à mão.
PERMISSAO_LEGENDA = "https://www.googleapis.com/auth/youtube.force-ssl"
LEGENDA_A_MAO = "suba a legenda à mão no YouTube Studio"
MAX_CAPA = 50 * 1024 * 1024
Pedir = Callable[..., tuple[int, dict, bytes]]


class Parou(Exception):
    """Nada foi enviado."""


class Incerto(Parou):
    """O vídeo pode ter chegado. Nunca se tenta de novo sozinho."""


def pedir(metodo: str, url: str, cabecalhos: dict, corpo: object = None, limite: int = 60) -> tuple[int, dict, bytes]:
    """(situação, cabeçalhos em minúsculas, corpo). Erro HTTP volta como situação; queda de rede levanta OSError."""
    request = urllib.request.Request(url, data=corpo, headers=cabecalhos, method=metodo)
    try:
        with urllib.request.urlopen(request, timeout=limite) as answer:
            return answer.status, {k.lower(): v for k, v in answer.headers.items()}, answer.read()
    except urllib.error.HTTPError as error:
        return error.code, {k.lower(): v for k, v in error.headers.items()}, error.read()


def _json(body: bytes) -> object:
    try:
        return json.loads(body)
    except ValueError as exc:
        raise Parou("um serviço respondeu algo que não entendi") from exc


def conferir_data(quando: object, agora: datetime) -> datetime:
    """Data com fuso e com folga. Sem isso, o YouTube publicaria na hora."""
    try:
        when = datetime.fromisoformat(str(quando).replace("Z", "+00:00"))
    except ValueError as exc:
        raise Parou("a data do pacote não está escrita do jeito certo") from exc
    if when.tzinfo is None:
        raise Parou("a data do pacote está sem fuso")
    if when < agora + FOLGA:
        raise Parou("a data do pacote já passou, ou falta menos de uma hora. Nada sai na hora: escolha outra data e prepare de novo")
    return when


class GitHub:
    def __init__(self, repositorio: str, chave: str, pedir: Pedir):
        self.base, self.chave, self.pedir = f"{API}/repos/{repositorio}", chave, pedir

    def __call__(self, metodo: str, caminho: str, dados: object = None) -> tuple[int, object]:
        url = caminho if caminho.startswith("https://") else self.base + caminho
        body = json.dumps(dados, ensure_ascii=False).encode() if dados is not None else None
        code, _, answer = self.pedir(metodo, url, {"Authorization": f"Bearer {self.chave}", "Accept": "application/vnd.github+json",
                                                  "X-GitHub-Api-Version": "2022-11-28", "Content-Type": "application/json"}, body)
        return code, _json(answer) if answer else None

    def ler(self, caminho: str) -> object:
        code, data = self("GET", caminho)
        if code != 200:
            raise Parou(f"o GitHub não deixou ler uma informação necessária (erro {code})")
        return data

    def lista(self, caminho: str) -> list[dict]:
        out: list[dict] = []
        for page in range(1, 101):
            rows = self.ler(f"{caminho}?per_page=100&page={page}")
            out += rows
            if len(rows) < 100:
                return out
        raise Parou("lista grande demais no GitHub")


def conferir_ambiente(github: GitHub) -> None:
    """Antes de pedir o Approve: sem a trava no GitHub, o envio nem espera. Por isso a falta dela para tudo."""
    data = github.ler(f"/environments/{AMBIENTE}")
    rules = data.get("protection_rules") or []
    if not any(r.get("type") == "required_reviewers" and r.get("reviewers") for r in rules):
        raise Parou("o ambiente não pede a sua aprovação")
    if data.get("can_admins_bypass") is not False:
        raise Parou("o ambiente deixa o administrador pular a aprovação")
    if not (data.get("deployment_branch_policy") or {}).get("custom_branch_policies"):
        raise Parou("o ambiente não está limitado à main")
    names = [p.get("name") for p in github.ler(f"/environments/{AMBIENTE}/deployment-branch-policies")["branch_policies"]]
    if names != ["main"]:
        raise Parou("o ambiente aceita outra ramificação além da main")


def conferir_approve(github: GitHub, execucao: str, dono: str) -> None:
    """O clique aconteceu nesta execução. Prova a conta, não a pessoa: veja "Quem aprova" no guia."""
    for row in github.ler(f"/actions/runs/{execucao}/approvals"):
        if (row.get("state") == "approved" and (row.get("user") or {}).get("login") == dono
                and any(e.get("name") == AMBIENTE for e in row.get("environments") or [])):
            return
    raise Parou("não achei o seu Approve nesta execução")


class Registro:
    """Um rascunho de Release no Biblr, que só quem grava no repositório vê. Guarda códigos e o endereço do vídeo, nunca o vídeo.

    Cada marca é um anexo com nome próprio. O GitHub recusa dois anexos com o mesmo nome: é isso que impede a repetição,
    mesmo com duas execuções ao mesmo tempo. Nenhuma marca é apagada por código.
    """

    def __init__(self, github: GitHub, fluxo: str):
        self.github, self.fluxo, self.release = github, fluxo, None

    def _achar(self) -> dict | None:
        found = [r for r in self.github.lista("/releases") if r.get("name") == REGISTRO]
        if len(found) > 1 or any(not r.get("draft") for r in found):
            raise Parou("o registro de envios está repetido ou foi publicado; sem ele certo, não envio")
        return found[0] if found else None

    def abrir(self) -> None:
        if self.release:
            return
        self.release = self._achar()
        if self.release:
            return
        done = self.github.ler(f"/actions/workflows/{self.fluxo}/runs?status=success&per_page=1")
        if done["total_count"]:
            raise Parou("já houve envio, mas o registro sumiu. Sem ele, não sei o que é repetido")
        code, made = self.github("POST", "/releases", {"tag_name": REGISTRO, "name": REGISTRO, "draft": True, "body": "Não apague e não publique."})
        if code != 201 or not made.get("draft"):
            raise Parou("não consegui criar o registro de envios")
        self.release = made
        self._achar()      # duas execuções ao mesmo tempo criariam dois: nesse caso, para

    @staticmethod
    def marcas(sha: str, titulo: str, agora: datetime) -> dict[str, str]:
        name = " ".join(titulo.casefold().split())
        return {f"dia-{agora.astimezone(publish.BRASILIA):%Y-%m-%d}.json": "já houve envio ou tentativa hoje; o limite é um por dia",
                f"video-{sha}.json": "este mesmo arquivo já foi enviado, ou houve uma tentativa",
                f"titulo-{hashlib.sha256(name.encode()).hexdigest()[:32]}.json": "já houve envio ou tentativa com este título"}

    def conferir(self, marcas: dict[str, str]) -> None:
        have = {a["name"] for a in self.github.lista(f"/releases/{self.release['id']}/assets")}
        for name, why in marcas.items():
            if name in have:
                raise Parou(why)

    def _gravar(self, name: str, data: dict) -> int:
        url = self.release["upload_url"].split("{")[0]
        if not url.startswith("https://uploads.github.com/"):
            raise Parou("endereço do registro fora do esperado")
        return self.github("POST", f"{url}?name={urllib.parse.quote(name)}", data)[0]

    def reservar(self, marcas: dict[str, str], dados: dict) -> None:
        """Antes do vídeo. Tentativa que falha continua marcada: na dúvida, não se envia de novo."""
        for name, why in marcas.items():
            code = self._gravar(name, dados)
            if code == 422:
                raise Parou(why)
            if code != 201:
                raise Parou("não consegui gravar o registro; nada foi enviado")

    def anotar(self, sha: str, dados: dict) -> bool:
        return self._gravar(f"enviado-{sha}.json", dados) == 201

    def dizer(self, texto: str) -> None:
        """O motivo em português, só no rascunho."""
        if self.release:
            self.github("PATCH", f"/releases/{self.release['id']}", {"draft": True, "body": f"Não apague e não publique.\n\n{texto}"})


def entrar(pedir: Pedir, cliente: str, segredo: str, renovacao: str, *aceitas: set[str]) -> tuple[str, set[str]]:
    """Chave de uma hora e o que ela pode. Recusa se não for exatamente um dos conjuntos combinados."""
    body = urllib.parse.urlencode({"client_id": cliente, "client_secret": segredo, "refresh_token": renovacao, "grant_type": "refresh_token"}).encode()
    code, _, answer = pedir("POST", "https://oauth2.googleapis.com/token", {"Content-Type": "application/x-www-form-urlencoded"}, body)
    if code != 200:
        raise Parou("o Google não aceitou a chave: ela venceu, foi desligada ou está errada")
    data = _json(answer)
    can = set(str(data.get("scope") or "").split())
    if can not in aceitas:
        raise Parou("a chave do Google não tem exatamente a permissão combinada. Remova o acesso e autorize de novo")
    return data["access_token"], can


def abrir_envio(pedir: Pedir, chave: str, video: Path, dados: dict) -> str:
    """Endereço do envio. Até aqui, nenhum vídeo existe no canal."""
    body = json.dumps(dados, ensure_ascii=False).encode()
    code, headers, _ = pedir("POST", f"{GOOGLE}/upload/youtube/v3/videos?uploadType=resumable&part=snippet,status",
                             {"Authorization": f"Bearer {chave}", "Content-Type": "application/json; charset=UTF-8",
                              "X-Upload-Content-Length": str(video.stat().st_size), "X-Upload-Content-Type": "video/mp4"}, body)
    where = headers.get("location", "")
    if code != 200 or not where.startswith(f"{GOOGLE}/upload/youtube/v3/videos?"):
        raise Parou(f"o YouTube recusou o pedido (erro {code}); nenhum vídeo foi enviado")
    return where


def enviar_video(pedir: Pedir, chave: str, endereco: str, video: Path) -> dict:
    """Uma tentativa só. Qualquer coisa diferente de um sim claro é incerta."""
    try:
        with video.open("rb") as file:
            code, _, answer = pedir("PUT", endereco, {"Authorization": f"Bearer {chave}", "Content-Type": "video/mp4",
                                                      "Content-Length": str(video.stat().st_size)}, file, 1500)
        data = json.loads(answer) if code in (200, 201) else {}
        if isinstance(data.get("id"), str) and data["id"]:
            return data
    except Exception:  # noqa: BLE001 - queda de qualquer tipo no meio do envio tem o mesmo tratamento
        pass
    raise Incerto("o envio caiu no meio. O vídeo pode ter chegado: confira em Conteúdo, no YouTube Studio. Não será enviado de novo")


def conferir_recebido(data: dict, dados: dict, canal: str) -> list[str]:
    """O que o YouTube diz que guardou, contra o que foi pedido."""
    out, status = [], data.get("status") or {}
    if status.get("privacyStatus") != "private":
        out.append("o vídeo NÃO ficou privado")
    try:
        same = datetime.fromisoformat(status["publishAt"].replace("Z", "+00:00")) == datetime.fromisoformat(dados["status"]["publishAt"].replace("Z", "+00:00"))
    except (KeyError, ValueError, AttributeError):
        same = False
    if not same:
        out.append("a data agendada não é a do pacote")
    if " ".join(str((data.get("snippet") or {}).get("channelTitle")).casefold().split()) != " ".join(canal.casefold().split()):
        out.append("o canal não é o do pacote")
    return out


def enviar_capa(pedir: Pedir, chave: str, video_id: str, capa: Path) -> bool:
    try:
        code, _, _ = pedir("POST", f"{GOOGLE}/upload/youtube/v3/thumbnails/set?uploadType=media&videoId={urllib.parse.quote(video_id)}",
                           {"Authorization": f"Bearer {chave}", "Content-Type": "image/jpeg"}, capa.read_bytes(), 120)
        return code == 200
    except OSError:
        return False


def enviar_legenda(pedir: Pedir, chave: str, video_id: str, legenda: Path, idioma: str) -> bool:
    """Uma faixa nova, publicada junto do vídeo. Não troca nem apaga faixa que já exista."""
    try:
        text = legenda.read_bytes()
        mark = f"biblr-{hashlib.sha256(text).hexdigest()}"
        about = json.dumps({"snippet": {"videoId": video_id, "language": idioma, "name": "", "isDraft": False}}).encode()
        body = (f"--{mark}\r\nContent-Type: application/json; charset=UTF-8\r\n\r\n".encode() + about
                + f"\r\n--{mark}\r\nContent-Type: application/octet-stream\r\n\r\n".encode() + text + f"\r\n--{mark}--\r\n".encode())
        code, _, _ = pedir("POST", f"{GOOGLE}/upload/youtube/v3/captions?uploadType=multipart&part=snippet",
                           {"Authorization": f"Bearer {chave}", "Content-Type": f"multipart/related; boundary={mark}"}, body, 120)
        return code == 200
    except OSError:
        return False


def enviar(pedir: Pedir, registro: Registro, google: tuple[str, str, str], video: Path, capa: Path, legenda: Path, sha: str, dados: dict, canal: str,
           codigo: str, relogio: Callable[[], datetime] = lambda: datetime.now(timezone.utc)) -> tuple[list[str], bool]:
    """Confere, marca, envia e confere de novo. Devolve o que deu errado e se a legenda subiu; levanta Parou ou Incerto."""
    if dados["status"].get("privacyStatus") != "private" or not dados["status"].get("publishAt"):
        raise Parou("o pacote não está privado e agendado")
    if not publish.envio_ligado():
        raise Parou(f"o envio está desligado ({publish.INTERRUPTOR})")
    if capa.stat().st_size > MAX_CAPA:
        raise Parou("a capa é grande demais para o YouTube")
    now = relogio()
    conferir_data(dados["status"]["publishAt"], now)
    registro.abrir()
    marks = registro.marcas(sha, dados["snippet"]["title"], now)
    registro.conferir(marks)
    key, can = entrar(pedir, *google, set(publish.PERMISSOES), {*publish.PERMISSOES, PERMISSAO_LEGENDA})
    where = abrir_envio(pedir, key, video, dados)
    registro.reservar(marks, {"codigo": codigo, "em": now.isoformat(timespec="seconds")})
    conferir_data(dados["status"]["publishAt"], relogio())
    got = enviar_video(pedir, key, where, video)
    wrong = conferir_recebido(got, dados, canal)
    try:
        noted = registro.anotar(sha, {"codigo": codigo, "endereco": f"https://youtu.be/{got['id']}", "em": relogio().isoformat(timespec="seconds")})
    except (Parou, OSError):
        noted = False      # a marca de antes do envio já impede a repetição
    if not enviar_capa(pedir, key, got["id"], capa):
        wrong.append("a capa não entrou: coloque à mão")
    captioned = PERMISSAO_LEGENDA in can and enviar_legenda(pedir, key, got["id"], legenda, dados["snippet"].get("defaultLanguage") or "pt-BR")
    if PERMISSAO_LEGENDA in can and not captioned:
        wrong.append(f"a legenda não entrou: {LEGENDA_A_MAO}")
    if not noted:
        wrong.append("não consegui anotar o endereço do vídeo no registro")
    return wrong, captioned
