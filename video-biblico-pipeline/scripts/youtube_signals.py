#!/usr/bin/env python3
"""Lê vídeos públicos do YouTube para os temas de um mercado. Somente leitura.

    python scripts/youtube_signals.py plano   --mercado br-youtube-horizontal
    python scripts/youtube_signals.py coletar --mercado br-youtube-horizontal --saida PASTA --confirm-network

A chave vem só da variável YOUTUBE_API_KEY e segue no cabeçalho: não aparece em endereço, arquivo ou log.
Os dados ficam como o YouTube devolve: sem soma, média, nota ou ordem própria, e nunca misturados às outras
fontes. A pasta de saída não pode ficar no Git, porque a política da API manda apagar ou renovar em 30 dias.
"""
from __future__ import annotations

import argparse
import html
import importlib.util
import json
import os
import re
import subprocess
import sys
import urllib.error
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import urlencode

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("market_signals", ROOT / "scripts" / "market_signals.py")
market_signals = importlib.util.module_from_spec(spec)
spec.loader.exec_module(market_signals)

BASE = "https://www.googleapis.com/youtube/v3/"
MAX_BYTES = 3 * 1024 * 1024
VIDEO_FIELDS = ("items(id,snippet(title,channelId,channelTitle,publishedAt,defaultAudioLanguage),"
                "contentDetails(duration),statistics(viewCount,likeCount,commentCount))")
CHANNEL_FIELDS = "items(id,snippet(title,country),statistics(subscriberCount,hiddenSubscriberCount,videoCount,viewCount))"


class Stop(RuntimeError):
    """Teto próprio, cota ou recusa da API. Não há nova tentativa."""


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def http_get(url: str, key: str) -> bytes:
    request = urllib.request.Request(url, headers={"X-Goog-Api-Key": key, "Accept": "application/json", "User-Agent": "Biblr/1.0"})
    try:
        with urllib.request.build_opener(_NoRedirect()).open(request, timeout=30) as response:
            data = response.read(MAX_BYTES + 1)
    except urllib.error.HTTPError as exc:
        try:
            reason = str(json.loads(exc.read(20_000))["error"]["errors"][0]["reason"])
        except (ValueError, KeyError, IndexError, TypeError):
            reason = "sem motivo"
        raise Stop(f"HTTP {exc.code}: {re.sub(r'[^A-Za-z]', '', reason)[:40]}") from None
    except (urllib.error.URLError, OSError) as exc:
        raise Stop(f"rede: {type(exc).__name__}") from None
    if len(data) > MAX_BYTES:
        raise Stop("resposta grande demais")
    return data


class Api:
    """Conta antes de pedir. O YouTube não informa quanto resta da cota, então o teto é nosso."""

    def __init__(self, key: str, max_searches: int, max_units: int, get=http_get):
        if not key:
            raise Stop("YOUTUBE_API_KEY ausente")
        self._key, self.get, self.max_searches, self.max_units = key, get, max_searches, max_units
        self.searches = self.units = 0

    def call(self, resource: str, **params) -> list[dict]:
        if resource not in ("search", "videos", "channels", "playlistItems"):
            raise ValueError("recurso fora do modo leitura")
        if resource == "search":
            if self.searches >= self.max_searches:
                raise Stop("teto de buscas")
            self.searches += 1
        else:
            if self.units >= self.max_units:
                raise Stop("teto de unidades")
            self.units += 1
        return json.loads(self.get(BASE + resource + "?" + urlencode(params), self._key)).get("items", [])


def load(name: str) -> dict:
    profile = market_signals.load_market(name)
    options = profile.get("youtube")
    if not options or not 1 <= options["dias_de_guarda"] <= 30 or options["max_buscas"] > 80 or options["max_unidades"] > 8000:
        raise ValueError("perfil sem [youtube] ou com limites acima do seguro")
    if not 1 <= options["videos_por_busca"] <= 50:
        raise ValueError("videos_por_busca deve ficar entre 1 e 50")
    return profile


def searches(profile: dict, now: datetime) -> list[dict]:
    options, market = profile["youtube"], profile["mercado"]
    base = {"part": "id", "type": "video", "fields": "items(id/videoId)", "maxResults": options["videos_por_busca"],
            "regionCode": market["pais"], "relevanceLanguage": market["idioma"].split("-")[0], "safeSearch": "moderate"}
    since = (now - timedelta(days=options["dias_recentes"])).strftime("%Y-%m-%dT00:00:00Z")
    # Primeiro todos os temas por relevância; se o teto chegar, falta a segunda busca, não um tema.
    return [{"tema": t["id"], "lista": kind, "params": {**base, "q": f"{t['nome']} {options['complemento']}", **extra}}
            for kind, extra in (("relevancia", {"order": "relevance"}), ("recentes", {"order": "viewCount", "publishedAfter": since}))
            for t in sorted(profile["temas"], key=lambda t: t["id"])]


