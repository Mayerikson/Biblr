"""Imagem firme: mede o tremido da câmera e estabiliza a filmagem amadora antes da montagem.

O tremido é o vaivém rápido da câmera. Um passeio suave da câmera não conta, porque é comparado com a própria média de meio segundo.
"""
from __future__ import annotations

import subprocess
import tempfile
from pathlib import Path

LEVE = .6          # abaixo disto a filmagem já é firme e não é mexida
MAX_TREMIDO = 3.0  # acima disto a cena não entra no vídeo (pixels por quadro, em tela de 1920)


def tremido(path: Path) -> float:
    """Vaivém médio da câmera, em pixels por quadro numa tela de 1920 de largura."""
    import cv2
    import numpy as np
    clip, last, steps = cv2.VideoCapture(str(path)), None, []
    while True:
        ok, image = clip.read()
        if not ok:
            break
        gray = cv2.cvtColor(cv2.resize(image, (640, 360)), cv2.COLOR_BGR2GRAY)
        if last is not None:
            step, points = None, cv2.goodFeaturesToTrack(last, 300, .01, 8)
            if points is not None and len(points) >= 12:
                moved, found, _ = cv2.calcOpticalFlowPyrLK(last, gray, points, None)
                keep = found.ravel() == 1
                if keep.sum() >= 12:
                    matrix, _ = cv2.estimateAffinePartial2D(points[keep], moved[keep], method=cv2.RANSAC)
                    if matrix is not None:   # quanto o centro da tela andou
                        step = matrix @ np.array([320, 180, 1.0]) - (320, 180)
            steps.append(step if step is not None else (steps[-1] if steps else np.zeros(2)))
        last = gray
    clip.release()
    if len(steps) < 8:
        return 0.0
    path_, size = np.array(steps), 15
    pad = np.pad(path_, ((size // 2, size // 2), (0, 0)), mode="edge")
    smooth = np.stack([np.convolve(pad[:, k], np.ones(size) / size, "valid") for k in (0, 1)], 1)
    return round(float(np.hypot(*(path_ - smooth).T).mean()) * 3, 2)


def estabilizar(path: Path) -> dict:
    """Troca o arquivo pela versão firme só quando ela é mesmo melhor. Sem o filtro no FFmpeg, deixa como está."""
    before = tremido(path)
    out = {"antes": before, "depois": before, "estabilizada": False}
    if before < LEVE:
        return out
    with tempfile.TemporaryDirectory() as box:
        target = Path(box) / "firme.mp4"
        run = lambda *more: subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(path.resolve()), "-an", *more], cwd=box, capture_output=True, timeout=900).returncode == 0
        done = (run("-vf", "vidstabdetect=shakiness=8:accuracy=15:result=mapa.trf", "-f", "null", "-")
                and run("-vf", "vidstabtransform=input=mapa.trf:smoothing=30:optzoom=1:maxshift=160:interpol=bicubic,unsharp=5:5:0.4", "-c:v", "libx264", "-preset", "veryfast", "-crf", "15",
                        "-pix_fmt", "yuv420p", str(target)))
        if done and target.is_file() and (after := tremido(target)) < before * .85:   # ganho pequeno não vale comprimir de novo
            path.write_bytes(target.read_bytes())
            out |= {"depois": after, "estabilizada": True}
    return out
