"""Lê os números do canal pela API do YouTube, só leitura (MVP13, tarefa 4). Roda no AVP, que é privado.

python scripts/numeros.py

Guarda a leitura no rascunho "numeros-do-canal" do repositório privado, sempre por cima da anterior: a regra do YouTube manda renovar ou apagar
dado da API em 30 dias. Não mistura com resultados.json, que vem do arquivo do Studio. O que a API não informa fica "não informado", nunca zero.
"""
from __future__ import annotations

import os
import sys
import urllib.parse
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from vbp import envio, resultados  # noqa: E402
from vbp.envio import Parou  # noqa: E402

PERMISSOES = {"https://www.googleapis.com/auth/yt-analytics.readonly", "https://www.googleapis.com/auth/youtube.readonly"}
RASCUNHO = "numeros-do-canal"
MAX_VIDEOS = 50
MEDIDAS = {"views": "Views", "engagedViews": "Engajadas", "averageViewPercentage": "Retenção média (%)", "subscribersGained": "Inscritos ganhos",
           "likes": "Curtidas", "comments": "Comentários", "shares": "Compartilhamentos"}


def consultar(pedir: envio.Pedir, chave: str, url: str, **query: str) -> dict:
    code, _, answer = pedir("GET", f"{url}?{urllib.parse.urlencode(query)}", {"Authorization": f"Bearer {chave}"})
    if code != 200:
        raise Parou(f"o YouTube recusou a leitura (erro {code}). Confira se as duas APIs estão ativadas")
    return envio._json(answer)


def ler(pedir: envio.Pedir, chave: str, hoje: date) -> dict:
    """{"canal", "videos": [{"titulo", "publicado", "7d", "28d"}]}. Janela ainda aberta fica nula."""
    data = f"{envio.GOOGLE}/youtube/v3"
    mine = consultar(pedir, chave, f"{data}/channels", part="snippet,contentDetails", mine="true").get("items") or []
    if len(mine) != 1:
        raise Parou("a conta autorizada não tem um canal")
    uploads = mine[0]["contentDetails"]["relatedPlaylists"]["uploads"]
    rows = consultar(pedir, chave, f"{data}/playlistItems", part="contentDetails", playlistId=uploads, maxResults=str(MAX_VIDEOS)).get("items") or []
    ids = [r["contentDetails"]["videoId"] for r in rows]
    found = consultar(pedir, chave, f"{data}/videos", part="snippet,status", id=",".join(ids)).get("items") or [] if ids else []
    out = []
    for video in found:
        if video["status"]["privacyStatus"] != "public":
            continue
        start = datetime.fromisoformat(video["snippet"]["publishedAt"].replace("Z", "+00:00")).astimezone(resultados.PACIFICO).date()
        row = {"titulo": video["snippet"]["title"], "publicado": start}
        for name, days in resultados.JANELAS.items():
            end = start + timedelta(days=days - 1)
            row[name] = None
            if hoje < end + timedelta(days=resultados.DIAS_PARA_ASSENTAR):
                continue
            got = consultar(pedir, chave, "https://youtubeanalytics.googleapis.com/v2/reports", ids="channel==MINE", startDate=start.isoformat(),
                            endDate=end.isoformat(), metrics=",".join(MEDIDAS), filters=f"video=={video['id']}")
            names = [h["name"] for h in got.get("columnHeaders") or []]
            values = dict(zip(names, (got.get("rows") or [[]])[0]))
            row[name] = {k: values.get(k) for k in MEDIDAS}
        out.append(row)
    return {"canal": mine[0]["snippet"]["title"], "videos": out}


def _valor(value: object) -> str:
    return "não informado" if value is None else f"{value:.1f}".replace(".", ",") if isinstance(value, float) else str(value)


def texto(data: dict, agora: datetime) -> str:
    def clean(text: str) -> str:
        return " ".join(text.replace("|", "/").replace("<", "‹").replace("[", "(").replace("]", ")").split())

    parts = [f"Não publique este rascunho. Canal: {clean(data['canal'])}. Lido em {agora:%d/%m/%Y %H:%M} UTC.",
             "CTR e impressões da capa não saem por aqui: continuam no arquivo do YouTube Studio."]
    for name, days in resultados.JANELAS.items():
        rows = [v for v in data["videos"] if v[name]]
        parts.append(f"## {days} dias")
        if rows:
            parts.append("\n".join([f"| Vídeo | {' | '.join(MEDIDAS.values())} |", "| --- |" + " --- |" * len(MEDIDAS)]
                                   + [f"| {clean(v['titulo'])} | {' | '.join(_valor(v[name][k]) for k in MEDIDAS)} |" for v in rows]))
        waiting = sum(v[name] is None for v in data["videos"])
        parts.append(f"Ainda não fechou: {waiting} vídeo(s)." if waiting else "" if rows else "Nenhum vídeo público.")
    return "\n\n".join(p for p in parts if p)


def guardar(github: envio.GitHub, body: str) -> None:
    if github.ler("").get("private") is not True:
        raise Parou("este repositório não é privado; os números não foram guardados")
    found = [r for r in github.lista("/releases") if r.get("name") == RASCUNHO]
    if len(found) > 1 or any(not r["draft"] for r in found):
        raise Parou("o rascunho dos números está repetido ou foi publicado")
    values = {"tag_name": RASCUNHO, "name": RASCUNHO, "draft": True, "body": body}
    code, _ = github("PATCH", f"/releases/{found[0]['id']}", values) if found else github("POST", "/releases", values)
    if code not in (200, 201):
        raise Parou("não consegui guardar os números")


def main() -> int:
    """Na tela, só a situação: os números ficam no rascunho."""
    now = datetime.now(timezone.utc)
    try:
        google = [os.environ.get(k, "") for k in ("YT_CLIENT_ID", "YT_CLIENT_SECRET", "YT_REFRESH_TOKEN")]
        if not all(google):
            raise Parou("a leitura ainda não foi ligada")
        key, _ = envio.entrar(envio.pedir, *google, PERMISSOES)
        guardar(envio.GitHub(os.environ["GITHUB_REPOSITORY"], os.environ["GH_TOKEN"], envio.pedir),
                texto(ler(envio.pedir, key, now.astimezone(resultados.PACIFICO).date()), now))
    except Parou as error:
        print(f"parou: {error}")
        return 1
    except Exception as error:  # noqa: BLE001 - sem detalhe, que poderia ter número ou endereço com chave
        print(f"parou: erro inesperado ({type(error).__name__})")
        return 1
    print("deu certo")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
