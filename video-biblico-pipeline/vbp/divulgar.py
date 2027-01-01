"""Agenda no Buffer o Reel de um vídeo que acabou de entrar certo no YouTube. Guia: docs/produto/CONECTAR-O-CANAL.md

O Reel é opcional: `reel.mp4` e `reel.txt` na pasta do vídeo. Os dois aparecem na página de conferência, então o mesmo Approve vale
para eles. Só agenda: aqui não existe postar na hora, editar nem apagar. Uma tentativa por vídeo; na dúvida, não repete.
"""
from __future__ import annotations

import base64
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

from .envio import Parou, Pedir, Registro, conferir_data

API = "https://api.buffer.com"
ARQUIVOS = "https://uploads.buffer.com/uploads"
CHAVE = "BUFFER_CHAVE"
VIDEO, TEXTO = "reel.mp4", "reel.txt"
DEPOIS = timedelta(minutes=15)      # o vídeo já está público quando o Reel sai
MAX_TEXTO, MAX_VIDEO = 2200, 100_000_000      # limite da legenda do Instagram; acima disso o Buffer pede envio em partes
CONTA = "query { account { organizations { id } } }"
CANAIS = "query($org: OrganizationId!) { channels(input: {organizationId: $org}) { id service type isDisconnected isLocked isQueuePaused } }"
CRIAR = """mutation($input: CreatePostInput!) { createPost(input: $input) {
  ... on PostActionSuccess { post { id status dueAt } } ... on MutationError { message } } }"""


def ler(folder: Path) -> tuple[Path, str] | None:
    """O Reel da pasta do vídeo, ou nada. Pela metade, para."""
    video, text = folder / VIDEO, folder / TEXTO
    if not video.is_file() and not text.is_file():
        return None
    if not video.is_file() or not text.is_file():
        raise Parou(f"o Reel precisa dos dois arquivos: {VIDEO} e {TEXTO}")
    try:
        said = text.read_text(encoding="utf-8-sig").strip()
    except UnicodeDecodeError as exc:
        raise Parou(f"não consegui ler {TEXTO}") from exc
    if not said or len(said) > MAX_TEXTO:
        raise Parou(f"{TEXTO} precisa ter de 1 a {MAX_TEXTO} letras")
    if not 0 < video.stat().st_size <= MAX_VIDEO:
        raise Parou(f"{VIDEO} está vazio ou passa de 100 MB")
    return video, said


def quando(publicacao: object) -> datetime:
    return datetime.fromisoformat(str(publicacao).replace("Z", "+00:00")) + DEPOIS


def _perguntar(pedir: Pedir, chave: str, consulta: str, **variaveis: object) -> dict:
    body = json.dumps({"query": consulta, "variables": variaveis}, ensure_ascii=False).encode()
    code, _, answer = pedir("POST", API, {"Authorization": f"Bearer {chave}", "Content-Type": "application/json"}, body)
    try:
        data = json.loads(answer)
    except ValueError:
        data = {}
    if code != 200 or data.get("errors") or not isinstance(data.get("data"), dict):
        raise Parou("o Buffer não aceitou a chave ou o pedido")
    return data["data"]


def achar_instagram(pedir: Pedir, chave: str) -> tuple[str, str]:
    """(organização, canal). Com mais de um Instagram, não adivinha."""
    found = []
    for org in _perguntar(pedir, chave, CONTA)["account"]["organizations"]:
        found += [(org["id"], c) for c in _perguntar(pedir, chave, CANAIS, org=org["id"])["channels"] if c["service"] == "instagram"]
    if len(found) != 1:
        raise Parou(f"esperava um Instagram no Buffer e achei {len(found)}")
    org, channel = found[0]
    if channel["isDisconnected"] or channel["isLocked"] or channel["isQueuePaused"]:
        raise Parou("o Instagram está desconectado, travado ou pausado no Buffer")
    if channel["type"] == "profile":
        raise Parou("o Instagram virou conta pessoal, e o Buffer só posta sozinho em conta profissional")
    return org, channel["id"]


def subir(pedir: Pedir, chave: str, org: str, video: Path) -> str:
    def b64(text: str) -> str:
        return base64.b64encode(text.encode()).decode()
    code, _, answer = pedir("POST", ARQUIVOS, {"Authorization": f"Bearer {chave}", "Tus-Resumable": "1.0.0", "Content-Type": "application/offset+octet-stream",
                                               "Upload-Length": str(video.stat().st_size),
                                               "Upload-Metadata": f"filename {b64(VIDEO)},organizationId {b64(org)}"}, video.read_bytes(), 300)
    try:
        data = json.loads(answer) if code == 201 else {}
    except ValueError:
        data = {}
    if data.get("status") != "ready" or not data.get("id"):
        raise Parou(f"o Buffer não recebeu o vídeo do Reel (erro {code})")
    return data["id"]


def agendar(pedir: Pedir, registro: Registro, chave: str, reel: tuple[Path, str], publicacao: str, sha: str, codigo: str, agora: datetime) -> datetime:
    """Devolve a hora em que o Reel sai. Levanta Parou se não ficou agendado do jeito pedido."""
    when = quando(publicacao)
    conferir_data(when.isoformat(), agora)
    org, channel = achar_instagram(pedir, chave)
    asset = subir(pedir, chave, org, reel[0])
    registro.reservar({f"reel-{sha}.json": "o Reel deste vídeo já foi agendado, ou houve uma tentativa"}, {"codigo": codigo, "em": agora.isoformat(timespec="seconds")})
    try:
        got = _perguntar(pedir, chave, CRIAR, input={
            "channelId": channel, "text": reel[1], "schedulingType": "automatic", "mode": "customScheduled",
            "dueAt": when.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.000Z"), "assets": [{"video": {"id": asset}}],
            "metadata": {"instagram": {"type": "reel", "shouldShareToFeed": True, "isAiGenerated": True}}})["createPost"]
    except OSError as exc:
        raise Parou("a resposta do Buffer não chegou. O Reel pode ter entrado na fila: confira no Buffer") from exc
    post = got.get("post")
    if not post:
        raise Parou(f"o Buffer recusou o Reel: {str(got.get('message'))[:200]}")
    if post["status"] != "scheduled" or datetime.fromisoformat(post["dueAt"].replace("Z", "+00:00")) != when:
        raise Parou("o Reel entrou no Buffer de um jeito diferente do pedido: confira no Buffer")
    return when
