"""Montagem no estilo aprovado com nota 4: tela cheia, cenas reais em movimento, legenda no tempo da fala e trilha própria."""
from __future__ import annotations

import json
import subprocess
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

from .texto import fold
from .voz import RATE as R

W, HT, FPS = 1920, 1080, 30
LEAD, END = .25, 1.7   # entrada antes da voz e respiro depois da última fala
FONTS = Path(__file__).with_name("fontes")
GOLD, WHITE, INK = (255, 206, 64, 255), (255, 255, 255, 255), (8, 10, 18, 255)


def timeline(script: dict, voice: dict) -> dict:
    """Início de cada cena, um pouco antes da fala dela, e duração total."""
    starts = [0.0] + [round(max(0, LEAD + words[0]["inicio"] - .12), 3) for words in voice["palavras"][1:]]
    total = LEAD + voice["duracao"] + END
    for i in range(1, len(starts)):
        starts[i] = max(starts[i], starts[i - 1] + .5)
    return {"inicios": starts, "total": round(total, 3)}


def needs(script: dict, voice: dict) -> list[float]:
    line = timeline(script, voice)
    ends = line["inicios"][1:] + [line["total"]]
    return [round(b - a, 2) for a, b in zip(line["inicios"], ends)]


def captions(script: dict, voice: dict, size: int = 30) -> list[dict]:
    """Blocos curtos, quebrados em pontuação ou no meio natural, cada um no tempo medido da fala."""
    rows = []
    for part, words in zip(script["trechos"], voice["palavras"]):
        strong, block = set(fold(str(part.get("destaque", ""))).split()), []
        groups = []
        for k, word in enumerate(words):
            block.append(word)
            text = " ".join(w["palavra"] for w in block)
            rest = " ".join(w["palavra"] for w in words[k + 1:])
            if not rest or word["palavra"][-1] in ".?!:;" or len(text) + 1 + len(words[k + 1]["palavra"]) > size or (word["palavra"][-1] == "," and len(text) > 9):
                groups.append(block)
                block = []
        if len(groups) > 1 and len(groups[-1]) == 1 and len(groups[-2]) > 2 and groups[-2][-1]["palavra"][-1] not in ".?!,;:":
            groups[-1].insert(0, groups[-2].pop())
        for group in groups:
            rows.append({"inicio": LEAD + group[0]["inicio"], "fim": LEAD + group[-1]["fim"] + .3,
                         "palavras": [(w["palavra"], fold(w["palavra"]) in strong and len(fold(w["palavra"])) > 2) for w in group]})
    for a, b in zip(rows, rows[1:]):
        a["fim"] = min(a["fim"], b["inicio"]) if b["inicio"] - a["fim"] < .25 else a["fim"]
    return rows


# ---------------------------------------------------------------- imagem
ease = lambda x: x * x * (3 - 2 * x)


def view(img, center, width):
    """Recorta a cena para a tela inteira. width é a parte da largura que aparece; nunca sobra borda."""
    h, w = img.shape[:2]
    width = min(width, 1.0, h * W / HT / w)
    k = W / (width * w)
    half_x, half_y = W / 2 / k / w, HT / 2 / k / h
    cx, cy = min(max(center[0], half_x), 1 - half_x), min(max(center[1], half_y), 1 - half_y)
    m = np.float32([[k, 0, W / 2 - cx * w * k], [0, k, HT / 2 - cy * h * k]])
    return cv2.warpAffine(img, m, (W, HT), flags=cv2.INTER_CUBIC if k > 1 else cv2.INTER_AREA, borderMode=cv2.BORDER_REPLICATE)


def grade(img, sat=1.1, con=1.07):
    x = img.astype(np.float32)
    g = x.mean(2, keepdims=True)
    return np.clip((g + (x - g) * sat - 110) * con + 108, 0, 255).astype(np.uint8)


def move(n: int, still: bool) -> tuple:
    """Movimento da câmera, alternado para duas cenas seguidas nunca andarem igual."""
    if not still:
        return ((.5, .5), (.5, .5), 1, .94) if n % 2 else ((.5, .5), (.5, .5), .94, 1)
    return [((.42, .55), (.56, .47), 1, .80), ((.60, .45), (.46, .52), .80, .98), ((.5, .70), (.5, .34), .92, .92), ((.35, .5), (.65, .5), .84, .84)][n % 4]


