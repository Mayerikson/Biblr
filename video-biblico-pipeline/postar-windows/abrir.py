"""Chamado pelo ABRIR.bat. Acha o que veio no zip e abre scripts/postar.py. Não instala nada."""
import os
import shutil
import sys
import traceback
from datetime import datetime
from pathlib import Path

AQUI = Path(__file__).resolve().parent
sys.dont_write_bytecode = True
sys.path[:0] = [str(AQUI / "scripts"), str(AQUI), str(AQUI / "bibliotecas" / f"cp{sys.version_info[0]}{sys.version_info[1]}"),
                str(AQUI / "bibliotecas" / "comum")]


def achar_ffmpeg() -> bool:
    """Na pasta ffmpeg ao lado do ABRIR.bat, em qualquer nível, ou já instalado no computador."""
    for found in sorted((AQUI.parent / "ffmpeg").rglob("ffmpeg.exe")):
        if (found.parent / "ffprobe.exe").is_file():
            os.environ["PATH"] = str(found.parent) + os.pathsep + os.environ.get("PATH", "")
            return True
    return bool(shutil.which("ffmpeg") and shutil.which("ffprobe"))


def main() -> int:
    print("PASTA POSTAR\nMonto o pacote do vídeo. Não publico nada e só leio a pasta do vídeo.\n")
    if not achar_ffmpeg():
        print((AQUI / "textos" / "falta-ffmpeg.txt").read_text(encoding="utf-8"))
        return 1
    try:
        import postar

        dropped = os.environ.get("BIBLR_PASTA")
        return postar.main([dropped] if dropped else [])
    except Exception:      # qualquer defeito do programa vira um aviso simples, com o registro guardado
        path = Path.home() / f"biblr-postar-erro-{datetime.now():%Y%m%d-%H%M%S}.txt"
        path.write_text(traceback.format_exc(), encoding="utf-8")
        print(f"PAROU. O programa teve um defeito. Nada foi publicado.\nMande este arquivo para o Claude: {path}")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
