#!/usr/bin/env python3
"""Uma página só: FAZER, TESTAR e RESERVA. Tema quente primeiro; sem quente que sirva, entram as ideias do Radar 2. Sem IA, R$ 0.

    python scripts/tema_da_semana.py --canal turma-do-polvo --quente quente.json --radar2 PASTA --saida PASTA --confirm-network

Quente é o que o modo quente aprovou hoje e, depois, as épocas de config/epocas.toml. Para cada tema, mostra vídeos do YouTube com
muitas visualizações em canal pequeno, em três idiomas. Esses números vêm puros e NÃO entram na escolha: a política da API proíbe
nota própria e mistura com outra fonte. Quem lê a prova e troca o tema é uma pessoa ou o Claude. A pasta fica fora do Git.
"""
from __future__ import annotations

import argparse
import html
import importlib.util
import json
import os
import re
import sys
import time
import tomllib
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("radar_quente", ROOT / "scripts" / "radar_quente.py")
quente = importlib.util.module_from_spec(spec)
spec.loader.exec_module(quente)
radar2, yt = quente.radar2, quente.radar.youtube
LINGUAS = (("pt", "BR", "português"), ("en", "US", "inglês"), ("es", "MX", "espanhol"))
PAPEIS = ("FAZER", "TESTAR", "RESERVA")
SOLTAS = quente.VAZIAS | {"crianças", "kids", "niños", "for", "does", "do", "you", "your", "are", "we", "gente", "quem", "se", "qué", "cómo", "se", "it", "to", "not", "não", "what", "quando", "verdade"}


def config(canal: str) -> tuple[dict, list[dict]]:
    cfg = tomllib.loads((ROOT / "config" / "epocas.toml").read_text(encoding="utf-8"))
    v = cfg["videos"]
    if not 1 <= v["dias_de_guarda"] <= 30 or v["max_buscas"] > 60 or not 1 <= v["por_busca"] <= 50:
        raise ValueError("config/epocas.toml fora dos limites")
    rows = cfg.get(canal, {}).get("epocas", [])
    if any(type(r["avisar"]) is not date or type(r["limite"]) is not date or r["avisar"] >= r["limite"] for r in rows):
        raise ValueError("época com data inválida")
    return cfg, rows


def seasons(cfg: dict, rows: list[dict], today: date) -> list[dict]:
    """Épocas abertas: já é hora de avisar e ainda dá tempo de fazer. A de prazo mais curto vem primeiro."""
    ready = [r for r in rows if not r.get("feito") and r["avisar"] <= today and today + timedelta(days=cfg["preparo_dias"]) <= r["limite"]]
    return [{"tema": r["tema"], "origem": "época", "porque": f"{r['nome']}: publicar até {r['limite']:%d/%m/%Y}", "cuidado": r.get("cuidado"),
             "buscas": {k: r[k] for k, _, _ in LINGUAS if r.get(k)}} for r in sorted(ready, key=lambda r: r["limite"])]


def trending(data: dict | None, today: date) -> tuple[list[dict], str]:
    """O que o modo quente respondeu "faça" hoje. Página de outro dia não vale: tema quente esfria."""
    if data is None:
        return [], "não rodou"
    if data.get("schema") != "biblr.radar-quente.v1" or data.get("funcao") != "sugerir":
        raise ValueError("página do modo quente ilegível")
    if datetime.fromisoformat(data["coletado_em"]).astimezone(ZoneInfo("America/Sao_Paulo")).date() != today:
        return [], "a página é de outro dia e não foi usada"
    got = [{"tema": t["tema"], "origem": "em alta", "porque": f"{t['motivo']}; prazo: {t['prazo']}", "cuidado": "Ler a notícia antes", "prova": t["prova"], "buscas": {"pt": f"{t['tema']} para crianças"}}
           for t in data["temas"] if t["resposta"] == "faça"]
    down = [n for n, s in data["fontes"].items() if s["estado"] == "caiu"]
    return got, ("fonte fora do ar: " + ", ".join(down)) if down else f"{len(got)} servem ao canal, de {data['examinados']} olhados"