def frames(path: Path, need: int):
    if path.suffix != ".mp4":
        img = cv2.imread(str(path))
        if img is None:
            raise ValueError(f"imagem ilegível: {path.name}")
        if max(img.shape[:2]) > 4200:
            img = cv2.resize(img, None, fx=4200 / max(img.shape[:2]), fy=4200 / max(img.shape[:2]), interpolation=cv2.INTER_AREA)
        for _ in range(need):
            yield img
        return
    video, last = cv2.VideoCapture(str(path)), None
    for _ in range(need):
        ok, img = video.read()
        last = img if ok else last
        if last is None:
            raise ValueError(f"vídeo ilegível: {path.name}")
        yield last


def lettering(words: list, size: int = 68):
    font = ImageFont.truetype(str(FONTS / "Montserrat-Black.ttf"), size)
    wide = lambda ws: font.getlength(" ".join(w for w, _ in ws))
    rows = [words] if wide(words) <= 1500 else min(([words[:i], words[i:]] for i in range(1, len(words))), key=lambda r: max(map(wide, r)))
    line = int(size * 1.16)
    image, shade = Image.new("RGBA", (W, line * len(rows) + 60)), Image.new("L", (W, line * len(rows) + 60))
    draw, dark = ImageDraw.Draw(image), ImageDraw.Draw(shade)
    for i, row in enumerate(rows):
        x = (W - wide(row)) / 2
        for word, strong in row:
            dark.text((x, 20 + i * line), word, font=font, fill=255, stroke_width=9)
            draw.text((x, 20 + i * line), word, font=font, fill=GOLD if strong else WHITE, stroke_width=5, stroke_fill=INK)
            x += font.getlength(word + " ")
    return np.asarray(image).astype(np.float32), cv2.GaussianBlur(np.asarray(shade).astype(np.float32), (0, 0), 12) / 255 * .6


def card(number: dict):
    image = Image.new("RGBA", (W, 300))
    draw = ImageDraw.Draw(image)
    big, small = ImageFont.truetype(str(FONTS / "Montserrat-Black.ttf"), 170), ImageFont.truetype(str(FONTS / "Montserrat-ExtraBold.ttf"), 52)
    draw.text((W / 2, 120), number["valor"], font=big, anchor="mm", fill=GOLD, stroke_width=7, stroke_fill=INK)
    draw.text((W / 2, 240), number["rotulo"], font=small, anchor="mm", fill=WHITE, stroke_width=5, stroke_fill=INK)
    a = np.asarray(image).astype(np.float32)
    return a, cv2.GaussianBlur(a[..., 3], (0, 0), 14) / 255 * .5


def blend(frame, art, y, alpha=1.0, scale=1.0):
    a, s = art
    if scale != 1:
        h, w = a.shape[:2]
        m = cv2.getRotationMatrix2D((w / 2, h / 2), 0, scale)
        a, s = cv2.warpAffine(a, m, (w, h)), cv2.warpAffine(s, m, (w, h))
    h = min(a.shape[0], HT - y)
    part, al = frame[y:y + h].astype(np.float32) * (1 - s[:h, :, None] * alpha), a[:h, :, 3:] / 255 * alpha
    frame[y:y + h] = np.clip(part * (1 - al) + a[:h, :, 2::-1] * al, 0, 255).astype(np.uint8)


