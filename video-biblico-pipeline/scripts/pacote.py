"""Pacote de postagem (MVP12). Hoje faz as capas; não publica nada.

python scripts/pacote.py quadros PASTA                      lista os instantes sem legenda gravada
python scripts/pacote.py capas PASTA IDEIAS.json --saida X  faz as três capas e a folha de celular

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
    parser.add_argument("acao", choices=("quadros", "capas"))
    parser.add_argument("pasta", type=Path)
    parser.add_argument("ideias", type=Path, nargs="?")
    parser.add_argument("--saida", type=Path)
    args = parser.parse_args()
    if args.acao == "capas" and not args.ideias:
        parser.error("informe o arquivo de ideias")
    try:
        if args.acao == "quadros":
            free = getattr(pacote.Pasta(args.pasta), "limpos", None)
            print(" ".join(map(str, free)) if free else "quadros.zip já vem sem legenda: use o número da cena")
            return 0
        ideias = json.loads(args.ideias.read_text(encoding="utf-8"))["capas"]
        data = pacote.capas(args.pasta, ideias, args.saida or args.pasta)
    except (OSError, ValueError, KeyError, RuntimeError, subprocess.SubprocessError) as error:
        print(f"BLOQUEADO\n{error}")
        return 1
    for row in data["capas"]:
        print(f"capa {row['capa']} ({row['tipo']}): " + ("; ".join(row["avisos"]) or "ok"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