def ideas(data: dict, past: dict) -> list[dict]:
    """Os temas do Radar 2, recomendados primeiro, sem os feitos e os vetados."""
    if data.get("schema") != "biblr.radar2.v2":
        raise ValueError("página do Radar 2 ilegível")
    out = set(past["feitos"] + past["vetados"])
    free = [t for t in data["temas"] if t["pergunta"] not in out]
    top = radar2.best(free, past)
    rows = []
    for t in top + [t for t in free if t not in top]:
        name, en = t["artigo"], (t["ideia"] or {}).get("titulo") or (f"{t['en']} for kids" if t.get("en") else None)
        rows.append({"tema": t["pergunta"], "origem": "ideia", "porque": t["clique"], "cuidado": "Pergunta montada por modelo: ler antes" if t["entrada"] == "modelo" else None, "recomendado": t in top,
                     "buscas": {"pt": t["pergunta"].rstrip("?"), **({"en": en.rstrip("?")} if en else {}), "es": f"{radar2.plain(name)} para niños"}})
    return rows


def queue(canal: str, past: dict) -> list[dict]:
    """A fila do calendário do canal: perguntas com procura medida em dez anos. Vem antes das ideias soltas do Radar 2."""
    path = ROOT / "config" / "calendario.toml"
    rows = tomllib.loads(path.read_text(encoding="utf-8")).get(canal, {}).get("fila", []) if path.is_file() else []
    out = set(past["feitos"] + past["vetados"])
    return [{"tema": r["pergunta"], "origem": "calendário", "porque": "procura parecida o ano todo, em dez anos", "cuidado": r.get("cuidado"), "recomendado": True,
             "buscas": {"pt": r["pergunta"].rstrip("?"), "en": r["en"], "es": r["es"]}} for r in rows if r["tipo"] == "constante" and not r.get("feito") and r["pergunta"] not in out][:3]


def choose(hot: list[dict], good: list[dict]) -> list[dict]:
    """Quente na frente. A RESERVA é sempre uma ideia que não envelhece."""
    good = [g for g in good if g["recomendado"]]
    reserve = good[0] if len(hot) >= 2 else None
    rows = hot[:2] if reserve else [*hot[:2], *good[:3 - len(hot[:2])]]
    return [{**r, "papel": p} for p, r in zip(PAPEIS, [*rows, reserve] if reserve else rows)]


# ---------------------------------------------------------------- prova em vídeo
def evidence(opt: dict, themes: list[dict], api, now: datetime, pause: float, linguas=LINGUAS) -> dict:
    """Uma busca por tema e idioma, português de todos antes dos outros. Guarda a ordem e os números do YouTube como vieram."""
    found, videos, owners, stop = [], {}, {}, None
    since = (now - timedelta(days=opt["dias"])).strftime("%Y-%m-%dT00:00:00Z")
    try:
        for lang, land, _ in linguas:
            for row in themes:
                if not row["buscas"].get(lang):
                    continue
                time.sleep(pause)        # o YouTube recusa buscas em rajada
                items = api.call("search", part="id", type="video", fields="items(id/videoId)", maxResults=opt["por_busca"], regionCode=land, relevanceLanguage=lang,
                                 safeSearch="strict", order="relevance", publishedAfter=since, q=row["buscas"][lang])
                found.append({"tema": row["tema"], "lingua": lang, "busca": row["buscas"][lang], "videos": [i["id"]["videoId"] for i in items if i.get("id", {}).get("videoId")]})
    except yt.Stop as exc:
        stop = str(exc)
    try:
        ids = list(dict.fromkeys(v for f in found for v in f["videos"]))
        for at in range(0, len(ids), 50):
            videos |= {r["id"]: r for r in api.call("videos", part="snippet,contentDetails,statistics", id=",".join(ids[at:at + 50]), maxResults=50, fields=yt.VIDEO_FIELDS)}
        who = list(dict.fromkeys(v["snippet"]["channelId"] for v in videos.values()))
        for at in range(0, len(who), 50):
            owners |= {r["id"]: r for r in api.call("channels", part="snippet,statistics", id=",".join(who[at:at + 50]), maxResults=50, fields=yt.CHANNEL_FIELDS)}
    except yt.Stop as exc:
        stop = stop or str(exc)
    for f in found:
        f["lidos"] = sum(v in videos for v in f["videos"])
        f["mostrar"] = [v for v in f["videos"] if small_and_seen(opt, videos.get(v), owners) and about(f["busca"], videos[v]["snippet"]["title"])][:opt["mostrar"]]
    keep = {v for f in found for v in f["mostrar"]}
    return {"buscas": [{k: v for k, v in f.items() if k != "videos"} for f in found], "parou_por": stop, "pedidos": {"buscas": api.searches, "unidades": api.units},
            "videos": {k: {"titulo": videos[k]["snippet"]["title"], "canal": videos[k]["snippet"]["channelTitle"], "publicado": videos[k]["snippet"]["publishedAt"][:10],
                           "visualizacoes": int(videos[k]["statistics"]["viewCount"]), "inscritos": int(owners[videos[k]["snippet"]["channelId"]]["statistics"]["subscriberCount"])} for k in keep}}