def render(script: dict, voice: dict, files: list[Path], target: Path) -> dict:
    line = timeline(script, voice)
    count = round(line["total"] * FPS)
    cuts = [round(t * FPS) for t in line["inicios"]] + [count]
    texts = captions(script, voice)
    for row in texts:
        row["arte"] = lettering(row["palavras"])
    cards = {n: card(p["numero"]) for n, p in enumerate(script["trechos"]) if p.get("numero")}
    yy, xx = np.mgrid[0:HT, 0:W].astype(np.float32)
    shade = 1 - .30 * np.clip(np.hypot((xx - W / 2) / W, (yy - HT / 2) / HT) * 1.25 - .25, 0, 1) ** 1.5
    shade = (shade * (1 - np.clip((yy - 760) / 260, 0, 1) * .36))[..., None]
    out = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{HT}", "-r", str(FPS), "-i", "-", "-vf", "noise=alls=3:allf=t,format=yuv420p",
                            "-c:v", "libx264", "-preset", "medium", "-b:v", "14M", "-maxrate", "20M", "-bufsize", "28M", "-colorspace", "bt709", "-color_primaries", "bt709",
                            "-color_trc", "bt709", str(target)], stdin=subprocess.PIPE)
    for n, file in enumerate(files):
        need = cuts[n + 1] - cuts[n]
        c0, c1, z0, z1 = move(n, file.suffix != ".mp4")
        for k, source in enumerate(frames(file, need)):
            t, p = (cuts[n] + k) / FPS, k / max(1, need - 1)
            punch = 1 - .05 * np.exp(-k / 2.6) if n else 1
            image = grade(view(source, [c0[j] + (c1[j] - c0[j]) * p for j in (0, 1)], z0 * (z1 / z0) ** p * punch))
            image = (image * shade).astype(np.uint8)
            if n in cards:
                blend(image, cards[n], 20, min(1, k / 5), .9 + .1 * ease(min(1, k / 7)))
            for row in texts:
                if row["inicio"] - .04 <= t < row["fim"] - .04:
                    x = min(1, (t - row["inicio"] + .04) / .13)
                    blend(image, row["arte"], 890 if row["arte"][0].shape[0] < 200 else 840, x, .86 + .14 * (1 - (1 - x) ** 3))
            if t > line["total"] - .55:
                image = (image * max(0, (line["total"] - t) / .55)).astype(np.uint8)
            out.stdin.write(image.tobytes())
    out.stdin.close()
    if out.wait():
        raise RuntimeError("o FFmpeg não fechou o vídeo")
    return {"quadros": count, "cortes": cuts, "legendas": [[round(r["inicio"], 2), round(r["fim"], 2), " ".join(w for w, _ in r["palavras"])] for r in texts]}


# ---------------------------------------------------------------- som
def band(x, lo, hi):
    X = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / R); return np.fft.irfft(X / (1 + (lo / np.maximum(f, 1)) ** 4) / (1 + (f / hi) ** 4), len(x))



def turning_point(starts: list[float], total: float) -> int:
    """A virada fica no corte mais perto de 45% do vídeo; o segundo ápice, perto de 78%."""
    return min(range(1, len(starts)), key=lambda i: abs(starts[i] - total * .45))


