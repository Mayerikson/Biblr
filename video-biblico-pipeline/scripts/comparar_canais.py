#!/usr/bin/env python3
"""Mostra o que foi mais e menos visto dentro de cada canal parecido. Somente leitura, pela API oficial, a R$ 0.

    python scripts/comparar_canais.py --saida PASTA --confirm-network

Os canais estão em config/canais-parecidos.toml. Cada canal só é comparado com ele mesmo: as regras da API proíbem ranking
entre canais, nota própria, adivinhar a categoria do vídeo e misturar estes números com outras fontes. Quem lê a página e
diz o formato é uma pessoa ou o Claude. A pasta fica fora do Git e é apagada em até 30 dias.
"""
from __future__ import annotations

import argparse
import html
import importlib.util
import json
import os
import re
import sys
import tomllib
from collections import Counter
from datetime import datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("youtube_signals", ROOT / "scripts" / "youtube_signals.py")
yt = importlib.util.module_from_spec(spec)
spec.loader.exec_module(yt)


def seconds(duration: str) -> int | None:
    m = re.fullmatch(r"P(?:(\d+)D)?T?(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?", duration or "")
    return sum(int(v or 0) * k for v, k in zip(m.groups(), (86400, 3600, 60, 1))) if m else None


def config() -> dict:
    cfg = tomllib.loads((ROOT / "config" / "canais-parecidos.toml").read_text(encoding="utf-8"))
    if not 1 <= cfg["regras"]["dias_de_guarda"] <= 30 or not 1 <= len(cfg["canais"]) <= 10 or cfg["regras"]["videos_por_canal"] > 200:
        raise ValueError("config/canais-parecidos.toml fora dos limites")
    cfg["horarios"] = tomllib.loads((ROOT / "config" / "horarios.toml").read_text(encoding="utf-8"))["Turma do Polvo"]["faixas"]
    return cfg


def channel(api, handle: str, rules: dict, now: datetime) -> dict:
    found = api.call("channels", part="snippet,statistics,contentDetails", forHandle=handle,
                     fields="items(id,snippet(title),statistics(subscriberCount,hiddenSubscriberCount),contentDetails(relatedPlaylists(uploads)))")
    if not found:
        return {"endereco": handle, "aviso": "canal não encontrado", "videos": []}
    info, ids = found[0], []
    uploads = info["contentDetails"]["relatedPlaylists"]["uploads"]
    page = {}
    while len(ids) < rules["videos_por_canal"]:
        rows, page_token = api.page("playlistItems", part="contentDetails", playlistId=uploads, maxResults=50, **page)
        ids += [r["contentDetails"]["videoId"] for r in rows]
        if not page_token or not rows:
            break
        page = {"pageToken": page_token}
    ids, videos = ids[:rules["videos_por_canal"]], []
    for k in range(0, len(ids), 50):
        videos += api.call("videos", part="snippet,contentDetails,statistics", id=",".join(ids[k:k + 50]), maxResults=50, fields=yt.VIDEO_FIELDS)
    newest, oldest = now - timedelta(days=rules["idade_minima_dias"]), now - timedelta(days=rules["idade_maxima_dias"])
    kept = [{"id": v["id"], "titulo": v["snippet"]["title"], "publicado": v["snippet"]["publishedAt"][:10], "publicado_em": v["snippet"]["publishedAt"],
             "segundos": seconds(v.get("contentDetails", {}).get("duration", "")), "visualizacoes": int(v["statistics"]["viewCount"])}
            for v in videos if "viewCount" in v.get("statistics", {})
            and oldest <= datetime.fromisoformat(v["snippet"]["publishedAt"].replace("Z", "+00:00")) <= newest]
    stats = info.get("statistics", {})
    return {"endereco": handle, "id": info["id"], "nome": info["snippet"]["title"], "lidos": len(videos),
            "inscritos": None if stats.get("hiddenSubscriberCount") else stats.get("subscriberCount"),
            "videos": sorted(kept, key=lambda v: -v["visualizacoes"])}


class Api(yt.Api):
    """A mesma leitura contada, guardando também o endereço da página seguinte."""

    def page(self, resource: str, **params) -> tuple[list[dict], str | None]:
        token, get = {}, self.get

        def spy(url, key):
            raw = get(url, key)
            token["next"] = json.loads(raw).get("nextPageToken")
            return raw
        self.get = spy
        try:
            return self.call(resource, **params), token.get("next")
        finally:
            self.get = get


def collect(cfg: dict, api: Api, now: datetime) -> dict:
    out, stop = [], None
    for item in cfg["canais"]:
        try:
            out.append({**channel(api, item["endereco"], cfg["regras"], now), "motivo": item["motivo"]})
        except yt.Stop as exc:      # um canal que falha não derruba os outros; fica escrito
            stop = str(exc)
            out.append({"endereco": item["endereco"], "motivo": item["motivo"], "aviso": f"não lido: {exc}", "videos": []})
    return {"versao": 1, "fonte": "YouTube Data API v3 (https://www.youtube.com)", "coletado_em": now.isoformat(timespec="seconds"),
            "apagar_ate": (now + timedelta(days=cfg["regras"]["dias_de_guarda"])).date().isoformat(), "unidades": api.units, "erro": stop,
            "regras": cfg["regras"], "canais": out, "horarios": cfg.get("horarios")}


BRASILIA = ZoneInfo("America/Sao_Paulo")
DIAS = ("segunda", "terça", "quarta", "quinta", "sexta", "sábado", "domingo")
DURACOES = (("até 3 min", 180), ("3 a 8 min", 480), ("8 a 15 min", 900), ("mais de 15 min", float("inf")))