def collect(profile: dict, api: Api, now: datetime) -> dict:
    lists, stop = [], None
    videos, channels = {}, {}
    planned = searches(profile, now)
    try:
        for item in planned:
            found = api.call("search", **item["params"])
            lists.append({"tema": item["tema"], "lista": item["lista"], "consulta": item["params"]["q"],
                          "videos": [row["id"]["videoId"] for row in found if row.get("id", {}).get("videoId")]})
    except Stop as exc:
        stop = str(exc)
    try:
        ids = list(dict.fromkeys(v for row in lists for v in row["videos"]))
        for start in range(0, len(ids), 50):
            for row in api.call("videos", part="snippet,contentDetails,statistics", id=",".join(ids[start:start + 50]), maxResults=50, fields=VIDEO_FIELDS):
                videos[row["id"]] = row
        owners = list(dict.fromkeys(row["snippet"]["channelId"] for row in videos.values()))
        for start in range(0, len(owners), 50):
            for row in api.call("channels", part="snippet,statistics", id=",".join(owners[start:start + 50]), maxResults=50, fields=CHANNEL_FIELDS):
                channels[row["id"]] = row
    except Stop as exc:
        stop = stop or str(exc)
    return {
        "versao": 1, "fonte": "YouTube Data API v3 (https://www.youtube.com)", "termos": "https://www.youtube.com/t/terms",
        "mercado": profile["id"], "coletado_em": now.isoformat(timespec="seconds"),
        "apagar_ou_renovar_ate": (now + timedelta(days=profile["youtube"]["dias_de_guarda"])).date().isoformat(),
        "aviso": "Dados do YouTube sem alteração. A ordem das listas é a do YouTube. Não somar com outras fontes, não versionar.",
        "uso": {"buscas": api.searches, "unidades": api.units, "buscas_previstas": len(planned), "parou_por": stop},
        "listas": lists, "videos": videos, "canais": channels,
    }


def page(data: dict, profile: dict) -> str:
    names, cell = {t["id"]: t["nome"] for t in profile["temas"]}, lambda v: html.escape("não informado" if v is None else str(v))
    titles = {"relevancia": "Mais relevantes para o YouTube", "recentes": f"Publicados nos últimos {profile['youtube']['dias_recentes']} dias, por visualizações"}
    parts = []
    for row in sorted(data["listas"], key=lambda r: (r["tema"], r["lista"] != "relevancia")):
        lines = []
        for video_id in row["videos"]:
            video = data["videos"].get(video_id)
            if not video or not re.fullmatch(r"[\w-]{6,20}", video_id):
                continue
            info, stats = video["snippet"], video.get("statistics", {})
            channel = data["canais"].get(info["channelId"], {}).get("statistics", {})
            lines.append(f"<tr><td><a href='https://www.youtube.com/watch?v={video_id}'>{cell(info['title'])}</a></td><td>{cell(info['channelTitle'])}</td>"
                         f"<td>{cell(info['publishedAt'][:10])}</td><td>{cell(video.get('contentDetails', {}).get('duration'))}</td>"
                         f"<td>{cell(stats.get('viewCount'))}</td><td>{cell(channel.get('subscriberCount'))}</td></tr>")
        parts.append(f"<h2>{cell(names[row['tema']])}</h2><p>{titles[row['lista']]}. Busca: “{cell(row['consulta'])}”</p><table><tr><th>Vídeo</th><th>Canal</th>"
                     f"<th>Publicado</th><th>Duração</th><th>Visualizações</th><th>Inscritos</th></tr>{''.join(lines)}</table>")
    return ("<!doctype html><html lang='pt-BR'><meta charset='utf-8'><title>Vídeos do YouTube por tema</title><style>body{font:15px sans-serif;max-width:1100px;margin:2em auto;padding:0 1em}"
            "table{border-collapse:collapse;width:100%}td,th{border-bottom:1px solid #ccc;padding:6px;text-align:left}</style>"
            f"<h1>Vídeos do YouTube por tema</h1><p>Fonte: YouTube, coletado em {cell(data['coletado_em'])}. <b>Apague este arquivo até {cell(data['apagar_ou_renovar_ate'])}.</b> "
            f"Temas em ordem alfabética; vídeos na ordem do YouTube. Não é ranking do Biblr. <a href='{data['termos']}'>Termos do YouTube</a></p>{''.join(parts)}</html>")


def inside_git(folder: Path) -> bool:
    parent = next(p for p in (folder, *folder.parents) if p.exists())
    return subprocess.run(["git", "-C", str(parent), "rev-parse", "--is-inside-work-tree"], capture_output=True).returncode == 0


def main(argv=None, get=http_get) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("acao", choices=("plano", "coletar"))
    parser.add_argument("--mercado", required=True)
    parser.add_argument("--saida", type=Path)
    parser.add_argument("--confirm-network", action="store_true")
    args = parser.parse_args(argv)
    try:
        profile, now = load(args.mercado), datetime.now(timezone.utc).replace(microsecond=0)
        options, planned = profile["youtube"], len(searches(profile, now))
        if planned > options["max_buscas"]:
            raise ValueError("o plano passa do teto de buscas")
        if args.acao == "plano":
            print(json.dumps({"buscas": planned, "teto_buscas": options["max_buscas"], "teto_unidades": options["max_unidades"], "custo_brl": 0}))
            return 0
        if not args.confirm_network or args.saida is None:
            raise ValueError("a coleta exige --confirm-network e --saida")
        folder = args.saida.resolve()
        if folder.exists() or inside_git(folder):
            raise ValueError("a saída deve ser uma pasta nova, fora do Git")
        data = collect(profile, Api(os.environ.get("YOUTUBE_API_KEY", "").strip(), options["max_buscas"], options["max_unidades"], get), now)
        folder.mkdir(parents=True)
        (folder / "youtube.json").write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
        (folder / "youtube.html").write_text(page(data, profile), encoding="utf-8")
        # O log é público e dura mais que os dados: só contagem de pedidos e de itens recebidos.
        empty = sorted({f"{r['tema']}/{r['lista']}" for r in data["listas"] if not r["videos"]})
        wanted = {v for r in data["listas"] for v in r["videos"]}
        print(json.dumps({**data["uso"], "listas_recebidas": len(data["listas"]), "listas_vazias": empty, "videos_pedidos": len(wanted),
                          "videos_recebidos": len(data["videos"]), "canais_recebidos": len(data["canais"])}, ensure_ascii=False))
        return 3 if data["uso"]["parou_por"] else 0
    except (ValueError, OSError, KeyError, Stop) as exc:
        print(f"youtube_signals: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
