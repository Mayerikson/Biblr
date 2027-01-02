"""Agenda no Buffer, em cada rede ligada, o Reel de um vídeo que acabou de entrar certo no YouTube. Guia: docs/produto/CONECTAR-O-CANAL.md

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
MAX_TEXTO, MAX_VIDEO = 2200, 100_000_000      # limite do Instagram e do TikTok; acima disso o Buffer pede envio em partes
# rede no Buffer: (nome, o que ela pede no post, tipo de conta em que o Buffer não posta sozinho)
REDES = {
    "instagram": ("Instagram", {"type": "reel", "shouldShareToFeed": True, "isAiGenerated": True}, "profile"),
    "facebook": ("Facebook", {"type": "reel"}, "group"),      # sem campo de aviso de IA: o aviso vai no texto
    "tiktok": ("TikTok", {"isAiGenerated": True}, ""),
}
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


def achar_redes(pedir: Pedir, chave: str) -> tuple[str, dict[str, str], list[str]]:
    """(organização, {rede: canal}, problemas). Só as redes de `REDES`; com duas contas na mesma rede, não adivinha."""
    found: dict[str, list[tuple[str, dict]]] = {}
    for org in _perguntar(pedir, chave, CONTA)["account"]["organizations"]:
        for channel in _perguntar(pedir, chave, CANAIS, org=org["id"])["channels"]:
            if channel["service"] in REDES:
                found.setdefault(channel["service"], []).append((org["id"], channel))
    if len({org for items in found.values() for org, _ in items}) > 1:
        raise Parou("as contas estão em mais de uma organização do Buffer")
    good, wrong = {}, []
    for rede, (nome, _, recusado) in REDES.items():
        items = found.get(rede, [])
        if not items:
            continue      # rede que não está no Buffer não é erro; o registro diz em quais entrou
        channel = items[0][1]
        if len(items) > 1:
            wrong.append(f"{nome}: achei {len(items)} contas no Buffer e não escolho sozinho")
        elif channel["isDisconnected"] or channel["isLocked"] or channel["isQueuePaused"]:
            wrong.append(f"{nome}: desconectado, travado ou pausado no Buffer")
        elif channel["type"] == recusado:
            wrong.append(f"{nome}: o Buffer não posta sozinho neste tipo de conta")
        else:
            good[rede] = channel["id"]
    if not good:
        raise Parou("; ".join(wrong) or "não achei Instagram, Facebook nem TikTok no Buffer")
    return next(iter(found.values()))[0][0], good, wrong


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


def _criar(pedir: Pedir, chave: str, rede: str, channel: str, texto: str, asset: str, when: datetime) -> str:
    """Agenda em uma rede. Devolve o que deu errado, ou vazio."""
    try:
        got = _perguntar(pedir, chave, CRIAR, input={
            "channelId": channel, "text": texto, "schedulingType": "automatic", "mode": "customScheduled",
            "dueAt": when.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.000Z"), "assets": [{"video": {"id": asset}}],
            "metadata": {rede: REDES[rede][1]}})["createPost"]
        post = got.get("post")
        if not post:
            return f"o Buffer recusou o Reel: {str(got.get('message'))[:200]}"
        if post["status"] != "scheduled" or datetime.fromisoformat(post["dueAt"].replace("Z", "+00:00")) != when:
            return "o Reel entrou de um jeito diferente do pedido: confira no Buffer"
    except OSError:
        return "a resposta não chegou. O Reel pode ter entrado na fila: confira no Buffer"
    except Parou as error:
        return str(error)
    except Exception as error:  # noqa: BLE001 - resposta estranha em uma rede não pode calar as outras
        return f"resposta inesperada ({type(error).__name__}): confira no Buffer"
    return ""


def agendar(pedir: Pedir, registro: Registro, chave: str, reel: tuple[Path, str], publicacao: str, sha: str, codigo: str,
            agora: datetime) -> tuple[datetime, list[str], list[str]]:
    """(hora, redes em que entrou, problemas). Uma rede com problema não impede as outras."""
    when = quando(publicacao)
    conferir_data(when.isoformat(), agora)
    org, channels, wrong = achar_redes(pedir, chave)
    asset = subir(pedir, chave, org, reel[0])
    registro.reservar({f"reel-{sha}.json": "o Reel deste vídeo já foi agendado, ou houve uma tentativa"}, {"codigo": codigo, "em": agora.isoformat(timespec="seconds")})
    done = []
    for rede, channel in channels.items():
        if error := _criar(pedir, chave, rede, channel, reel[1], asset, when):
            wrong.append(f"{REDES[rede][0]}: {error}")
        else:
            done.append(REDES[rede][0])
    return when, done, wrong
