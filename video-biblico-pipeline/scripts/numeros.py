"""Lê os números do canal pela API do YouTube, só leitura (MVP13, tarefa 4). Roda no AVP, que é privado.

python scripts/numeros.py

Guarda a leitura no rascunho "numeros-do-canal" do repositório privado, sempre por cima da anterior: a regra do YouTube manda renovar ou apagar
dado da API em 30 dias. Não mistura com resultados.json, que vem do arquivo do Studio. O que a API não informa fica "não informado", nunca zero.
"""
from __future__ import annotations

import os
import re
import sys
import urllib.parse
from collections import Counter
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
RELATORIO = "https://youtubeanalytics.googleapis.com/v2/reports"
MINIMO_VIEWS = 100   # abaixo disso a retenção varia demais, diz a Ajuda do YouTube
PADRAO = 2           # remédio de quem ainda não tem números: começar pelo problema
# Os números são os da tabela portfolio/REMEDIOS-DE-RETENCAO.md, do AVP.
SINTOMAS = {2: "as pessoas saem até os 10 segundos", 3: "as pessoas passam do começo e saem até os 30 segundos", 4: "há uma queda brusca no meio",
            5: "as pessoas vão saindo aos poucos", 6: "as pessoas saem pouco antes do fim", 8: "a retenção está boa: falta motivo para voltar"}


def consultar(pedir: envio.Pedir, chave: str, url: str, **query: str) -> dict:
    code, _, answer = pedir("GET", f"{url}?{urllib.parse.urlencode(query)}", {"Authorization": f"Bearer {chave}"})
    if code != 200:
        raise Parou(f"o YouTube recusou a leitura (erro {code}). Confira se as duas APIs estão ativadas")
    return envio._json(answer)


def segundos(iso: str) -> int:
    """Duração do YouTube, como PT5M55S."""
    found = re.fullmatch(r"P(?:\d+D)?T(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?", iso or "")
    return sum(int(n or 0) * m for n, m in zip(found.groups(), (3600, 60, 1))) if found else 0


def sintoma(curva: list[tuple[float, float]], dura: int) -> tuple[int, int | None]:
    """(número do remédio, segundo da queda). Usa a curva que o YouTube informa, sem criar medida nova. Os cortes são hipótese nossa,
    menos os 50% aos 30 segundos, que o YouTube chama de começo acima do comum. Vale o primeiro problema: quem sai no começo nem vê o resto."""
    def em(parte: float) -> float:
        return [v for p, v in curva if p <= parte + 1e-6][-1] if curva[0][0] <= parte + 1e-6 else curva[0][1]
    if em(10 / dura) < .7:
        return 2, None
    if dura > 45 and em(30 / dura) < .5:
        return 3, None
    inicio = max(.3, 30 / dura) if dura > 45 else .3
    quedas = [(em(p / 100) - em(p / 100 + .05), p / 100) for p in range(round(inicio * 100), 81)]
    maior, onde = max(quedas, default=(0, 0))
    if maior >= .1:
        return 4, round(onde * dura)
    if em(.85) - em(.95) >= .15:
        return 6, None
    return (5 if em(.85) < .3 else 8), None


def remedio(videos: list[dict]) -> dict:
    """O remédio do próximo vídeo: o sintoma mais comum nos três últimos vídeos que já podem ser julgados; empate fica com o mais novo."""
    lidos = sorted((v for v in videos if v.get("sintoma")), key=lambda v: v["publicado"], reverse=True)[:3]
    if not lidos:
        return {"numero": PADRAO, "motivo": f"ainda não há vídeo com 7 dias fechados, {MINIMO_VIEWS} visualizações e curva de retenção", "videos": []}
    numero = Counter(v["sintoma"][0] for v in lidos).most_common(1)[0][0]
    casos = [v for v in lidos if v["sintoma"][0] == numero]
    onde = f", perto do segundo {casos[0]['sintoma'][1]} no vídeo mais novo" if casos[0]["sintoma"][1] is not None else ""
    return {"numero": numero, "motivo": SINTOMAS[numero] + onde, "videos": [v["titulo"] for v in casos]}


def ler(pedir: envio.Pedir, chave: str, hoje: date) -> dict:
    """{"canal", "videos": [{"titulo", "publicado", "7d", "28d"}]}. Janela ainda aberta fica nula."""
    data = f"{envio.GOOGLE}/youtube/v3"
    mine = consultar(pedir, chave, f"{data}/channels", part="snippet,contentDetails", mine="true").get("items") or []
    if len(mine) != 1:
        raise Parou("a conta autorizada não tem um canal")
    uploads = mine[0]["contentDetails"]["relatedPlaylists"]["uploads"]
    rows = consultar(pedir, chave, f"{data}/playlistItems", part="contentDetails", playlistId=uploads, maxResults=str(MAX_VIDEOS)).get("items") or []
    ids = [r["contentDetails"]["videoId"] for r in rows]
    found = consultar(pedir, chave, f"{data}/videos", part="snippet,status,contentDetails", id=",".join(ids)).get("items") or [] if ids else []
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
            got = consultar(pedir, chave, RELATORIO, ids="channel==MINE", startDate=start.isoformat(),
                            endDate=end.isoformat(), metrics=",".join(MEDIDAS), filters=f"video=={video['id']}")
            names = [h["name"] for h in got.get("columnHeaders") or []]
            values = dict(zip(names, (got.get("rows") or [[]])[0]))
            row[name] = {k: values.get(k) for k in MEDIDAS}
            dura = segundos((video.get("contentDetails") or {}).get("duration", ""))
            if name == "7d" and dura and (row[name]["views"] or 0) >= MINIMO_VIEWS:
                try:
                    got = consultar(pedir, chave, RELATORIO, ids="channel==MINE", startDate=start.isoformat(), endDate=end.isoformat(),
                                    dimensions="elapsedVideoTimeRatio", metrics="audienceWatchRatio", filters=f"video=={video['id']}")
                except Parou:      # sem a curva, os outros números ainda valem
                    row["sem_curva"] = True
                    continue
                curva = sorted((float(p), float(v)) for p, v in got.get("rows") or [])
                row["sintoma"] = sintoma(curva, dura) if curva else None
        out.append(row)
    return {"canal": mine[0]["snippet"]["title"], "videos": out}


def _valor(value: object) -> str:
    return "não informado" if value is None else f"{value:.1f}".replace(".", ",") if isinstance(value, float) else str(value)


def texto(data: dict, agora: datetime) -> str:
    def clean(text: str) -> str:
        return " ".join(text.replace("|", "/").replace("<", "‹").replace("[", "(").replace("]", ")").split())

    parts = [f"Não publique este rascunho. Canal: {clean(data['canal'])}. Lido em {agora:%d/%m/%Y %H:%M} UTC.",
             "CTR e impressões da capa não saem por aqui: continuam no arquivo do YouTube Studio."]
    escolha = remedio(data["videos"])
    visto = f" Visto em: {'; '.join(clean(t) for t in escolha['videos'])}." if escolha["videos"] else ""
    parts.append(f"## Próximo vídeo\n\nREMEDIO: {escolha['numero']}\n\nMOTIVO: {escolha['motivo']}.{visto} É pista, não prova: a causa se confirma assistindo ao trecho.")
    if any(v.get("sem_curva") for v in data["videos"]):
        parts.append("O YouTube não entregou a curva de retenção de algum vídeo nesta leitura.")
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
