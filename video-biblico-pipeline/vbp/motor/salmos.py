"""Modo salmo do motor: um arquivo de dados entra, um vídeo desenhado em tela cheia sai. Sem modelo de imagem e sem assistente.

A pessoa vem do Atlas (scripts/mvp3_atlas.py, nota 4 do Founder). Aqui ficam só a paisagem, a luz, o ninho e a trilha.
Um salmo novo escolhe entre os cenários e as luzes que já existem; não precisa de desenho novo.
"""
from __future__ import annotations

import math
import subprocess
import sys
import types
from functools import lru_cache
from itertools import combinations
from pathlib import Path

import numpy as np

from .. import retention
from ..config import Config
from .voz import RATE as R

W, H, OUT, FPS = 1280, 720, (1920, 1080), 24
ROOT = Path(__file__).resolve().parents[2]
FONT = Path(__file__).with_name("fontes") / "Lora-Variable.ttf"
RITMO = 105   # palavras por minuto para ler na tela, sem pressa
TROCA = 3.0          # segundos para uma luz virar a outra
CHAO = 596
PARTES = ("sol", "estrelas", "nuvens", "chuva", "vale", "companhia", "agua")
# cores: céu alto, céu baixo, monte longe, monte perto, chão, névoa; depois as PARTES, de 0 a 1
LUZES = {
    "dia":        ("7fb2c9 fbe3b0 9db7a5 6d9366 4c7a45 fdeccb", 1, 0, 0, 0, 0, 0, 1),
    "entardecer": ("2f3a5c c9785e 5d5a72 3a4350 2a3638 a9736d", .25, .2, .1, 0, 0, 0, .4),
    "noite":      ("121a38 343c66 2a3358 1c2540 131b2a 333c62", 0, 1, .1, 0, 0, 0, 0),
    "vale":       ("121a38 343c66 2a3358 1c2540 131b2a 333c62", 0, 1, 0, 0, 1, 0, 0),
    "tempestade": ("0f1630 2c3557 222b4b 171f38 0e1424 2b3353", 0, 0, 1, 1, 0, 0, 0),
    "luz":        ("1c2548 6d4f63 3a3c60 262d44 171f2b 70556a", 0, .6, .4, .4, .7, 1, 0),
    "amanhecer":  ("74a6c8 ffdf9f 9aa8a4 6c8a6c 4a6c46 ffe6b4", 1, 0, .1, 0, 0, .15, 1),
}
CENARIOS = {"caminho", "ninho"}
ACOES = {"mae_chega", "asa_cobre", "coracao", "filhote_sai", "para", "anda"}
PESSOAS = {  # medidas e cores no formato do Atlas
    "pastor": {"altura": 1, "cor": [.17, .33, .42], "cajado": True, "veu": [.86, .78, .60], "faixa": [.72, .46, .14], "barba": None, "barba_tamanho": 0, "curvado": .02,
               "rosto": {"sobrancelha": [.11, .07, .05], "grossura": .006}},
    "viajante": {"altura": 1, "cor": [.42, .20, .15], "cajado": True, "veu": [.78, .68, .50], "faixa": [.24, .15, .09], "barba": [.16, .11, .08], "barba_tamanho": .06, "curvado": .03,
                 "tunica": [.78, .70, .54], "bolsa": True, "rosto": {"sobrancelha": [.11, .07, .05], "grossura": .0072}},
}


def ease(t, a, b):
    u = np.clip((t - a) / max(b - a, 1e-6), 0, 1)
    return u * u * (3 - 2 * u)


# ---------------------------------------------------------------- dados

