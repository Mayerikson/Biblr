#!/usr/bin/env python3
"""Confere o formato de retenção de um roteiro. Sem rede e sem modelo.

    python scripts/check_retention.py roteiro.json [--palavras-por-minuto 140]
Sai com 1 se o roteiro for reprovado.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from vbp import retention  # noqa: E402
from vbp.config import Config  # noqa: E402


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("roteiro", type=Path)
    parser.add_argument("--palavras-por-minuto", type=int, default=140)
    args = parser.parse_args(argv)
    if args.palavras_por_minuto < 60:
        parser.error("palavras por minuto deve ser 60 ou mais")
    try:
        script = json.loads(args.roteiro.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError) as exc:
        print(f"REPROVADO: não consegui ler o roteiro ({exc})")
        return 1
    checks = retention.check(script, Config({"video": {"palavras_por_minuto": args.palavras_por_minuto}}))
    bad = [c for c in checks if c["status"] == "FAIL"]
    print("\n".join(f"{'REPROVADO' if c['status'] == 'FAIL' else 'ok       '} {c['check']}"
                    f"{': ' + c['detail'] if c['detail'] else ''}" for c in checks))
    print("Resultado: " + ("REPROVADO" if bad else "APROVADO no formato; a nota da história é sua"))
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main())
