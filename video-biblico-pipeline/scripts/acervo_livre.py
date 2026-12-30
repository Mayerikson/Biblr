#!/usr/bin/env python3
"""Conta a filmagem livre no Wikimedia Commons para cada tema de um mercado. Sem chave e sem baixar vídeo.

    python scripts/acervo_livre.py --mercado br-youtube-animais --saida acervo.json

Usa a busca e a regra de licença do motor: só domínio público, CC0 e CC BY. Contar não é aprovar: quem olha as cenas é o motor.
"""
from __future__ import annotations

import argparse
import json
import sys
import time
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


def survey(themes: list[dict], search, wait: float = 1.0) -> dict:
    out = {}
    for theme in themes:
        try:
            rows = {r["id"]: r for r in search(theme["acervo"], "video", 60)}.values()
        except Exception as exc:   # sem resposta não é o mesmo que zero vídeos
            out[theme["id"]] = {"erro": type(exc).__name__}
        else:
            out[theme["id"]] = {"videos": len(rows), "itens": [{k: r[k] for k in ("titulo", "duracao", "licenca", "pagina")} for r in rows]}
        time.sleep(wait)
    return out


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--mercado", required=True)
    parser.add_argument("--saida", type=Path, required=True)
    parser.add_argument("--temas", default="", help="ids separados por vírgula; vazio conta todos")
    args = parser.parse_args(argv)
    from vbp.motor.cenas import commons
    profile = tomllib.loads((ROOT / "config/mercados" / f"{Path(args.mercado).name}.toml").read_text(encoding="utf-8"))
    data = survey([t for t in profile["temas"] if t.get("acervo") and (not args.temas or t["id"] in args.temas.split(","))], commons)
    args.saida.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps({k: v.get("videos", v.get("erro")) for k, v in data.items()}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
