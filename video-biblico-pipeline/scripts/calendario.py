#!/usr/bin/env python3
"""Calendário de um canal: época primeiro, procura constante no resto e uma reserva para o canal nunca parar. Sem IA, R$ 0. Só --medir usa rede.

    python scripts/calendario.py --write     gera docs/produto/CALENDARIO-TURMA-DO-POLVO.md
    python scripts/calendario.py --check     confere se a página está em dia
    python scripts/calendario.py --medir --confirm-network     lê dez anos de Wikipédia de cada pergunta do banco e diz o tipo de procura

Ordem: tema quente confirmado > época com prazo > pergunta do mês certo > pergunta constante. Quando um quente entra, ninguém é apagado:
a pergunta que estava na data vai para a próxima livre. Planejar não é produzir nem publicar: cada vídeo ainda pede nota e Approve.
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import statistics
import time
import tomllib
from datetime import date, timedelta
from pathlib import Path
from urllib.parse import quote

ROOT = Path(__file__).resolve().parents[1]
MESES = ("jan", "fev", "mar", "abr", "mai", "jun", "jul", "ago", "set", "out", "nov", "dez")
NOMES = ("janeiro", "fevereiro", "março", "abril", "maio", "junho", "julho", "agosto", "setembro", "outubro", "novembro", "dezembro")
DIAS = ("segunda", "terça", "quarta", "quinta", "sexta", "sábado", "domingo")
TIPOS = ("constante", "sazonal")
FORMATOS = ("aposta", "erro engraçado", "mistério", "aventura")      # a gota foi aventura; dois vídeos seguidos nunca contam a história do mesmo jeito
read = lambda name: tomllib.loads((ROOT / "config" / name).read_text(encoding="utf-8"))


def load(canal: str) -> dict:
    cfg = read("calendario.toml")[canal]
    cfg["epocas"] = [r for r in read("epocas.toml")[canal]["epocas"] if not r.get("feito")]
    cfg["preparo"] = read("epocas.toml")["preparo_dias"]
    band = next(b for b in read("horarios.toml")[cfg["nome"]]["faixas"] if cfg["duracao_s"] <= b["ate_s"])
    cfg["dia"], cfg["hora"] = band["opcoes"][0]["dias"][0], band["opcoes"][0]["hora"]
    names = [i["pergunta"] for i in cfg["fila"]]
    if len(set(names)) != len(names) or any(i["tipo"] not in TIPOS or (i["tipo"] == "sazonal") != bool(i.get("meses")) or set(i.get("meses", [])) - set(MESES) for i in cfg["fila"]):
        raise ValueError("fila com pergunta repetida ou tipo inválido")
    if not 1 <= cfg["semanas"] <= 26 or not 0 <= cfg["reserva"] <= 4:
        raise ValueError("calendário fora dos limites")
    return cfg


def plan(cfg: dict) -> dict:
    """{datas, reserva, fora}. A época fica com a última data antes do prazo; se ela já tem dono, recua uma semana. Prazo menor escolhe primeiro."""
    first = cfg["a_partir"] + timedelta(days=(cfg["dia"] - cfg["a_partir"].weekday()) % 7)
    slots = [first + timedelta(weeks=n) for n in range(cfg["semanas"])]
    got, out = {}, []
    for hot in cfg.get("quentes", []):
        day = next((s for s in slots if s >= hot["a_partir"] and s not in got), None)
        if day and day <= hot["limite"]:
            got[day] = {"tema": hot["tema"], "tipo": "quente", "porque": hot["porque"]}
        else:
            out.append((hot["tema"], "não há data antes do prazo"))
    for row in sorted(cfg["epocas"], key=lambda r: r["limite"]):
        if row["limite"] < first:
            out.append((row["tema"], "o prazo acaba antes da primeira data"))
        elif row["limite"] <= slots[-1] + timedelta(days=6):
            day = next((s for s in reversed(slots) if s <= row["limite"] and s >= row["avisar"] + timedelta(days=cfg["preparo"]) and s not in got), None)
            if day:
                got[day] = {"tema": row["tema"], "tipo": "época", "porque": f"{row['nome']}, até {row['limite']:%d/%m}", "cuidado": row.get("cuidado")}
            else:
                out.append((row["tema"], "não coube antes do prazo"))
    queue, area = [i for i in cfg["fila"] if not i.get("feito")], None
    spare = [i for i in queue if i["tipo"] == "constante"][:cfg["reserva"]]         # as mais fortes ficam prontas primeiro
    queue = [i for i in queue if i not in spare]
    for day in slots:
        if day in got:
            area = None
            continue
        month = MESES[day.month - 1]
        ready = [i for i in queue if month in i.get("meses", [])] + [i for i in queue if i["tipo"] == "constante"]
        pick = next((i for i in ready if i["area"] != area), ready[0] if ready else None)
        if pick:
            queue.remove(pick)
            area = pick["area"]
            why = f"procura sobe em {' e '.join(NOMES[MESES.index(m)] for m in pick['meses'])}" if pick["tipo"] == "sazonal" else "procura parecida o ano todo"
            got[day] = {"tema": pick["pergunta"], "tipo": pick["tipo"], "porque": why}
    return {"slots": slots, "datas": got, "reserva": spare, "fora": out, "sobra": [i for i in queue if i["tipo"] == "constante"]}


def page(cfg: dict) -> str:
    p = plan(cfg)
    when = f"{DIAS[cfg['dia']]}, {cfg['hora']}h"
    out = [f"# Calendário da {cfg['nome']}", "", "> Página gerada por `python scripts/calendario.py --write`. Mudar em `config/calendario.toml` e `config/epocas.toml`.", "",
           "**É plano, não autorização.** Cada vídeo ainda pede produção, nota 4 ou mais e o Approve. " + cfg["condicao"], "", "## Já marcados", "", "| Data | Vídeo |", "| --- | --- |",
           *[f"| {f['data']} | {f['tema']} |" for f in cfg["fixos"]], "", f"## Próximos, sempre {when}", "", "| Data | Tema | Formato | Tipo | Por quê |", "| --- | --- | --- | --- | --- |"]
    for n, s in enumerate(p["slots"]):
        d = p["datas"].get(s)
        out.append(f"| {s:%d/%m/%Y} | {d['tema']} | {FORMATOS[n % len(FORMATOS)]} | {d['tipo']} | {d['porque']} |" if d else f"| {s:%d/%m/%Y} | **VAZIO** | - | - | faltam perguntas na fila |")
    out += ["", "**Formato** é a sugestão de como contar, para os vídeos não parecerem feitos em série. Pode trocar, desde que não repita o anterior. O texto é conferido depois, no roteiro.",
            "", "## Reserva, o plano B", "", "Feitos antes e sem data. Entram quando um vídeo atrasa. Usou um, outro da fila toma o lugar.", "", *[f"{n}. {i['pergunta']}" for n, i in enumerate(p["reserva"], 1)], ""]
    care = [d for d in p["datas"].values() if d.get("cuidado")]
    if care:
        out += ["## Cuidados", "", *[f"- **{d['tema']}** {d['cuidado']}." for d in care], ""]
    if p["fora"]:
        out += ["## Não couberam", "", *[f"- **{t}** {why}." for t, why in p["fora"]], ""]
    left = len(p["sobra"])
    return "\n".join([*out, "## Como se mexe sozinho", "", "1. **Tema quente confirmado** entra na primeira data. O que estava lá vai para a próxima livre.", "2. **Época** ganha da pergunta comum, porque tem prazo.",
                      "3. **Sem quente e sem época,** entra a pergunta de procura constante. A página diária do tema da semana usa esta mesma fila.", "4. **Depois dos números,** a central de aprendizado muda a ordem: repete o que funcionou e tira o que não funcionou.", "",
                      f"**Estoque:** sobram {left} perguntas constantes já medidas, além das que têm data" + (". **Está acabando:** medir outras." if left < 4 else ".") + "", "",
                      f"Procura medida em {cfg['medido_em']:%d/%m/%Y}, com dez anos de visitas da Wikipédia em português. É interesse no assunto, não em vídeo. Os fatos ainda precisam de duas fontes antes do roteiro.", ""])


def measure(names: list[str], today: date, source=None, pause: float = 1.0) -> dict:
    """{artigo: forma da procura}. Um pedido por segundo; para de vez se a fonte pedir espera demais. Sem dado é None, não zero."""
    spec = importlib.util.spec_from_file_location("sugerir_canal", ROOT / "scripts" / "sugerir_canal.py")
    canal = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(canal)
    source, (first, last), out = source or canal.radar2.Patient(), canal.months(today, 10), {}
    for name in names:
        data = canal.radar.ask(source, f"https://wikimedia.org/api/rest_v1/metrics/pageviews/per-article/pt.wikipedia/all-access/user/{quote(name.replace(' ', '_'), safe='')}/monthly/{first}/{last}")
        views = [i["views"] for i in (data or {}).get("items", [])]
        out[name] = canal.shape(views, int(first[4:6]) - 1) if len(views) == 120 else None
        time.sleep(pause)
    found = [v["tendencia"] for v in out.values() if v]
    usual = statistics.median(found) if found else 0
    for v in out.values():
        if v:       # a Wikipédia inteira perde visitas: o que conta é ir melhor ou pior que as outras perguntas
            v["contra_as_outras"] = round(100 * ((100 + v["tendencia"]) / (100 + usual) - 1)) if usual > -100 else 0
    return out


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--write", action="store_true")
    group.add_argument("--check", action="store_true")
    group.add_argument("--medir", action="store_true")
    parser.add_argument("--confirm-network", action="store_true")
    args = parser.parse_args(argv)
    if args.medir:
        if not args.confirm_network:
            parser.error("--medir pede --confirm-network")
        bank = [p["artigo"] for p in read("radar2/curiosidades-6-9.toml")["perguntas"]]
        for name, v in measure(list(dict.fromkeys([*read("calendario.toml")["turma-do-polvo"]["medir"], *bank])), date.today()).items():
            print(json.dumps({"artigo": name, **(v or {"tipo": "sem dado"})}, ensure_ascii=False))
        return 0
    path, text = ROOT / "docs" / "produto" / "CALENDARIO-TURMA-DO-POLVO.md", page(load("turma-do-polvo"))
    if args.write:
        path.write_text(text, encoding="utf-8", newline="\n")
    elif not path.exists() or path.read_text(encoding="utf-8") != text:
        print("calendário atrasado: rode python scripts/calendario.py --write")
        return 1
    print("calendário em dia")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