def about(search: str, title: str) -> bool:
    """O título fala do que foi buscado? Uma palavra da busca basta; em busca com quatro ou mais, pede duas. Tira pipoca da busca sobre areia."""
    stem = lambda text: {w[:5] for w in re.findall(r"\w+", html.unescape(text).casefold()) if w not in SOLTAS and len(w) > 2}
    need = stem(search)
    return len(need & stem(title)) >= (2 if len(need) >= 4 else 1)


def small_and_seen(opt: dict, video: dict | None, owners: dict) -> bool:
    """Dois cortes sobre números puros. Inscritos escondidos ou visualização ausente ficam de fora, nunca viram zero."""
    if not video or not re.fullmatch(r"[\w-]{6,20}", video["id"]):
        return False
    stats = owners.get(video["snippet"]["channelId"], {}).get("statistics", {})
    if stats.get("hiddenSubscriberCount") or "subscriberCount" not in stats or "viewCount" not in video.get("statistics", {}):
        return False
    return int(video["statistics"]["viewCount"]) >= opt["minimo_visualizacoes"] and int(stats["subscriberCount"]) <= opt["maximo_inscritos"]


# ---------------------------------------------------------------- página
esc = lambda text: re.sub(r"([\\|\[\]*_`<>])", r"\\\1", html.unescape(str(text)).replace("\n", " "))
dots = lambda n: f"{n:,}".replace(",", ".")


def proof(data: dict, theme: str) -> list[str]:
    rows = [f for f in data["prova"]["buscas"] if f["tema"] == theme]
    if not rows:
        return ["**Prova em vídeo:** não consultada.", ""]
    names = {k: n for k, _, n in LINGUAS}
    seen = [(f["lingua"], v) for f in rows for v in f["mostrar"]]
    asked = ", ".join(f"{names[f['lingua']]} ({f['lidos']} lidos)" for f in rows)
    if not seen:
        return [f"**Prova em vídeo:** nenhum vídeo passou no corte. Buscas: {asked}.", ""]
    return [f"**Prova em vídeo**, buscas em {asked}:", "", "| Vídeo | Idioma da busca | Canal | Publicado | Visualizações | Inscritos do canal |", "| --- | --- | --- | --- | --- | --- |",
            *[f"| [{esc(d['titulo'])}](https://www.youtube.com/watch?v={v}) | {names[lang]} | {esc(d['canal'])} | {d['publicado']} | {dots(d['visualizacoes'])} | {dots(d['inscritos'])} |"
              for lang, v in seen for d in [data["prova"]["videos"][v]]], ""]


def page(data: dict) -> str:
    opt = data["cortes"]
    out = [f"# {data['nome']}: tema da semana de {data['data']}", ""]
    out += [line for warn in data["avisos"] for line in (f"> **ATENÇÃO:** {warn}", "")]
    for row in data["escolha"]:
        out += [f"## {row['papel']}: {esc(row['tema'])}", "", f"**{ {'em alta': 'Quente, em alta hoje', 'época': 'Quente, da época', 'calendário': 'Do calendário', 'ideia': 'Ideia do Radar 2'}[row['origem']]}.** {esc(row['porque'])}.", ""]
        if row.get("cuidado"):
            out += [f"**Cuidado:** {esc(row['cuidado'])}.", ""]
        if row.get("prova"):
            out += ["Sinal: " + "; ".join(f"[{esc(p['texto'])}]({p['link']})" for p in row["prova"]) + ".", ""]
        out += proof(data, row["tema"])
    rest = [t for t in data["temas"] if t["tema"] not in {r["tema"] for r in data["escolha"]}]
    out += ["## Os outros temas olhados", ""]
    for row in rest:
        out += [f"### {esc(row['tema'])}", "", *proof(data, row["tema"])]
    return "\n".join([*out, "---", "", "**Como a ordem foi feita:** o que está em alta hoje e serve ao canal, depois a época com prazo mais curto, depois a fila do calendário e as ideias do Radar 2. A prova em vídeo **não mudou a ordem**: leia e troque se ela mostrar tema melhor.", "",
                      f"Prova: fonte YouTube, lida em {data['data']}. **Apagar até {data['apagar_ate']}.** Só aparecem vídeos com {dots(opt['minimo_visualizacoes'])} visualizações ou mais, em canais com até {dots(opt['maximo_inscritos'])} inscritos, "
                      f"dos últimos {opt['dias'] // 365} anos, na ordem do YouTube. O título precisa ter palavra da busca, mas ainda pode vir vídeo de outro assunto. Visualização não prova a causa, e anúncio pago não aparece. Fatos não conferidos.", "",
                      f"Em alta hoje: {data['em_alta']}. Sem IA, R$ 0. [Termos do YouTube](https://www.youtube.com/t/terms).", ""])


