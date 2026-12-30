"""Salmos do MVP 3: um arquivo de dados entra, um vídeo desenhado em tela cheia sai. Sem chave, sem modelo e sem assistente.

    python scripts/mvp3_salmos.py conferir docs/mvp3/salmos/salmo-121.json
    python scripts/mvp3_salmos.py fazer docs/mvp3/salmos/salmo-121.json PASTA

Nada é publicado. A nota do vídeo é do Founder.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


def loudness(source: list[str]) -> float:
    log = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", *source, "-vn", "-af", "ebur128", "-f", "null", "-"], capture_output=True, text=True, check=True).stderr
    return float(re.findall(r"I:\s+(-?[\d.]+) LUFS", log)[-1])


def make(data: dict, folder: Path) -> dict:
    import cv2
    from vbp.motor import salmos
    from vbp.motor.voz import RATE
    line, folder = salmos.times(data), Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    image, raw, video = folder / "imagem.mp4", folder / "som.f32", folder / "video.mp4"
    stage = salmos.Palco(data, line)
    frames = salmos.render(stage, image)
    salmos.score(data, line).astype("<f4").tofile(raw)
    gain = salmos.VOLUME - loudness(["-f", "f32le", "-ar", str(RATE), "-ac", "2", "-i", str(raw)])   # um ganho só: o som não sobe e desce
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(image), "-f", "f32le", "-ar", str(RATE), "-ac", "2", "-i", str(raw), "-map", "0:v", "-map", "1:a", "-af", f"volume={gain:.2f}dB,alimiter=limit=0.84:level=0",
                    "-ar", str(RATE), "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", str(video)], check=True)
    loud = loudness(["-i", str(video)])
    film = cv2.VideoCapture(str(video))
    size, count = (int(film.get(3)), int(film.get(4))), int(film.get(7))
    checks = {"tamanho": f"{size[0]}x{size[1]}", "duração": f"{count / salmos.FPS:.1f} s", "volume": f"{loud} LUFS", "menor contraste do texto": min(stage.contrast)}
    if size != salmos.OUT or count != frames or abs(loud - salmos.VOLUME) > 1.5 or min(stage.contrast) < 4.5:
        raise ValueError(f"o vídeo não passou na conferência: {checks}")
    image.unlink()
    raw.unlink()
    (folder / "relatorio.md").write_text("\n".join([f"# {data['titulo']}", "", "Desenhado pelo motor, sem assistente. **Custo:** R$ 0. **Voz:** não. **Publicado:** não.", "",
        "**Conferências:** " + "; ".join(f"{k}: {v}" for k, v in checks.items()), "", f"**Versículos:** {data['referencia']}. {data['traducao']}", "", "## Texto", "", *(f"- {p['fala']}" for p in data["trechos"])]) + "\n",
        encoding="utf-8")
    (folder / "dossie.json").write_text(json.dumps({"schema": "biblr.dossie-salmo.v1", "gerado_em": datetime.now(timezone.utc).isoformat(timespec="seconds"), "video_sha256": hashlib.sha256(video.read_bytes()).hexdigest(),
        "dados": data, "tempos": line, "figura": "scripts/mvp3_atlas.py", "trilha": "composta por vbp/motor/salmos.py", "fonte": "Lora, OFL", "conferencias": checks, "custo_brl": 0, "assistente": False, "publicado": False,
        "nota_do_founder": None}, ensure_ascii=False, indent=1), encoding="utf-8")
    return checks


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("acao", choices=("conferir", "fazer"))
    parser.add_argument("arquivo", type=Path)
    parser.add_argument("pasta", type=Path, nargs="?")
    args = parser.parse_args()
    from vbp.motor import salmos
    data = json.loads(args.arquivo.read_text(encoding="utf-8"))
    errors = salmos.check(data)
    print("\n".join(["REPROVADO", *errors]) if errors else "CONFERE")
    if errors or args.acao == "conferir":
        return 1 if errors else 0
    if not args.pasta:
        parser.error("falta a PASTA")
    print(json.dumps(make(data, args.pasta), ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