def music(starts: list[float], total: float, seed: int = 11):
    n = round(total * R)
    t, rng = np.arange(n) / R, np.random.default_rng(seed)
    hz = lambda m: 440 * 2 ** ((m - 69) / 12)
    gate = lambda a, b, r=.8, f=1.0: np.clip((t - a) / r + .5, 0, 1) * np.clip((b - t) / f + .5, 0, 1)
    left, right = np.zeros(n), np.zeros(n)
    turn = starts[turning_point(starts, total)]
    peak = min(starts[1:], key=lambda s: abs(s - total * .78))
    q1, q2 = min(starts[1:], key=lambda s: abs(s - turn * .5)), min(starts[1:], key=lambda s: abs(s - turn * .8))
    marks = sorted({-1.0, q1, q2, turn, (turn + peak) / 2, peak, (peak + total) / 2, total + 1})
    tones = [(38, 50, 57, 65), (34, 50, 58, 65), (33, 52, 57, 64), (38, 53, 57, 62, 69), (31, 50, 58, 62, 70), (33, 49, 57, 64, 69), (38, 50, 57, 66, 74)]
    chords = [(a, b, tones[min(i, len(tones) - 1)] if i < len(marks) - 2 else tones[-1]) for i, (a, b) in enumerate(zip(marks, marks[1:]))]
    for a, b, notes in chords:
        g = gate(a, b)
        for m in notes:
            for side, detune, track in ((0, -.05, left), (1, .06, right)):
                wave = sum(np.sin(2 * np.pi * hz(m + detune) * h * t + h * m + side) / h ** 2 for h in range(1, 6))
                track += wave * (1 + .18 * np.sin(2 * np.pi * (.13 + m % 5 * .03) * t + m)) * g * (.075 if m < 42 else .032)

    def put(x, at, gain, pan=.5):
        i = max(0, round(at * R))
        x = x[:max(0, n - i)] * gain
        left[i:i + len(x)] += x * (1 - pan) * 2
        right[i:i + len(x)] += x * pan * 2
    q = np.arange(int(R * 2.6)) / R
    bell = lambda m: (np.sin(2 * np.pi * hz(m) * q) + .35 * np.sin(4 * np.pi * hz(m) * q) * np.exp(-q * 3) + .12 * np.sin(6.02 * np.pi * hz(m) * q) * np.exp(-q * 6)) * np.exp(-q * 2.1) * np.clip(q / .006, 0, 1)
    beat, k, at = .54, 0, .3
    for a, b, notes in chords:
        up, at = [m + 12 for m in notes[1:]], max(at, a)
        while at < b and at < total - 1.6:
            put(bell(up[(k * 2 + k // 4) % len(up)]), at, .050 + .02 * (k % 4 == 0), .3 + .4 * (k % 2))
            k, at = k + 1, at + beat
    boom = np.sin(2 * np.pi * (44 * q + 2.2 * (1 - np.exp(-q * 14)))) * np.exp(-q * 2.4) + band(rng.normal(size=len(q)), 60, 700) * np.exp(-q * 9) * .5
    for at, gain in ((.02, .16), (turn, .42), (peak, .38)):
        put(boom, at, gain)
    for at in starts[1:]:
        m = int(R * .42)
        put(band(rng.normal(size=m), 500, 5200) * np.sin(np.pi * np.linspace(0, 1, m) ** 1.6) ** 2, at - .27, .030, rng.uniform(.3, .7))
    for at, length in ((turn, 1.1), (peak, 1.4)):
        m = int(R * length)
        put(band(rng.normal(size=m), 300, 6000) * np.linspace(0, 1, m) ** 2.6, at - length, .09)
    tail, out = np.arange(int(R * 2.2)) / R, []
    for x in (left, right):
        room = band(rng.normal(size=len(tail)), 200, 5000) * np.exp(-tail * 2.6)
        room /= np.sqrt((room ** 2).sum())
        z = n + len(tail)
        out.append(x * .85 + np.fft.irfft(np.fft.rfft(x, z) * np.fft.rfft(room, z), z)[:n] * .30)
    return np.stack(out, 1) * np.clip((total - t) / 1.1, 0, 1)[:, None]


def sound(script: dict, voice: dict, audio, target: Path) -> dict:
    line = timeline(script, voice)
    score = music(line["inicios"], line["total"])
    n = len(score)
    speech = np.zeros(n)
    at = round(LEAD * R)
    speech[at:at + len(audio)] += audio[:n - at]
    window = np.ones(int(R * .18)) / int(R * .18)
    z = n + len(window)
    spoken = np.fft.irfft(np.fft.rfft((np.abs(speech) > .012).astype(float), z) * np.fft.rfft(window, z), z)[:n]
    spoken = np.clip(np.roll(spoken, -int(R * .12)) * 2.2, 0, 1)
    mixed = speech[:, None] + score * .62 * (10 ** (-6.5 * spoken / 20))[:, None]
    raw = target.with_suffix(".f32")
    mixed.astype("<f4").tofile(raw)
    take = ["ffmpeg", "-hide_banner", "-nostats", "-y", "-f", "f32le", "-ar", str(R), "-ac", "2", "-i", str(raw)]
    goal = "loudnorm=I=-15:TP=-1.5:LRA=11"
    log = subprocess.run([*take, "-af", goal + ":print_format=json", "-f", "null", "-"], capture_output=True, text=True, check=True).stderr
    m = json.loads(log[log.rindex("{"):log.rindex("}") + 1])
    subprocess.run([*take, "-af", f"{goal}:measured_I={m['input_i']}:measured_TP={m['input_tp']}:measured_LRA={m['input_lra']}:measured_thresh={m['input_thresh']}:"
                    f"offset={m['target_offset']}:linear=true", "-ar", str(R), "-c:a", "pcm_s24le", str(target)], capture_output=True, check=True)
    raw.unlink()
    return {"alvo_lufs": -15}


def close(video: Path, audio: Path, target: Path) -> None:
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(video), "-i", str(audio), "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest",
                    "-movflags", "+faststart", str(target)], check=True)
