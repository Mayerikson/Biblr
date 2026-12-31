"""Pacote de postagem (MVP12). Hoje faz as capas; não publica nada.

python scripts/pacote.py quadros PASTA                      lista os instantes sem legenda gravada
python scripts/pacote.py capas PASTA IDEIAS.json --saida X  faz as três capas, pontua e recomenda uma
python scripts/pacote.py vetar SAIDA 2                      veta a capa 2 e recomenda a próxima

O recorte usa um modelo livre e local: pip install "rembg[cpu]" (baixa 224 MB na primeira vez).
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from vbp import pacote  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("acao", choices=("quadros", "capas", "vetar"))
    parser.add_argument("pasta", type=Path)
    parser.add_argument("ideias", nargs="?", help="arquivo de ideias ou, em vetar, o número da capa")
    parser.add_argument("--saida", type=Path)
    args = parser.parse_args()
    if args.acao == "capas" and not args.ideias:
        parser.error("informe o arquivo de ideias")
    if args.acao == "vetar" and not str(args.ideias).isdigit():
        parser.error("informe o número da capa")
    try:
        if args.acao == "quadros":
            free = getattr(pacote.Pasta(args.pasta), "limpos", None)
            print(" ".join(map(str, free)) if free else "quadros.zip já vem sem legenda: use o número da cena")
            return 0
        if args.acao == "vetar":
            data = pacote.vetar(args.pasta, int(args.ideias))
        else:
            ideas = json.loads(Path(args.ideias).read_text(encoding="utf-8"))
            data = pacote.capas(args.pasta, ideas["capas"], args.saida or args.pasta, julgado_por=ideas.get("julgado_por"))
    except (OSError, ValueError, KeyError, RuntimeError, subprocess.SubprocessError) as error:
        print(f"BLOQUEADO\n{error}")
        return 1
    for row in data["capas"]:
        points = row["pontos"]
        total = f"{points['total']} de 100" if points["total"] is not None else f"{points['medido']} de 50 medidos, falta julgar"
        print(f"capa {row['capa']} ({row['tipo']}): {total}; " + ("; ".join(row["avisos"]) or "ok") + ("; vetada" if row["vetada"] else ""))
    print(f"recomendada: {data['capa_recomendada'] or 'nenhuma'} (não prevê clique; o Founder pode vetar)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