def quando(videos: list[dict]) -> list[str]:
    """Quando o canal publica, por duração, na hora de Brasília, e quando saiu o quarto mais visto. Contagem, não causa."""
    lines = ["| Duração | Vídeos | Dias mais usados | Horas mais usadas | Os mais vistos saíram |", "| --- | --- | --- | --- | --- |"]
    low = -1
    for name, high in DURACOES:
        rows = [v for v in videos if v["segundos"] is not None and low < v["segundos"] <= high]
        low = high
        if not rows:
            continue
        when = [datetime.fromisoformat(v["publicado_em"].replace("Z", "+00:00")).astimezone(BRASILIA) for v in rows]      # já vêm do mais visto

        def top(values, n) -> str:
            return ", ".join(f"{k} ({c})" for k, c in Counter(values).most_common(n))
        best = when[:len(rows) // 4]
        lines.append(f"| {name} | {len(rows)} | {top((DIAS[w.weekday()] for w in when), 3)} | {top((f'{w.hour}h' for w in when), 3)} | "
                     f"{top((f'{DIAS[w.weekday()]} {w.hour}h' for w in best), 4) if len(rows) >= 12 else 'poucos vídeos'} |")
    return lines + [""] if len(lines) > 2 else []


def conferir_regra(canais: list[dict], faixas: list[dict]) -> list[str]:
    """Por duração: a hora da regra está entre as três mais usadas de algum canal com 12 vídeos ou mais? Não mistura canais."""
    lines, low = [], -1
    for (name, _), row in zip(DURACOES, faixas, strict=True):
        used = []
        for c in canais:
            rows = [v for v in c["videos"] if v["segundos"] is not None and low < v["segundos"] <= row["ate_s"]]
            hours = Counter(datetime.fromisoformat(v["publicado_em"].replace("Z", "+00:00")).astimezone(BRASILIA).hour for v in rows)
            if len(rows) >= 12:
                used.append({h for h, _ in hours.most_common(3)})
        low, rule = row["ate_s"], {o["hora"] for o in row["opcoes"]}
        state = "sem vídeos suficientes para conferir" if not used else "continua valendo" if any(rule & u for u in used) else "**REVER: nenhum canal usa mais estas horas**"
        lines.append(f"- {name}, {' ou '.join(f'{h}h' for h in sorted(rule))}: {state}")
    return lines


def page(data: dict) -> str:
    def esc(text) -> str:
        return re.sub(r"([\\|\[\]*_`<>])", r"\\\1", html.unescape(str(text)).replace("\n", " "))

    def table(rows) -> list[str]:
        return ["| Vídeo | Publicado | Duração | Visualizações |", "| --- | --- | --- | --- |",
                *[f"| [{esc(v['titulo'])}](https://www.youtube.com/watch?v={v['id']}) | {v['publicado']} | "
                  f"{'não sei' if v['segundos'] is None else f'{v['segundos'] // 60}:{v['segundos'] % 60:02}'} | {v['visualizacoes']} |" for v in rows], ""]
    rules = data["regras"]
    lines = ["# O que funciona em canais parecidos", "",
             f"Fonte: YouTube, lido em {data['coletado_em'][:10]}. **Apagar até {data['apagar_ate']}.** Cada canal só se compara com ele mesmo; "
             f"vídeos com {rules['idade_minima_dias']} dias ou mais. Visualização não prova a causa.", ""]
    if data.get("horarios"):
        lines += ["## O nosso horário ainda vale?", "", *conferir_regra(data["canais"], data["horarios"]), ""]
    for c in data["canais"]:
        lines += [f"## {esc(c.get('nome', c['endereco']))}", "", f"{c['motivo']}. Inscritos: {c.get('inscritos') or 'não sei'}. Vídeos comparados: {len(c['videos'])}.", ""]
        if c.get("aviso"):
            lines += [f"**{c['aviso']}**", ""]
        times = quando(c["videos"])
        if times:
            lines += ["**Quando publica** (hora de Brasília; não prova que o horário ajudou)", "", *times]
        n = min(rules["mostrar"], len(c["videos"]) // 2)
        if n:
            lines += ["**Mais vistos**", "", *table(c["videos"][:n]), "**Menos vistos**", "", *table(c["videos"][-n:])]
    return "\n".join(lines)


def main(argv=None, get=yt.http_get) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--saida", type=Path, required=True)
    parser.add_argument("--confirm-network", action="store_true")
    args = parser.parse_args(argv)
    try:
        folder = args.saida.resolve()
        if not args.confirm_network:
            raise ValueError("a leitura exige --confirm-network")
        if folder.exists() or yt.inside_git(folder):
            raise ValueError("a saída deve ser uma pasta nova, fora do Git")
        data = collect(config(), Api(os.environ.get("YOUTUBE_API_KEY", "").strip(), 0, 100, get), datetime.now(timezone.utc).replace(microsecond=0))
    except (ValueError, OSError, KeyError, yt.Stop) as exc:
        print(f"comparar_canais: {exc}", file=sys.stderr)
        return 2
    folder.mkdir(parents=True)
    (folder / "canais.json").write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    (folder / "canais.md").write_text(page(data), encoding="utf-8")
    # O log é público e dura mais que os dados: só contagem.
    print(json.dumps({"unidades": data["unidades"], "erro": data["erro"], "canais": {c["endereco"]: c.get("aviso") or len(c["videos"]) for c in data["canais"]}}, ensure_ascii=False))
    return 0 if all(c["videos"] for c in data["canais"]) else 3


if __name__ == "__main__":
    raise SystemExit(main())
