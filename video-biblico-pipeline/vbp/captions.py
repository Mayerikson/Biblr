"""Legenda gravada na imagem, a partir do mesmo SRT entregue com o vídeo.

O texto é desenhado com Pillow e sobreposto depois do movimento de câmera, então fica parado.
Não depende de libass nem de fonte embutida no FFmpeg.
"""
from __future__ import annotations

import re
from pathlib import Path

STAMP = re.compile(r"(\d+):(\d{2}):(\d{2}),(\d{3}) --> (\d+):(\d{2}):(\d{2}),(\d{3})")


def layout(width: int, height: int) -> dict:
    """No vertical, os 20% de baixo e os 10% de cima ficam livres para os botões dos aplicativos."""
    tall = height > width
    return {"words": 6 if tall else 10, "bottom": round(height * (.78 if tall else .93)),
            "band": round(height * (.16 if tall else .2)), "side": round(width * .07),
            "size": max(10, round(height * (.036 if tall else .055)))}


def read_cues(srt: str) -> list[tuple[int, int, str]]:
    """(início, fim, texto) em milissegundos."""
    cues = []
    for block in re.split(r"\n[ \t]*\n", srt.replace("\r\n", "\n").strip()):
        lines = block.splitlines()
        match = STAMP.fullmatch(lines[1].strip()) if len(lines) > 2 else None
        if not match:
            continue
        a = list(map(int, match.groups()))
        start, end = (((h * 60 + m) * 60 + s) * 1000 + ms for h, m, s, ms in (a[:4], a[4:]))
        text = " ".join(" ".join(lines[2:]).split())
        if text and end > start:
            cues.append((start, end, text))
    return cues


def split_cues(cues: list[tuple[int, int, str]], max_words: int) -> list[tuple[int, int, str]]:
    """Blocos curtos para ler no celular; o tempo de cada um é proporcional às palavras."""
    from .media import caption_chunks
    out = []
    for start, end, text in cues:
        chunks, words, done = caption_chunks(text.split(), max_words), len(text.split()), 0
        for chunk in chunks:
            begin = start + round((end - start) * done / words)
            done += len(chunk)
            out.append((begin, start + round((end - start) * done / words), " ".join(chunk)))
    return out


def draw(text: str, width: int, spec: dict):
    """Faixa transparente com até duas linhas. Diminui a letra antes de cortar qualquer palavra."""
    from PIL import Image, ImageDraw
    from .thumbnail import _font
    band = Image.new("RGBA", (width, spec["band"]), (0, 0, 0, 0))
    pen, words = ImageDraw.Draw(band), text.split()
    options = [text] + [" ".join(words[:i]) + "\n" + " ".join(words[i:]) for i in range(1, len(words))]
    for size in range(spec["size"], max(6, spec["size"] // 3) - 1, -1):
        font, stroke = _font(size), max(1, size // 9)
        fits = []
        for option in options:
            box = pen.multiline_textbbox((0, 0), option, font=font, stroke_width=stroke, spacing=size // 5, align="center")
            if box[2] - box[0] <= width - 2 * spec["side"] and box[3] - box[1] <= spec["band"]:
                fits.append((option.count("\n"), box[2] - box[0], option, box))
        if fits:  # uma linha se couber; senão, as duas mais equilibradas
            _, _, option, box = min(fits)
            pen.multiline_text(((width - box[0] - box[2]) / 2, spec["band"] - box[3]), option, font=font, fill="white",
                               stroke_width=stroke, stroke_fill="black", spacing=size // 5, align="center")
            return band
    raise ValueError(f"legenda não cabe na tela: '{text[:40]}'")


def overlay_track(srt: str, width: int, height: int, folder: Path) -> tuple[Path, int, int]:
    """Grava as faixas e a lista do FFmpeg. Devolve a lista, a posição vertical e quantos blocos há."""
    from PIL import Image
    spec = layout(width, height)
    cues = split_cues(read_cues(srt), spec["words"])
    Image.new("RGBA", (width, spec["band"]), (0, 0, 0, 0)).save(folder / "vazio.png")
    lines, clock = ["ffconcat version 1.0"], 0

    def show(name: str, milliseconds: int) -> None:
        lines.extend([f"file {name}", f"duration {milliseconds / 1000:.3f}"])

    for index, (start, end, text) in enumerate(cues):
        if start > clock:
            show("vazio.png", start - clock)
        name = f"legenda_{index:05d}.png"
        draw(text, width, spec).save(folder / name)
        show(name, end - max(start, clock))
        clock = end
    show("vazio.png", 60_000)  # passa do fim do vídeo; o corte é do próprio vídeo
    lines.append("file vazio.png")
    track = folder / "legendas.ffconcat"
    track.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return track, spec["bottom"] - spec["band"], len(cues)