def run(canal: str, hot_page: dict | None, radar_page: dict, past: dict, now: datetime, api, pause: float = 3.0) -> dict:
    cfg, rows = config(canal)
    today = now.astimezone(ZoneInfo("America/Sao_Paulo")).date()
    rising, state = trending(hot_page, today)
    hot, good = rising + seasons(cfg, rows, today), queue(canal, past)
    good += [g for g in ideas(radar_page, past) if g["tema"] not in {q["tema"] for q in good}]
    good = good[:10]          # a cota de buscas do dia cobre dez ideias e três épocas
    picked = choose(hot, good)
    themes = [*picked, *[t for t in [*hot, *good] if t["tema"] not in {p["tema"] for p in picked}]]
    warns = []
    if hot_page is None or "fonte fora do ar" in state or "outro dia" in state:
        warns.append(f"modo quente: {state}. Hoje só conta a época.")
    if (today - date.fromisoformat(radar_page["data"])).days > 7:
        warns.append(f"as ideias são do Radar 2 de {radar_page['data']}, com mais de uma semana.")
    if sum(not r.get("feito") and r["limite"] > today for r in rows) < cfg["poucas"]:
        warns.append("o calendário de épocas está acabando. Peça datas novas ao Claude.")
    if len(picked) < 3:
        warns.append("não há três temas livres nesta semana.")
    clips = evidence(cfg["videos"], themes, api, now, pause) if api else {"buscas": [], "videos": {}, "parou_por": "falta a chave", "pedidos": {"buscas": 0, "unidades": 0}}
    if clips["parou_por"]:
        warns.append(f"a busca de vídeos parou antes do fim ({clips['parou_por']}). Tema sem prova não é tema ruim.")
    return {"schema": "biblr.tema-da-semana.v1", "nome": quente.load(canal)[1]["nome"], "data": today.isoformat(), "apagar_ate": (today + timedelta(days=cfg["videos"]["dias_de_guarda"])).isoformat(),
            "avisos": warns, "em_alta": state, "cortes": cfg["videos"], "escolha": picked, "temas": themes, "prova": clips}


def main(argv=None, get=yt.http_get) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--canal", required=True)
    parser.add_argument("--quente", type=Path, help="quente.json de hoje; se o arquivo faltar, a página avisa")
    parser.add_argument("--radar2", type=Path, required=True, help="pasta com radar2.json e historico.json")
    parser.add_argument("--saida", type=Path, required=True)
    parser.add_argument("--confirm-network", action="store_true")
    args = parser.parse_args(argv)
    try:
        folder = args.saida.resolve()
        if not args.confirm_network or folder.exists() or yt.inside_git(folder):
            raise ValueError("use --confirm-network e uma pasta nova, fora do Git")
        read = lambda path: json.loads(path.read_text(encoding="utf-8"))
        key = os.environ.get("YOUTUBE_API_KEY", "").strip()
        opt = config(args.canal)[0]["videos"]
        data = run(args.canal, read(args.quente) if args.quente and args.quente.is_file() else None, read(args.radar2 / "radar2.json"), radar2.memory(args.radar2),
                   datetime.now(timezone.utc).replace(microsecond=0), yt.Api(key, opt["max_buscas"], 80, get) if key else None, 3.0 if get is yt.http_get else 0)
    except (ValueError, OSError, KeyError, TypeError) as exc:
        print(f"tema_da_semana: {type(exc).__name__}: {str(exc)[:200]}", file=sys.stderr)
        return 2
    folder.mkdir(parents=True)
    (folder / "tema.json").write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    (folder / "tema.md").write_text(page(data), encoding="utf-8")
    # O log é público e dura mais que os dados do YouTube: só contagem.
    print(json.dumps({"temas": len(data["temas"]), "pedidos": data["prova"]["pedidos"], "parou_por": data["prova"]["parou_por"], "avisos": len(data["avisos"])}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
