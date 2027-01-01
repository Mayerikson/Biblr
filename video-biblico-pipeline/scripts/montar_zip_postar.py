"""Monta o zip do programa de dois cliques para Windows (MVP12, tarefa 5, etapa 2).

python scripts/montar_zip_postar.py RODAS SAIDA.zip [--inicio inicio.json]

RODAS é uma pasta com os pacotes oficiais do Pillow para Windows, de cada Python aceito:
    python -m pip download Pillow --no-deps --only-binary=:all: --platform win_amd64 --python-version 315 -d RODAS
e o tzdata, a tabela de fusos horários que o Windows não tem:
    python -m pip download tzdata --no-deps -d RODAS
--inicio põe no zip a pasta dos vídeos e a lista do que já foi postado. É particular: fica fora deste repositório, e o zip também.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
NOME = "BIBLR-POSTAR"
SCRIPTS = ("postar.py", "pacote.py", "publicar.py")
FONTES = ("motor/fontes/Montserrat-Black.ttf", "motor/fontes/OFL.txt")


def texto_windows(path: Path) -> bytes:
    """Bloco de Notas abre com acento e quebra de linha certos."""
    return path.read_text(encoding="utf-8").replace("\n", "\r\n").encode("utf-8-sig")


def montar(wheels: Path, target: Path, start: Path | None = None) -> list[str]:
    found = {re.search(r"-cp(3\d+)-", p.name)[1]: p for p in sorted(wheels.glob("pillow-*win_amd64.whl"))}
    if not found:
        raise ValueError("não achei o Pillow para Windows na pasta RODAS")
    zones = sorted(wheels.glob("tzdata-*.whl"))
    if not zones:
        raise ValueError("não achei o tzdata na pasta RODAS")
    source = ROOT / "postar-windows"
    with zipfile.ZipFile(target, "x", zipfile.ZIP_DEFLATED, compresslevel=9) as out:
        out.writestr(f"{NOME}/ABRIR.bat", (source / "ABRIR.bat").read_bytes().replace(b"\r\n", b"\n").replace(b"\n", b"\r\n"))
        out.writestr(f"{NOME}/LEIA-PRIMEIRO.txt", texto_windows(source / "textos" / "LEIA-PRIMEIRO.txt"))
        out.writestr(f"{NOME}/ffmpeg/COLOQUE-AQUI.txt", texto_windows(source / "textos" / "ffmpeg-COLOQUE-AQUI.txt"))
        inner = f"{NOME}/programa"
        for name in ("abrir.py", "checar_python.py"):
            out.write(source / name, f"{inner}/{name}")
        for name in ("falta-python.txt", "falta-ffmpeg.txt"):      # lidos pela janela preta: sem a marca do Bloco de Notas
            out.writestr(f"{inner}/textos/{name}", (source / "textos" / name).read_text(encoding="utf-8").replace("\n", "\r\n").encode("utf-8"))
        for name in SCRIPTS:
            out.write(ROOT / "scripts" / name, f"{inner}/scripts/{name}")
        for path in sorted([*(ROOT / "vbp").rglob("*.py"), *(ROOT / "vbp" / n for n in FONTES)]):
            out.write(path, f"{inner}/{path.relative_to(ROOT).as_posix()}")
        for version, wheel in [*((f"cp{v}", p) for v, p in found.items()), ("comum", zones[-1])]:
            with zipfile.ZipFile(wheel) as package:
                for name in package.namelist():
                    if not name.endswith("/"):
                        out.writestr(f"{inner}/bibliotecas/{version}/{name}", package.read(name))
        if start:
            json.loads(start.read_text(encoding="utf-8"))
            out.write(start, f"{inner}/inicio.json")
    return sorted(found)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("rodas", type=Path)
    parser.add_argument("saida", type=Path)
    parser.add_argument("--inicio", type=Path)
    args = parser.parse_args()
    try:
        print("zip pronto, para o Python:", ", ".join(f"3.{v[1:]}" for v in montar(args.rodas, args.saida, args.inicio)))
    except (OSError, ValueError) as error:
        sys.exit(f"PAROU. {error}")
