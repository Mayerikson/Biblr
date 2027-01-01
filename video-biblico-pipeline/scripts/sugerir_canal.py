#!/usr/bin/env python3
"""Busca ativa de canal: para cada ideia, mostra vídeo muito visto em canal pequeno, em português, inglês e espanhol. Sem IA, R$ 0.

    python scripts/sugerir_canal.py --saida PASTA --confirm-network

A página traz os números do YouTube como vieram, sem nota e sem ordem de melhor para pior: a política da API não deixa criar nota própria.
Quem lê, sugere um canal e defende é o Claude, na central de aprendizado do AVP. Quem decide é o Founder. A pasta fica fora do Git.
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import os
import sys
import tomllib
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("tema_da_semana", ROOT / "scripts" / "tema_da_semana.py")
tema = importlib.util.module_from_spec(spec)
spec.loader.exec_module(tema)
yt = tema.yt


def config() -> tuple[dict, list[dict]]:
    cfg = tomllib.loads((ROOT / "config" / "canais_ideias.toml").read_text(encoding="utf-8"))
    opt, rows = cfg["videos"], cfg["canais"]
    if not 1 <= opt["dias_de_guarda"] <= 30 or not 1 <= opt["por_busca"] <= 50 or len(rows) * len(tema.LINGUAS) > opt["max_buscas"] or opt["max_buscas"] > 60:
        raise ValueError("config/canais_ideias.toml fora dos limites")
    if len({r["nome"] for r in rows}) != len(rows) or any(r["de"] not in ("Claude", "Founder") or not all(r.get(k) for k, _, _ in tema.LINGUAS) for r in rows):
        raise ValueError("ideia de canal incompleta ou repetida")
    return opt, rows


def run(now: datetime, api, pause: float = 3.0) -> dict:
    opt, rows = config()
    themes = [{"tema": r["nome"], "de": r["de"], "buscas": {k: r[k] for k, _, _ in tema.LINGUAS}} for r in rows]
    return {"schema": "biblr.sugerir-canal.v1", "data": now.date().isoformat(), "apagar_ate": (now.date() + timedelta(days=opt["dias_de_guarda"])).isoformat(),
            "cortes": opt, "temas": themes, "prova": tema.evidence(opt, themes, api, now, pause)}


def page(data: dict) -> str:
    opt, stop = data["cortes"], data["prova"]["parou_por"]
    out = [f"# Ideias de canal, {data['data']}", "", "Na ordem do arquivo, não de melhor para pior. O parecer fica na central de aprendizado.", ""]
    if stop:
        out += [f"> **ATENÇÃO:** a busca parou antes do fim ({tema.esc(stop)}). Ideia sem prova não é ideia ruim.", ""]
    for row in data["temas"]:
        out += [f"## {tema.esc(row['tema'])}", "", f"Ideia do {row['de']}.", "", *tema.proof(data, row["tema"])]
    return "\n".join([*out, "---", "", f"Fonte YouTube, lida em {data['data']}. **Apagar até {data['apagar_ate']}.** Só vídeos dos últimos {opt['dias']} dias, com {tema.dots(opt['minimo_visualizacoes'])} visualizações ou mais, "
                      f"em canais com até {tema.dots(opt['maximo_inscritos'])} inscritos; no máximo {opt['mostrar']} por idioma. Pode vir vídeo de outro assunto, anúncio pago não aparece e visualização não é lucro. "
                      "Sem IA, R$ 0. [Termos do YouTube](https://www.youtube.com/t/terms).", ""])


def main(argv=None, get=yt.http_get) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--saida", type=Path, required=True)
    parser.add_argument("--confirm-network", action="store_true")
    args = parser.parse_args(argv)
    try:
        folder, key = args.saida.resolve(), os.environ.get("YOUTUBE_API_KEY", "").strip()
        if not args.confirm_network or folder.exists() or yt.inside_git(folder) or not key:
            raise ValueError("use --confirm-network, uma pasta nova fora do Git e YOUTUBE_API_KEY")
        data = run(datetime.now(timezone.utc).replace(microsecond=0), yt.Api(key, config()[0]["max_buscas"], 80, get), 3.0 if get is yt.http_get else 0)
    except (ValueError, OSError, KeyError, TypeError) as exc:
        print(f"sugerir_canal: {type(exc).__name__}: {str(exc)[:200]}", file=sys.stderr)
        return 2
    folder.mkdir(parents=True)
    (folder / "canais.md").write_text(page(data), encoding="utf-8")
    # O log é público e dura mais que os dados do YouTube: só contagem.
    print(json.dumps({"ideias": len(data["temas"]), "pedidos": data["prova"]["pedidos"], "parou_por": data["prova"]["parou_por"]}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
