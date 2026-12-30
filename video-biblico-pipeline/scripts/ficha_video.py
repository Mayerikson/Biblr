"""Ficha obrigatória de todo vídeo. Guia: docs/FICHA-DO-VIDEO.md

    python scripts/ficha_video.py criar PASTA/video.mp4 projeto=MVP7 metodo=motor idioma=pt-BR estilo_visual="cenas reais"
    python scripts/ficha_video.py anotar PASTA/video.mp4 canal=animais nota_do_founder=4 7d.views=1200
    python scripts/ficha_video.py conferir PASTA/video.mp4 [--para-publicar]
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from vbp import ficha


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("acao", choices=("criar", "anotar", "conferir"))
    parser.add_argument("video", type=Path)
    parser.add_argument("campos", nargs="*", help="campo=valor")
    parser.add_argument("--para-publicar", action="store_true")
    args = parser.parse_args()
    if any("=" not in item for item in args.campos):
        parser.error("escreva campo=valor")
    fields = dict(item.split("=", 1) for item in args.campos)
    try:
        if args.acao == "criar":
            run = os.environ.get("GITHUB_RUN_ID")
            link = f"{os.environ['GITHUB_SERVER_URL']}/{os.environ['GITHUB_REPOSITORY']}/actions/runs/{run}" if run else None
            ficha.criar(args.video, link, **fields)
        elif args.acao == "anotar":
            path = args.video.parent / ficha.NOME
            record = json.loads(path.read_text(encoding="utf-8"))
            for name, value in fields.items():
                ficha.anotar(record, name, value)
            ficha.salvar(path, record)
    except (OSError, ValueError, KeyError) as error:
        print(f"REPROVADO\n{error}")
        return 1
    errors = ficha.problemas(args.video, args.para_publicar)
    print("\n".join(["REPROVADO", *errors]) if errors else "FICHA OK")
    if not errors and (missing := ficha.problemas(args.video, True)):
        print("Antes de publicar: " + "; ".join(missing))
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