def check(data: object) -> list[str]:
    """Recusa o que o motor não sabe desenhar e o roteiro fora do formato. Não julga se a história toca."""
    parts = data.get("trechos") if isinstance(data, dict) else None
    if not isinstance(parts, list) or len(parts) < 5 or not all(isinstance(p, dict) and str(p.get("fala", "")).strip() for p in parts):
        return ["o salmo precisa de cinco trechos ou mais, cada um com 'fala'"]
    errors = [f"{k} é obrigatório" for k in ("titulo", "referencia", "traducao", "credito") if not str(data.get(k, "")).strip()]
    if data.get("cenario") not in CENARIOS:
        errors.append(f"cenário desconhecido; use {', '.join(sorted(CENARIOS))}")
    if data.get("cenario") == "caminho" and data.get("pessoa") not in PESSOAS:
        errors.append(f"pessoa desconhecida; use {', '.join(sorted(PESSOAS))}")
    for n, p in enumerate(parts, 1):
        if p.get("luz") not in LUZES:
            errors.append(f"trecho {n}: luz desconhecida; use {', '.join(LUZES)}")
        if p.get("acao") is not None and p["acao"] not in ACOES:
            errors.append(f"trecho {n}: ação desconhecida; use {', '.join(sorted(ACOES))}")
        if type(p.get("pausa", 0)) not in (int, float) or not 0 <= p.get("pausa", 0) <= 3:
            errors.append(f"trecho {n}: a pausa vai de 0 a 3 segundos")
        if len(str(p["fala"]).split()) > 22:
            errors.append(f"trecho {n}: longo demais para uma tela")
    lights = [p.get("luz") for p in parts]
    if lights[-1] != "amanhecer" or not {"noite", "vale", "tempestade"} & set(lights):
        errors.append("o salmo passa pelo escuro e termina no amanhecer")
    if not any(p.get("forte") for p in parts):
        errors.append("marque com 'forte' o verso que fica")
    lines = [p["fala"] for p in parts]
    third = max(2, len(lines) // 3)
    shape = {"titulo": data.get("titulo"), "gancho": " ".join(lines[:2]), "secoes": [{"texto": " ".join(lines[2:third + 2])}, {"texto": " ".join(lines[third + 2:-2])}],
             "conclusao": " ".join(lines[-2:]), "retencao": data.get("retencao")}
    return errors + [c["detail"] for c in retention.check(shape, Config({"video": {"palavras_por_minuto": RITMO}})) if c["status"] == "FAIL"]


def times(data: dict) -> dict:
    """Começo e fim de cada trecho na tela, pelo tempo de leitura."""
    clock, rows = 1.0, []
    for p in data["trechos"]:
        size = max(1.7, len(p["fala"].split()) * 60 / RITMO) + (.6 if p.get("forte") else 0)
        rows.append([clock, clock + size])
        clock += size + .45 + p.get("pausa", 0)
    return {"trechos": [[round(a, 3), round(b, 3)] for a, b in rows], "total": round(rows[-1][1] + 4.4, 3)}


def mood(data: dict, line: dict, t: float):
    """Cores e intensidades no instante t, com a passagem suave de uma luz para a outra."""
    now = _light(data["trechos"][0]["luz"])
    for p, (a, _) in zip(data["trechos"][1:], line["trechos"][1:]):
        if t <= a - .5:
            break
        now = now + (_light(p["luz"]) - now) * ease(t, a - .5, a - .5 + TROCA)
    on = dict(zip(PARTES, map(float, now[18:])))
    if not any(p["luz"] == "tempestade" for p in data["trechos"]):   # a luz só traz resto de chuva quando houve tempestade
        on["chuva"] = on["nuvens"] = 0.0
    return now[:18].reshape(6, 3), on


@lru_cache(None)
def _light(name):
    colours, *rest = LUZES[name]
    return np.array([int(c[i:i + 2], 16) / 255 for c in colours.split() for i in (0, 2, 4)] + rest, np.float32)


def event(data: dict, line: dict, name: str) -> float | None:
    return next((a for p, (a, _) in zip(data["trechos"], line["trechos"]) if p.get("acao") == name), None)


# ---------------------------------------------------------------- desenho

def ridge(scale, amp, seed, rough=.45, n=16000):
    r, x, out = np.random.default_rng(seed), np.arange(n), np.zeros(n)
    for _ in range(6):
        pts = r.uniform(-1, 1, int(n / scale) + 4)
        i = (x / scale).astype(int)
        f = x / scale - i
        f = f * f * (3 - 2 * f)
        out += amp * (pts[i] * (1 - f) + pts[i + 1] * f)
        amp, scale = amp * rough, scale / 2.1
    return out.astype(np.float32)


class Palco:
    def __init__(self, data: dict, line: dict):
        import cv2
        self.cv, self.data, self.line = cv2, data, line
        self.y, self.x = np.arange(H, dtype=np.float32)[:, None], np.arange(W, dtype=np.float32)[None, :]
        rng = np.random.default_rng(data.get("semente", 23))
        s = data.get("semente", 23)
        self.hills = [ridge(420, 70, s + 1), ridge(360, 62, s + 2, .42), ridge(300, 46, s + 3, .4), ridge(260, 20, s + 4, .35), ridge(150, 60, s + 5, .55), ridge(150, 60, s + 6, .55)]
        self.stars = [(int(rng.uniform(0, W - 2)), int(rng.uniform(0, 330)), rng.uniform(.6, 1.5), rng.uniform(0, 6)) for _ in range(120)]
        self.drops = [(rng.uniform(-200, W + 200), rng.uniform(0, H), rng.uniform(.6, 1.25)) for _ in range(330)]
        cloud, k = np.zeros((H, 2600), np.float32), 1.0
        for size in (260, 130, 62, 30, 14):
            cloud += k * cv2.resize(rng.random((H // (size // 2) + 3, 2600 // size + 3)).astype(np.float32), (2600, H), interpolation=cv2.INTER_CUBIC)
            k *= .55
        self.cloud = np.clip(((cloud - cloud.min()) / np.ptp(cloud) - .38) * 2.6, 0, 1)
        grain = cv2.GaussianBlur(rng.normal(size=(H, W)).astype(np.float32), (0, 0), 1.1)
        self.grain = grain / grain.std() * .007
        self.vignette = np.clip(1 - .34 * (((self.x - W / 2) / (W * .75)) ** 2 + ((self.y - H / 2) / (H * .72)) ** 2), .35, 1)[..., None]
        self.steps = self._walk()
        self.texts = [self._text(p) for p in data["trechos"]]
        self.flashes = self.flashes_at(data, line)
        self.credit = self._credit(data["credito"])
        self.contrast = [self._readable(n) for n in range(len(self.texts))]

    def _readable(self, n, goal=4.5):
        """Conserto automático: escurece o fundo da letra até o contraste passar de 4,5, o mínimo de leitura da WCAG."""
        a, b = self.line["trechos"][n]
        art, dark = self.texts[n]
        light = lambda c: float(np.dot(((np.asarray(c, float) / 255 + .055) / 1.055) ** 2.4, (.2126, .7152, .0722)))  # noqa: E731
        ink, zone = light(art[art[..., 3] > 250][0, :3]), dark[..., 0] > dark.max() * .85
        back = self.frame((a + b) / 2, texts=False)[:460][zone].astype(np.float32)
        for force in (1, 1.12, 1.24, 1.36):
            k = np.minimum(.98, dark[zone] * force)
            ratio = (ink + .05) / (light(np.percentile(back * (1 - k) + np.float32([12, 16, 30]) * k, 95, axis=0)) + .05)
            if ratio >= goal:
                break
        self.texts[n] = (art, np.minimum(.98, dark * force))
        return round(ratio, 1)

    @staticmethod
    def flashes_at(data, line):
        """Poucos clarões, longe um do outro: nada que pisque."""
        return [a + 1.2 for p, (a, _) in zip(data["trechos"], line["trechos"]) if p["luz"] == "tempestade"][::3][:3]

    def _walk(self):
        """Distância andada a cada décimo de segundo. A pessoa para e volta a andar quando o salmo pede."""
        t = np.arange(0, self.line["total"] + 1, .1)
        pace = np.ones_like(t)
        for p, (a, _) in zip(self.data["trechos"], self.line["trechos"]):
            if p.get("acao") in ("para", "anda"):
                goal = 0 if p["acao"] == "para" else 1
                pace += (goal - pace) * ease(t, a, a + 1.6)
        pace *= 1 - ease(t, self.line["total"] - 4, self.line["total"] - 2)
        return t, np.cumsum(pace) * .1 * 46, pace

    def _hill(self, n, offset):
        i = np.arange(W) + offset
        k = np.floor(i).astype(int)
        f = (i - k).astype(np.float32)
        r = self.hills[n]
        return r[k % len(r)] * (1 - f) + r[(k + 1) % len(r)] * f

    def _land(self, img, top, colour, fog, depth, amount):
        under = np.clip(self.y - top[None, :] + .5, 0, 1)[..., None]
        haze = (np.clip((self.y - top[None, :]) / depth, 0, 1) * amount)[..., None]
        return img * (1 - under) + (colour * (1 - haze) + fog * haze) * under

    def _text(self, part):
        """O trecho inteiro no alto da tela, em linhas equilibradas; o verso forte é maior e dourado."""
        from PIL import Image, ImageDraw, ImageFilter, ImageFont
        strong = part.get("forte")
        font = ImageFont.truetype(str(FONT), 100 if strong else 62)
        font.set_variation_by_axes([600])
        words, room = part["fala"].split(), 1400 if strong else 1150
        for cuts in range(3):   # o menor número de linhas que cabe; entre as opções, as linhas mais parecidas em tamanho
            options = [[" ".join(words[i:j]) for i, j in zip((0, *at), (*at, len(words)))] for at in combinations(range(1, len(words)), cuts)]
            options = [o for o in options if max(map(font.getlength, o)) <= room]
            if options:   # quebrar depois de pontuação vale mais que linhas iguais
                lines = min(options, key=lambda o: max(map(font.getlength, o)) * (1 - .15 * sum(x[-1] in ".,:;" for x in o[:-1])))
                break
        else:
            raise ValueError(f"o trecho não cabe na tela: {part['fala']}")
        art, shade = Image.new("RGBA", OUT, (0, 0, 0, 0)), Image.new("L", OUT, 0)
        keep = dict(font=font, anchor="mm", align="center", spacing=16)
        ImageDraw.Draw(shade).multiline_text((OUT[0] / 2, 198), "\n".join(lines), fill=255, stroke_width=5, **keep)
        ImageDraw.Draw(art).multiline_text((OUT[0] / 2, 195), "\n".join(lines), fill=(255, 226, 168, 255) if strong else (255, 251, 240, 255), **keep)
        dark = np.asarray(shade.filter(ImageFilter.GaussianBlur(14)), np.float32)[:460, :, None] / 255
        return np.asarray(art, np.float32)[:460], np.minimum(1, dark * 1.35) * .72

    def _credit(self, text):
        """Crédito da tradução, exigido pela licença: no rodapé, do último trecho ao fim."""
        from PIL import Image, ImageDraw, ImageFont
        font = ImageFont.truetype(str(FONT), 34)
        font.set_variation_by_axes([500])
        if font.getlength(text) > 1760:
            raise ValueError("o crédito não cabe em uma linha")
        art = Image.new("RGBA", (OUT[0], 90), (8, 14, 20, 150))
        ImageDraw.Draw(art).text((OUT[0] / 2, 45), text, font=font, anchor="mm", fill=(255, 251, 240, 255))
        return np.asarray(art, np.float32)

    # ------------------------------------------------ cenários

    def frame(self, t: float, texts: bool = True):
        cv, x, y, (sky, low, far, near, ground, fog), (on) = self.cv, self.x, self.y, *mood(self.data, self.line, t)
        down = (np.clip(y / H / (.62 if self.data["cenario"] == "caminho" else .85), 0, 1) ** 1.25)[..., None]
        img = np.broadcast_to(sky * (1 - down) + low * down, (H, W, 3)).astype(np.float32).copy()
        gone = float(np.interp(t, self.steps[0], self.steps[1]))
        late = ease(t, self.line["total"] * .45, self.line["total"] * .5)
        sx, sy = 1010 - 720 * late, 205 + 330 * (1 - on["sol"])
        r = np.hypot(x - sx, y - sy)
        img += ((np.exp(-(r / 300) ** 1.3) * .55 + np.clip((48 - r) / 2, 0, 1) * .75) * on["sol"])[..., None] * np.float32([1, .86, .6]) * (1 - img * .75)
        for px, py, size, phase in self.stars if on["estrelas"] > .02 else ():
            img[py:py + 2, px:px + 2] += on["estrelas"] * .38 * size * (.6 + .4 * math.sin(t * 1.3 + phase))
        flash = sum(.3 * min(1, (t - a) / .12) * math.exp(-(t - a) / .38) for a in self.flashes if t >= a)
        shift = int(t * 13) % 1300
        cover = (self.cloud[:, shift:shift + W] * np.clip(1 - y / 600, 0, 1) * .85 * on["nuvens"])[..., None]
        img = img * (1 - cover) + (sky * .75 + fog * .2 + flash * np.float32([.5, .55, .75])) * cover
        img += flash * (.35 + .65 * cover) * np.float32([.42, .47, .66])
        img = (self._path if self.data["cenario"] == "caminho" else self._nest)(img, t, gone, on, flash, (sky, low, far, near, ground, fog), (sx, sy))
        if on["chuva"] > .02:
            rain = np.zeros((H, W), np.uint8)
            for px, py, k in self.drops:
                ry = (py + t * 1150 * k) % (H + 120) - 60
                rx = (px - ry * .16) % (W + 200) - 60
                cv.line(rain, (int(rx), int(ry)), (int(rx - 7 * k), int(ry + 44 * k)), int(120 * k), 1 if k < 1 else 2, cv.LINE_AA)
            img += (rain.astype(np.float32) / 255 * on["chuva"] * .42)[..., None] * np.float32([.75, .84, 1])
        img = np.clip(img, 0, None)
        img = img / (1 + np.clip(img - .8, 0, None) * .6) * self.vignette + np.roll(self.grain, (int(t * 12) * 37 % H, int(t * 12) * 53 % W), (0, 1))[..., None]
        img *= ease(t, 0, .8) * (1 - ease(t, self.line["total"] - 1.2, self.line["total"] - .1))
        out = cv.resize(np.clip(img, 0, 1) * 255, OUT, interpolation=cv.INTER_CUBIC)
        spans = self.line["trechos"]
        for n, (a, b) in enumerate(spans if texts else ()):
            end = min(b + .7, spans[n + 1][0] - .42) if n + 1 < len(spans) else b + 1.4
            seen = float(ease(t, a - .15, a + .25) * (1 - ease(t, end, end + .25)))
            if seen > 0:
                art, dark = self.texts[n]
                top = out[:460] * (1 - dark * seen) + np.float32([12, 16, 30]) * dark * seen
                alpha = art[..., 3:] / 255 * seen
                out[:460] = top * (1 - alpha) + art[..., :3] * alpha
        seen = float(ease(t, spans[-1][0], spans[-1][0] + .6) * (1 - ease(t, self.line["total"] - 1, self.line["total"] - .2))) if texts else 0
        if seen > 0:
            alpha = self.credit[..., 3:] / 255 * seen
            out[-90:] = out[-90:] * (1 - alpha) + self.credit[..., :3] * alpha
        return np.clip(out, 0, 255).astype(np.uint8)

    def _path(self, img, t, gone, on, flash, colours, sun):
        """Uma pessoa a caminho: paisagem que passa, lago de dia, paredes que se fecham e a luz que chega perto."""
        x, y, (sky, low, far, near, ground, fog) = self.x, self.y, colours
        tall = self.data.get("montes", 1.0)
        img = self._land(img, 371 - 90 * (tall - 1) + self._hill(0, gone * .12 + 100) * tall, far * .75 + low * .25, fog, 330, .75)
        img = self._land(img, 461 - 30 * (tall - 1) + self._hill(1, gone * .28 + 900) * tall, far * .5 + near * .5, fog, 260, .5)
        if on["agua"] > .01 and self.data.get("agua", True):
            band = (np.clip((y - 513) / 3, 0, 1) * np.clip((569 - y) / 3, 0, 1) * on["agua"])[..., None]
            wave = .5 + .5 * np.sin(y * .55 + np.sin(x * .02 + t * .7) * 2.2 + t * 1.4)
            shine = (np.exp(-((x - sun[0]) / (90 + (y - 513) * 2.6)) ** 2) * wave * on["sol"])[..., None]
            img = img * (1 - band) + ((low * .7 + sky * .3) * (.86 + .12 * wave[..., None]) + shine * np.float32([.5, .42, .25])) * band
        img = self._land(img, 541 + self._hill(2, gone * .55 + 2000) * .7 + on["agua"] * 26, near, fog, 200, .28)
        if on["vale"] > .005:
            u, v = np.arange(W, dtype=np.float32), on["vale"]
            for side, n in ((0, 4), (1, 5)):
                d, edge = (u if side == 0 else W - u), 500 * v
                top = np.where(d < edge, CHAO - np.clip(edge - d, 0, None) ** .72 * 8.6 * v - 40 * v + self._hill(n, gone * .4 + side * 700) * .8, CHAO + 400)
                img = self._land(img, top.astype(np.float32), near * .58, fog * .6, 900, .22)
        floor = CHAO + self._hill(3, gone + 1500) * .5
        img = self._land(img, floor, ground, ground * .35, 420, 1)
        blades = np.abs(np.sin((np.arange(W) + gone) * .9) * np.sin((np.arange(W) + gone) * .37 + 1)) * 9 + 3
        grass = (np.clip(y - (floor - blades)[None, :], 0, 1) * np.clip(floor[None, :] - y + 2, 0, 1) * .85)[..., None]
        img = img * (1 - grass) + ground * grass
        glow, at = on["companhia"], (775, CHAO - 150 + math.sin(t * 1.1) * 7)
        if glow > .01:
            r = np.hypot(x - at[0], y - at[1])
            img += (np.exp(-(r / (170 + 110 * glow)) ** 1.25) * .8 * glow + np.exp(-(r / 24) ** 2) * min(1, glow * 1.5))[..., None] * np.float32([1, .79, .46])
            img += (np.clip(y - floor[None, :], 0, 1) * np.exp(-((x - at[0]) / 240) ** 2) * np.exp(-np.clip(y - CHAO, 0, None) / 85) * .5 * glow)[..., None] * np.float32([.9, .62, .3])
            self._sparks(img, t, at, glow)
        light = np.clip((low * .45 + sky * .55) * 1.02 + .13 + flash, 0, 1.05)
        pace = float(np.interp(t, self.steps[0], self.steps[2]))
        if self.data.get("rebanho"):
            for n, (px, size) in enumerate(((92, 1.1), (190, 1.25), (286, 1.15), (380, 1.3), (482, 1.2))):
                self._sheep(img, px, float(floor[px + 50]) + 3, size, gone * .094 + n * 2.1, pace, t, light, glow)
        return self._person(img, 660, float(floor[660]) + 3, 222, gone, 1 - pace, t, light, glow * .6 + .10 * on["sol"])

    def _sparks(self, img, t, at, glow):
        for i in range(26):
            life = (t * .16 + i * .137) % 1
            px, py = int(at[0] + math.sin(i * 2.4 + t * .5) * (30 + 90 * life)), int(at[1] + 60 - 190 * life)
            if 2 < px < W - 3 and 2 < py < H - 3:
                img[py:py + 2, px:px + 2] += math.sin(life * math.pi) * glow * .8 * np.float32([1, .82, .5])

    def _person(self, img, px, py, size, gone, still, t, light, warm):
        """A figura do Atlas, com o passo dele, na luz desta cena."""
        A, stage = _atlas()
        raw, c, layer = stage.g0.surf(W, H)
        cycle, feet, tilt = gone / (4 * A.STEP * size), [], []
        for side in (0, .5):
            ahead, lift, lean = A.tread(cycle + side)
            feet.append((px + ahead * A.STEP * size * (1 - .72 * still), py, lift * (1 - still), 0))
            tilt.append(lean * (1 - still))
        A.Atlas._figure(stage, c, {"x": px, "y": py, "px": size, "pes": feet, "inclina_pe": tilt, "ciclo": cycle, "surge": 1, "atraso": 0, "para": still, "vento": 1, "lado": 1,
                                   "desenho": PESSOAS[self.data["pessoa"]]}, t)
        alpha = layer[..., 3:].astype(np.float32) / 255
        colour = layer[..., 2::-1].astype(np.float32) / 255
        return img * (1 - alpha) + np.minimum(colour * light + colour * np.float32([1, .74, .42]) * warm, alpha)

    def _paste(self, img, art, px, py):
        a = np.asarray(art, np.float32) / 255
        px, py = int(round(px)), int(round(py))
        x0, y0, x1, y1 = max(0, px), max(0, py), min(W, px + a.shape[1]), min(H, py + a.shape[0])
        if x1 > x0 and y1 > y0:
            a = a[y0 - py:y1 - py, x0 - px:x1 - px]
            img[y0:y1, x0:x1] = img[y0:y1, x0:x1] * (1 - a[..., 3:]) + a[..., :3] * a[..., 3:]

    def _sheep(self, img, px, py, size, turn, pace, t, light, glow):
        from PIL import Image, ImageDraw
        s, art = 4, Image.new("RGBA", (92 * 4, 64 * 4), (0, 0, 0, 0))
        d, paint = ImageDraw.Draw(art), lambda c: _ink(c, light, glow * .5)
        dark, wool = paint("2b2622"), paint("e6dcc4")
        for i, lx in enumerate((24, 32, 52, 60)):
            d.line([(lx * s, 40 * s), ((lx + math.sin(turn * 1.4 + i * 1.9) * 5 * pace) * s, 61 * s)], fill=dark, width=4 * s)
        for cx, cy, r in ((24, 32, 14), (36, 26, 15), (49, 26, 15), (60, 31, 13), (42, 35, 17), (30, 37, 12), (55, 37, 12)):
            d.ellipse([(cx - r) * s, (cy - r) * s, (cx + r) * s, (cy + r) * s], fill=wool)
        head = 26 + (.5 + .5 * math.sin(t * .45 + px)) * 14 * (1 - pace)
        d.ellipse([66 * s, (head - 7) * s, 86 * s, (head + 7) * s], fill=dark)
        d.ellipse([62 * s, (head - 8) * s, 72 * s, (head - 3) * s], fill=dark)
        self._paste(img, art.resize((int(92 * size), int(64 * size)), Image.LANCZOS), px, py - 61 * size)

    def _nest(self, img, t, gone, on, flash, colours, sun):
        """Um filhote no ninho. A mãe chega e cobre; a tempestade continua; a manhã vem."""
        from PIL import Image, ImageDraw
        x, y, (sky, low, far, near, ground, fog) = self.x, self.y, colours
        ray = on["companhia"]
        if ray > .01:
            beam = np.exp(-(((x - 930) + (y + 80) * .30) / (85 + y * .2)) ** 2) * np.clip(1 - y / 900, 0, 1) * (.9 + .1 * np.sin(t * .8 + x * .02))
            img += (beam * ray * .62)[..., None] * np.float32([1, .78, .48])
        img = self._land(img, 430 + self._hill(0, 300), far * .8 + low * .2, fog, 300, .7)
        img = self._land(img, 520 + self._hill(1, 900) * .8, near, fog, 240, .35)
        img = self._land(img, 645 + self._hill(0, 1900) * .35, ground, ground * .4, 260, 1)
        wind = .25 + .75 * on["chuva"]
        sway = (math.sin(t * 1.7) * 7 + math.sin(t * 2.9 + 1) * 3) * wind
        when = lambda name, after=0, size=1.0: 0.0 if (a := event(self.data, self.line, name)) is None else float(ease(t, a + after, a + after + size))  # noqa: E731
        came, cover, out = when("mae_chega", -.3, 3.6), when("asa_cobre", 0, 3.4), when("filhote_sai", .3, 3)
        light = np.clip((low + sky) * .5 * 1.05 + .11 + .10 * on["chuva"] + flash, 0, 1.02)
        warm = .30 * cover * on["chuva"] + .42 * ray
        s, tree = 2, Image.new("RGBA", (W * 2, H * 2), (0, 0, 0, 0))
        d, bough = ImageDraw.Draw(tree), lambda bx: 572 + sway * (max(bx, 0) / 1000) ** 1.2 - 22 * math.sin(bx / 1000 * 2.6)
        bark = _ink("4d3424", light, 0)
        spine = [(bx, bough(bx), 25 - 21 * (bx + 20) / 1020) for bx in np.linspace(-20, 1000, 60)]
        d.polygon([(bx * s, (by - w) * s) for bx, by, w in spine] + [(bx * s, (by + w) * s) for bx, by, w in spine[::-1]], fill=bark)
        leaves = np.random.default_rng(8)
        for i in range(70):
            bx = leaves.choice([leaves.uniform(0, 390), leaves.uniform(790, 1015)])
            by, turn, size = bough(bx) + leaves.uniform(-46, 40), leaves.uniform(-.9, .9) + math.sin(t * (2 + leaves.uniform(0, 1.5)) + i) * .28 * wind, leaves.uniform(26, 44)
            dx, dy = math.cos(turn) * size, math.sin(turn) * size
            d.polygon([(bx * s, by * s), ((bx + dx * .45 - dy * .24) * s, (by + dy * .45 + dx * .24) * s), ((bx + dx) * s, (by + dy) * s), ((bx + dx * .45 + dy * .24) * s, (by + dy * .45 - dx * .24) * s)],
                      fill=_ink(("4f7a45", "6a9450", "3d6540")[i % 3], light, 0))
        self._paste(img, tree.resize((W, H), Image.LANCZOS), 0, 0)
        nx, ny = 600, 552 + sway * .5
        self._paste(img, _birds(t, light, warm, came, cover, out), nx - 1070, ny - 768)
        heart, begin = 0.0, event(self.data, self.line, "coracao")
        if begin is not None and begin - .2 < t < begin + 6:
            u = (t - begin) % 1.05
            heart = (math.exp(-(u / .13) ** 2) + .7 * math.exp(-((u - .27) / .13) ** 2)) * float(1 - ease(t, begin + 5, begin + 6))
        near_ = np.hypot(x - (nx + 52), (y - (ny - 62)) * 1.1)
        img += (np.exp(-(near_ / (120 + 30 * heart)) ** 1.5) * (.30 + .30 * heart) * cover * (1 - on["sol"]))[..., None] * np.float32([1, .72, .36])
        return img


def _ink(colour, light, warm):
    c = np.array([int(colour[i:i + 2], 16) / 255 for i in (0, 2, 4)])
    return tuple(int(v * 255) for v in np.clip(c * light + c * np.array([1, .76, .45]) * warm, 0, 1)) + (255,)


def _birds(t, light, warm, came, cover, out):
    from PIL import Image, ImageDraw
    s, bx, by = 2, 800, 430
    art = Image.new("RGBA", ((520 + bx) * s, (420 + by) * s), (0, 0, 0, 0))
    d, ink = ImageDraw.Draw(art), lambda c: _ink(c, light, warm)
    shape = lambda pts, ox=0, oy=0: [((px + ox + bx) * s, (py + oy + by) * s) for px, py in pts]  # noqa: E731

    def ball(px, py, rx, ry, fill):
        d.ellipse([(px + bx - rx) * s, (py + by - ry) * s, (px + bx + rx) * s, (py + by + ry) * s], fill=fill)

    def lid(x0, y0, x1, y1):
        d.arc([(x0 + bx) * s, (y0 + by) * s, (x1 + bx) * s, (y1 + by) * s], 10, 170, fill=ink("2a1d18"), width=5)
    ball(270, 300, 120, 34, ink("4b3322"))
    cx, cy, breath = 330 + math.sin(t * 38) * 1.7 * (1 - cover) + out * 20, 262 - out * 17, math.sin(t * 2.6) * 1.3
    ball(cx - 8, cy + 22, 34, 28 + breath, ink("e9c46a"))
    ball(cx, cy - 8, 24, 23, ink("f1d283"))
    for k in (-1, 0, 1):
        d.line(shape([(cx - 3 + k * 3, cy - 29), (cx - 6 + k * 7, cy - 39)]), fill=ink("d9ae4f"), width=5)
    d.polygon(shape([(cx + 21, cy - 11), (cx + 35, cy - 5), (cx + 20, cy)]), fill=ink("e08a3c"))
    asleep = cover * (1 - out) > .9
    lid(cx + 4, cy - 14, cx + 14, cy - 5) if asleep else ball(cx + 9, cy - 11, 3.4, 3.8, ink("2a1d18"))
    if came > 0:
        ox, oy = -760 * (1 - came), -120 * (1 - came) - 60 * math.sin(came * math.pi)
        body, belly, wing, wing2, air = ink("a9714b"), ink("e6cfae"), ink("8b5838"), ink("70452c"), came < .97
        flap = math.sin(t * 17) * float(1 - ease(came, .93, 1))

        def fan(a0, a1, size, count, px, py, w):
            for i in range(count):
                u = i / (count - 1)
                a, k = math.radians(a0 + (a1 - a0) * u), size * (.72 + .28 * math.sin(math.pi * (.25 + .6 * u)))
                ex, ey = px + math.cos(a) * k, py + math.sin(a) * k
                d.line(shape([(px, py), (ex, ey)], ox, oy), fill=wing if i % 2 else wing2, width=int(w * s))
                ball(ex + ox, ey + oy, w / 2, w / 2, wing if i % 2 else wing2)
        if air:
            fan(-133 + flap * 75, -93 + flap * 60, 120, 5, 236, 190, 21)
        d.polygon(shape([(140, 212), (66, 214), (48, 236), (78, 246), (160, 242)], ox, oy), fill=wing2)
        ball(219 + ox, 227 + oy, 87, 59 + breath, body)
        ball(253 + ox, 240 + oy, 57, 50, belly)
        hx, hy = 300 + ox + cover * 8, 152 + oy + cover * 8 + breath * .5
        d.polygon(shape([(248, 186), (270, 140), (322, 160), (306, 226)], ox, oy), fill=body)
        ball(hx, hy, 31, 29, body)
        ball(hx + 9, hy + 10, 19, 15, belly)
        d.polygon(shape([(hx + 26, hy - 6), (hx + 52, hy + 7 + cover * 4), (hx + 25, hy + 10)]), fill=ink("d9863a"))
        lid(hx + 5, hy - 11, hx + 18, hy) if asleep else ball(hx + 12, hy - 6, 4, 4.4, ink("2a1d18"))
        if air:
            fan(-110 + flap * 80, -70 + flap * 62, 135, 6, 240, 196, 24)
        else:
            open_ = cover * (1 - .30 * out)
            fan(150 - 132 * open_, 186 - 82 * open_, 98 + 30 * cover, 8, 232, 200, 23 + 4 * cover)
            ball(232 + ox, 200 + oy, 26, 22, wing)
    d.pieslice([(150 + bx) * s, (232 + by) * s, (390 + bx) * s, (372 + by) * s], 0, 180, fill=ink("6b4a30"))
    straw = np.random.default_rng(4)
    for i in range(46):
        a = straw.uniform(.08, .92) * math.pi
        px, py, k, slope = 270 - math.cos(a) * 118, 300 + math.sin(a) * straw.uniform(4, 62), straw.uniform(22, 52), straw.uniform(-.35, .35)
        d.line(shape([(px - k / 2, py - slope * k / 2), (px + k / 2, py + slope * k / 2)]), fill=ink(("6b4a30", "8a6540", "4b3322")[i % 3]), width=int(straw.uniform(3, 5.5) * s))
    return art.resize((520 + bx, 420 + by), Image.LANCZOS)


@lru_cache(None)
def _atlas():
    """As figuras do Atlas sem o mapa. Só o desenho da pessoa é usado; nada do MVP3 muda."""
    import importlib.util

    import cairocffi
    if str(ROOT) not in sys.path:
        sys.path.insert(0, str(ROOT))
    from scripts import mvp3_atlas as A
    spec = importlib.util.spec_from_file_location("g0_base_salmos", A.G0)
    base = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(base)
    stage = types.SimpleNamespace(cr=cairocffi, g0=base, scene={"olhar": 1, "passo": 2, "obra": False, "vista": "perfil"})
    for name in ("_blend", "_foot", "_face", "_hands"):
        setattr(stage, name, types.MethodType(getattr(A.Atlas, name), stage))
    return A, stage


def render(stage: Palco, target: Path) -> int:
    count = round(stage.line["total"] * FPS)
    pipe = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{OUT[0]}x{OUT[1]}", "-r", str(FPS), "-i", "-", "-vf", "format=yuv420p", "-c:v", "libx264",
                             "-preset", "medium", "-crf", "19", "-maxrate", "10M", "-bufsize", "20M", str(target)], stdin=subprocess.PIPE)
    for n in range(count):
        pipe.stdin.write(stage.frame(n / FPS).tobytes())
    pipe.stdin.close()
    if pipe.wait():
        raise RuntimeError("o FFmpeg não fechou o vídeo")
    return count


# ---------------------------------------------------------------- som

ACORDES = ((43, 50, 59), (40, 52, 59), (48, 52, 60), (43, 50, 55))   # uma harmonia só, sem susto
NOTAS = ((67, 71, 74), (64, 71, 67), (67, 64, 72), (62, 67, 71))
VOLUME = -20   # LUFS: baixo de propósito


def score(data: dict, line: dict, seed: int = 5):
    """Piano calmo: três notas e um respiro. Chuva, trovão e coração entram com a cena.

    A primeira trilha, com tremor, agudos e uma nota por segundo, incomodou uma espectadora em 30/12. Não voltar a ela.
    """
    from .montagem import band
    n = round(line["total"] * R)
    t, rng = np.arange(n) / R, np.random.default_rng(seed)
    hz = lambda m: 440 * 2 ** ((m - 69) / 12)  # noqa: E731
    pad, piano, size = np.zeros(n), np.zeros(n), int(R * 6)
    q = np.arange(size) / R
    starts = [0.0] + [a for a, _ in line["trechos"][1:]] + [line["total"] + 3]
    for k, i in enumerate(range(0, len(starts) - 1, 2)):
        a, b, c = starts[i], starts[min(i + 2, len(starts) - 1)], k % 4
        gate = ease(t, a - 2.5, a + 2.5) * (1 - ease(t, b - 2.5, b + 2.5))
        for m in ACORDES[c]:
            pad += sum(np.sin(2 * np.pi * hz(m) * h * t + m * h) / h ** 3 for h in (1, 2)) * gate * .05
        at, j = a + .6, 0
        while at < min(b, line["total"] - 5) - 1:
            f, z = hz(NOTAS[c][j % 3]), int(at * R)
            note = sum(np.sin(2 * np.pi * f * h * q) * np.exp(-q * (.8 + h * .9)) / h ** 2.6 for h in range(1, 5)) * (1 - np.exp(-q / .02))
            piano[z:z + size] += note[:n - z] * rng.uniform(.10, .14)
            j += 1
            at += 2.4 if j % 3 else 4.2
    tail, sides = np.arange(int(R * 3.5)) / R, []
    for _ in range(2):
        room = band(rng.normal(size=len(tail)), 150, 1500) * np.exp(-tail * 1.5)
        room /= np.sqrt((room ** 2).sum())
        z = n + len(tail)
        sides.append(band(piano * .6 + pad + np.fft.irfft(np.fft.rfft(piano + pad * .2, z) * np.fft.rfft(room, z), z)[:n] * .5, 40, 1800))
    music = np.stack(sides, 1)
    music *= .11 / np.sqrt((music ** 2).mean())
    grid = np.arange(0, line["total"], .1)
    states = [mood(data, line, float(s))[1] for s in grid]
    storm = np.interp(t, grid, [s["chuva"] for s in states])
    air = np.zeros((n, 2))
    for side in (0, 1):
        rain, wind = band(rng.normal(size=n), 900, 6500), band(rng.normal(size=n), 120, 520)
        air[:, side] = rain / rain.std() * .011 * storm + wind / wind.std() * (.003 + .009 * storm) * (1 + .5 * np.sin(t * .7))
    size = int(4.5 * R)
    q = np.arange(size) / R
    for a in Palco.flashes_at(data, line):
        boom = band(rng.normal(size=size), 35, 170)
        j = int((a + .9) * R)
        air[j:j + size] += (boom / boom.std() * np.clip(q / .25, 0, 1) * np.exp(-q) * .06)[:n - j, None]
    begin = event(data, line, "coracao")
    beat = np.arange(int(.3 * R)) / R
    beat = np.sin(2 * np.pi * (52 * beat + 1.1 * (1 - np.exp(-beat * 30)))) * np.exp(-beat * 16) * np.clip(beat / .008, 0, 1) * .17
    for k in range(6) if begin is not None else ():
        for late, force in ((0, 1), (.27, .7)):
            j = int((begin + k * 1.05 + late) * R)
            air[j:j + len(beat)] += beat[:max(0, n - j), None] * force
    return (music + air) * (np.clip(t / 2.5, 0, 1) * np.clip((line["total"] - t) / 4, 0, 1))[:, None]
