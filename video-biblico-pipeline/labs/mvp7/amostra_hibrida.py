"""Amostra híbrida MVP 7, tela cheia 16:9 e narração contínua: cenas filmadas, fotos com movimento, legenda no tempo da fala e trilha original."""
import json, subprocess, sys
from pathlib import Path
import cv2
import numpy as np
import soundfile as sf
from PIL import Image, ImageDraw, ImageFont

H = Path("/home/claude/hib"); OUT = H / "out16"; OUT.mkdir(exist_ok=True)
W, HT, FPS, R = 1920, 1080, 30, 48000
VOICE = Path(next(a for a in sys.argv[1:] if a.endswith(".wav"))); NAME = sys.argv[-1]
LEAD = .25
END = 1.6   # respiro depois da última fala
TXT = {1: "A Lua está | indo embora.", 2: "Todo ano, | ela fica quase | quatro centímetros | mais longe da Terra.",
       3: "Astronautas deixaram | espelhos lá em cima, | e cientistas medem | a distância com laser.",
       4: "E sabe quem | está empurrando a Lua? | O mar.",
       5: "As marés jogam | a Lua para longe | e freiam a Terra. | Por isso, os nossos dias | estão ficando mais longos.",
       6: "Um dia, | ela vai parecer | pequena demais | para cobrir o Sol. | Será o fim | dos eclipses totais.",
       7: "Se você puder | ver um, veja. | Eles não vão durar | para sempre."}
HOT = {"embora.", "quatro", "centímetros", "espelhos", "laser.", "mar.", "freiam", "longos.", "pequena", "demais", "fim", "veja.", "sempre."}


def voice():
    a, r = sf.read(VOICE); a = a if a.ndim == 1 else a.mean(1)
    if r != R:
        n = round(len(a) * R / r); F = np.fft.rfft(a); G = np.zeros(n // 2 + 1, complex); m = min(len(F), len(G)); G[:m] = F[:m]; a = np.fft.irfft(G, n) * n / len(a)
    loud = np.flatnonzero(np.abs(a) > .01 * np.abs(a).max() + .004); a = a[max(0, loud[0] - R // 40):loud[-1] + R // 10]
    w = int(.02 * R); env = np.sqrt(np.convolve(a ** 2, np.ones(w) / w, "same")); on = env > env.max() * .08
    a = a * 10 ** (-19 / 20) / np.sqrt((a[on] ** 2).mean()); e = int(R * .012); a[:e] *= np.linspace(0, 1, e); a[-e:] *= np.linspace(1, 0, e)
    return a


def align(a):
    """Encaixa os blocos da legenda na narração contínua: cada pontuação procura a pausa mais provável."""
    flat = [(n, b.strip()) for n in TXT for b in TXT[n].split("|")]
    w = int(.02 * R); env = np.array([np.sqrt((a[i:i + w] ** 2).mean()) for i in range(0, len(a) - w, w)]); quiet = env < env.max() * .06
    gaps, i = [], 5
    while i < len(quiet) - 5:
        j = i
        while j < len(quiet) and quiet[j]: j += 1
        if (j - i) * .02 >= .08: gaps.append((i * .02, j * .02))
        i = max(j, i + 1)
    spoken = np.cumsum(np.r_[0, ~quiet]) * .02; total = spoken[-1]; at = lambda t: spoken[min(len(spoken) - 1, int(t / .02))]
    inv = lambda x: float(np.searchsorted(spoken, x) * .02); letters = np.cumsum([0] + [len(b) for _, b in flat]) / sum(len(b) for _, b in flat) * total
    marks = [(k, 1 if flat[k - 1][1][-1] in ".?" else .25) for k in range(1, len(flat)) if flat[k - 1][1][-1] in ".?,"]
    best = {(-1): (0.0, [])}   # programação dinâmica sobre as pausas, em ordem
    for k, weight in marks:
        new = {}
        for g0, (cost, path) in best.items():
            c = cost + weight * .9
            if g0 not in new or c < new[g0][0]: new[g0] = (c, path)
            for g in range(g0 + 1, len(gaps)):
                off = abs(at(gaps[g][0]) - letters[k])
                if off > 2.5: continue
                c = cost + off * 1.1 - weight * min(.8, gaps[g][1] - gaps[g][0])
                if g not in new or c < new[g][0]: new[g] = (c, path + [(k, g)])
        best = new
    path = min(best.values(), key=lambda v: v[0])[1]; anchors = [(0, 0.0, 0.0)] + [(k, *gaps[g]) for k, g in path] + [(len(flat), len(a) / R, len(a) / R)]
    out = [None] * len(flat)
    for (k0, _, t0), (k1, t1, _) in zip(anchors, anchors[1:]):
        c = np.cumsum([0] + [len(b) for _, b in flat[k0:k1]]) / sum(len(b) for _, b in flat[k0:k1]); s0, s1 = at(t0), at(t1)
        for i in range(k1 - k0): out[k0 + i] = [t0 if i == 0 else inv(s0 + c[i] * (s1 - s0)), t1 if i == k1 - k0 - 1 else inv(s0 + c[i + 1] * (s1 - s0))]
    lines = {}
    for (n, b), (t, e) in zip(flat, out):
        l = lines.setdefault(n, {"b": [], "t": LEAD + t}); l["b"].append((LEAD + t, b)); l["d"] = LEAD + e - l["t"]
    return lines


AUDIO = voice(); lines = align(AUDIO); TOTAL = LEAD + len(AUDIO) / R + END; NF = round(TOTAL * FPS)
T = lambda n, k=0: lines[n]["b"][k][0]
E = lambda n: lines[n]["t"] + lines[n]["d"]


# ---------- fontes de imagem
def frames(path, start, need, speed=1.0, back=False):
    cap = cv2.VideoCapture(str(path)); f = cap.get(cv2.CAP_PROP_FPS)
    cap.set(cv2.CAP_PROP_POS_FRAMES, int(start * f)); buf = {}
    idx = [int(k * speed * f / FPS) for k in range(need)]; last = idx[-1]; res = [None] * need; want = {}
    for k, i in enumerate(idx): want.setdefault(i, []).append(k)
    img = None
    for i in range(last + 1):
        ok = cap.grab()
        if not ok: break
        if i in want:
            ok, img = cap.retrieve()
            for k in want[i]: res[k] = img
    for k in range(need):
        if res[k] is None: res[k] = img
    return res[::-1] if back else res


ease = lambda x: x * x * (3 - 2 * x)


def view(img, c, s, roll=0.0):
    """c = ponto da fonte (0..1) que fica no centro; s = largura da tela em larguras da fonte."""
    h, w = img.shape[:2]; k = W / (s * w)
    M = cv2.getRotationMatrix2D((c[0] * w, c[1] * h), roll, k); M[:, 2] += (W / 2 - c[0] * w, HT / 2 - c[1] * h)
    out = cv2.warpAffine(img, M, (W, HT), flags=cv2.INTER_CUBIC if k > 1 else cv2.INTER_AREA, borderMode=cv2.BORDER_CONSTANT)
    top, bot = HT / 2 - c[1] * h * k, HT / 2 + (1 - c[1]) * h * k
    if top <= 0 and bot >= HT: return out
    small = cv2.warpAffine(img, M * .125 + np.array([[0, 0, 0], [0, 0, 0]]), (W // 8, HT // 8), flags=cv2.INTER_AREA, borderMode=cv2.BORDER_REPLICATE)   # fundo: a borda da cena, muito desfocada
    bg = cv2.resize(cv2.GaussianBlur(small, (0, 0), 14), (W, HT), interpolation=cv2.INTER_CUBIC).astype(np.float32)
    y = np.arange(HT, dtype=np.float32); far = np.maximum(np.maximum(top - y, y - bot), 0); bg *= np.exp(-far / 420)[:, None, None]
    m = np.clip((y - top) / 200, 0, 1) * np.clip((bot - y) / 200, 0, 1); m = (m * m * (3 - 2 * m))[:, None, None]
    return (out * m + bg * (1 - m)).astype(np.uint8)


def grade(img, sat=1.08, con=1.08, tint=(1, 1, 1)):
    x = img.astype(np.float32); g = x.mean(2, keepdims=True)
    x = (g + (x - g) * sat - 110) * con + 108 * 1.0
    return np.clip(x * np.array(tint, np.float32), 0, 255).astype(np.uint8)


V, N, M_ = H / "mixkit", H / "nasa2", None
sun_noise = None


def sun_scene(k, need):
    """Desenho: a Lua, menor na aparência, já não cobre o Sol e sobra um anel."""
    global sun_noise
    p = k / max(1, need - 1); yy, xx = np.mgrid[0:HT // 2, 0:W // 2].astype(np.float32); cx, cy = W / 4, HT / 4 - 14
    d = np.hypot(xx - cx, yy - cy); rs = 165.0
    disc = np.clip((rs - d) / 1.6 + .5, 0, 1) * (.80 + .20 * np.sqrt(np.clip(1 - (d / rs) ** 2, 0, 1)))
    glow = np.exp(-np.clip(d - rs, 0, None) / 46) * .62 + np.exp(-np.clip(d - rs, 0, None) / 150) * .22
    rm = rs * (1.05 - .24 * ease(min(1, p * 1.25))); moon = np.clip((rm - np.hypot(xx - cx, yy - cy)) / 1.6 + .5, 0, 1)
    lit = np.maximum(disc, glow * (1 if rm < rs else .8)) * (1 - moon) + moon * .02
    rgb = np.stack([lit ** 2.6 * 190, lit ** 1.35 * 222, lit ** .8 * 255], 2)
    return cv2.resize(np.clip(rgb, 0, 255).astype(np.uint8), (W, HT), interpolation=cv2.INTER_CUBIC)


# (início, arquivo, começo na fonte, velocidade, ao contrário, centro0, centro1, largura0, largura1, cor)
S = lambda t, f, **k: dict(t=t, f=f, **{"s": 0, "v": 1.0, "back": False, "c": ((.5, .5), (.5, .5)), "z": (1, .93), "g": {}, **k})
SHOTS = [
    S(0, N / "flyby.mp4", s=1.0, v=6.2, back=True, z=(.60, 1.15), c=((.51, .50), (.50, .50))),
    S(T(2) - .15, N / "luacheia.mp4", s=.5, v=2.4, c=((.50, .55), (.52, .52)), z=(.80, .66)),
    S(T(2, 2) - .05, N / "orion.mp4", s=225.0, c=((.5, .5), (.5, .5)), z=(1, .90)),
    S(T(3) - .15, N / "p02.jpg", c=((.60, .60), (.63, .55)), z=(.74, .60), g={"con": 1.12}),
    S(T(3, 1) - .05, N / "p04.jpg", c=((.50, .50), (.46, .54)), z=(1, .66), g={"con": 1.12}),
    S(T(3, 2) - .05, N / "p09.jpg", c=((.50, .79), (.50, .21)), z=(1, .98), g={"sat": 1.2}),
    S(T(4) - .2, V / "m4433.mp4", s=8, c=((.46, .50), (.45, .49)), z=(.80, .62)),
    S(T(4, 2) - .06, V / "m1088.mp4", s=11, v=1.35, c=((.5, .5), (.5, .5)), z=(1, .93), g={"sat": 1.25, "con": 1.15}),
    S(T(5) - .2, V / "m2091.mp4", s=18, v=1.3, g={"sat": 1.2}, z=(1, .93)),
    S(T(5, 1) - .02, V / "m1954.mp4", s=2, v=1.8, g={"sat": 1.15}, z=(1, .93)),
    S(T(5, 2) - .05, N / "orion.mp4", s=208.9, v=.8, c=((.52, .5), (.50, .5)), z=(1, .90), g={"con": 1.15}),
    S(T(5, 3) - .1, V / "m2168.mp4", s=1, v=2.6, z=(1, .93), g={"sat": 1.05}),
    S(T(6) - .2, N / "eclipse.mp4", s=15, v=6.5, z=(1, .95)),
    S(T(6, 2) - .1, "sol"),
    S(T(6, 4) - .05, N / "eclipse.mp4", s=38, v=2.0, z=(.94, 1)),
    S(T(7) - .15, N / "eclipse.mp4", s=66.0, v=2.6, z=(1, .92)),
    S(T(7, 2) - .1, N / "luacheia.mp4", s=7.3, c=((.52, .48), (.52, .50)), z=(.62, .85)),
]

F9 = lambda s: ImageFont.truetype(str(H / "font/mont900.ttf"), s)
F8 = lambda s: ImageFont.truetype(str(H / "font/mont800.ttf"), s)


def caption(text, size=68):
    words = text.split(); f = F9(size); wide = lambda ws: f.getlength(" ".join(ws))
    if wide(words) <= 1500: rows = [words]
    else: rows = min(([words[:i], words[i:]] for i in range(1, len(words))), key=lambda r: max(map(wide, r)))
    lh = int(size * 1.16); im = Image.new("RGBA", (W, lh * len(rows) + 60)); sh = Image.new("L", im.size); d, ds = ImageDraw.Draw(im), ImageDraw.Draw(sh)
    for i, r in enumerate(rows):
        x = (W - f.getlength(" ".join(r))) / 2
        for w in r:
            ds.text((x, 20 + i * lh), w, font=f, fill=255, stroke_width=9)
            d.text((x, 20 + i * lh), w, font=f, fill=(255, 206, 64, 255) if w in HOT else (255, 255, 255, 255), stroke_width=5, stroke_fill=(8, 10, 18, 255))
            x += f.getlength(w + " ")
    a = np.asarray(im).astype(np.float32); s = cv2.GaussianBlur(np.asarray(sh).astype(np.float32), (0, 0), 12) / 255 * .6
    return a, s


def blend(frame, art, y, alpha=1.0, scale=1.0):
    a, s = art
    if scale != 1:
        h, w = a.shape[:2]; M = cv2.getRotationMatrix2D((w / 2, h / 2), 0, scale); a = cv2.warpAffine(a, M, (w, h)); s = cv2.warpAffine(s, M, (w, h))
    h = a.shape[0]; part = frame[y:y + h].astype(np.float32); al = a[..., 3:] / 255 * alpha
    part *= (1 - s[..., None] * alpha); part = part * (1 - al) + a[..., 2::-1] * al
    frame[y:y + h] = np.clip(part, 0, 255).astype(np.uint8)


def number(t0, t):
    """Número grande com contagem."""
    p = min(1, max(0, (t - t0) / .7)); v = 3.8 * (1 - (1 - p) ** 3)
    im = Image.new("RGBA", (W, 300)); d = ImageDraw.Draw(im); s = f"{v:.1f} cm".replace(".", ",")
    f, g = F9(170), F8(52)
    d.text((W / 2, 120), s, font=f, anchor="mm", fill=(255, 206, 64, 255), stroke_width=7, stroke_fill=(8, 10, 18, 255))
    d.text((W / 2, 240), "por ano", font=g, anchor="mm", fill=(255, 255, 255, 255), stroke_width=5, stroke_fill=(8, 10, 18, 255))
    a = np.asarray(im).astype(np.float32)
    return a, cv2.GaussianBlur(a[..., 3], (0, 0), 14) / 255 * .5


def render(target):
    blocks = [(t, (min(E(n) + .28, lines[n]["b"][i + 1][0]) if i + 1 < len(lines[n]["b"]) else E(n) + .28), b) for n in lines for i, (t, b) in enumerate(lines[n]["b"])]
    art = {b: caption(b) for _, _, b in blocks}
    cut = [round(s["t"] * FPS) for s in SHOTS] + [NF]
    enc = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{HT}", "-r", str(FPS), "-i", "-", "-vf", "noise=alls=3:allf=t,format=yuv420p",
                            "-c:v", "libx264", "-preset", "veryfast", "-b:v", "14M", "-maxrate", "20M", "-bufsize", "28M", "-threads", "2", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", str(target)], stdin=subprocess.PIPE)
    yy, xx = np.mgrid[0:HT, 0:W].astype(np.float32); vig = 1 - .34 * np.clip(np.hypot((xx - W / 2) / W, (yy - HT / 2) / HT) * 1.25 - .25, 0, 1) ** 1.5
    low = np.clip((yy - 760) / 260, 0, 1) * .34; vig = (vig * (1 - low))[..., None]
    src = None
    for i, s in enumerate(SHOTS):
        src = None
        need = cut[i + 1] - cut[i]
        if s["f"] == "sol": src = None
        elif str(s["f"]).endswith(".jpg"): src = [cv2.imread(str(s["f"]))] * need
        else: src = frames(s["f"], s["s"], need, s["v"], s["back"])
        for k in range(need):
            t = (cut[i] + k) / FPS; p = k / max(1, need - 1); q = ease(p) if s["f"] != "sol" else p
            if src is None: im = sun_scene(k, need)
            else:
                punch = 1 - .06 * np.exp(-k / 2.6) if i else 1   # leve impulso na entrada de cada corte
                c = [s["c"][0][j] + (s["c"][1][j] - s["c"][0][j]) * p for j in (0, 1)]
                im = grade(view(src[k], c, (s["z"][0] * (s["z"][1] / s["z"][0]) ** p) * punch), **s["g"])
            im = (im * vig).astype(np.uint8)
            if T(2, 2) - .05 <= t < T(3) - .15: blend(im, number(T(2, 2), t), 20, min(1, (t - T(2, 2) + .1) / .15))
            for a, b, txt in blocks:
                if a - .04 <= t < b - .04:
                    x = min(1, (t - a + .04) / .13); blend(im, art[txt], 890, x, .86 + .14 * (1 - (1 - x) ** 3))
            if t > TOTAL - .55: im = (im * max(0, (TOTAL - t) / .55)).astype(np.uint8)
            enc.stdin.write(im.tobytes())
    enc.stdin.close(); assert enc.wait() == 0
    return cut


# ---------- som
def band(x, lo, hi):
    X = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / R); return np.fft.irfft(X / (1 + (lo / np.maximum(f, 1)) ** 4) / (1 + (f / hi) ** 4), len(x))


def sound():
    n = round(TOTAL * R); t = np.arange(n) / R; rng = np.random.default_rng(11); hz = lambda m: 440 * 2 ** ((m - 69) / 12)
    v = np.zeros(n)
    i = round(LEAD * R); v[i:i + len(AUDIO)] += AUDIO
    gate = lambda a, b, r=.8, f=1.0: np.clip((t - a) / r + .5, 0, 1) * np.clip((b - t) / f + .5, 0, 1)
    L, Rr = np.zeros(n), np.zeros(n)
    chords = [(-1, T(3) - .2, (38, 50, 57, 65)), (T(3) - .2, T(4) - .2, (34, 50, 58, 65)), (T(4) - .2, T(4, 2) - .06, (33, 52, 57, 64)), (T(4, 2) - .06, T(6) - .2, (38, 53, 57, 62, 69)),
              (T(6) - .2, T(6, 4) - .05, (31, 50, 58, 62, 70)), (T(6, 4) - .05, T(7) - .15, (33, 49, 57, 64, 69)), (T(7) - .15, TOTAL + 1, (38, 50, 57, 66, 74))]
    for a, b, notes in chords:
        g = gate(a, b)
        for m in notes:
            for side, det in ((0, -.05), (1, .06)):
                w = sum(np.sin(2 * np.pi * hz(m + det) * h * t + h * m + side) / h ** 2 for h in range(1, 6)) * (1 + .18 * np.sin(2 * np.pi * (.13 + m % 5 * .03) * t + m))
                (L if side == 0 else Rr)[:] += w * g * (.075 if m < 42 else .032)
    def put(x, at, gain, pan=.5):
        i = max(0, round(at * R)); x = x[:n - i] * gain; L[i:i + len(x)] += x * (1 - pan) * 2; Rr[i:i + len(x)] += x * pan * 2
    q = np.arange(int(R * 2.6)) / R
    bell = lambda m: (np.sin(2 * np.pi * hz(m) * q) + .35 * np.sin(4 * np.pi * hz(m) * q) * np.exp(-q * 3) + .12 * np.sin(2 * np.pi * hz(m) * 3.01 * q) * np.exp(-q * 6)) * np.exp(-q * 2.1) * np.clip(q / .006, 0, 1)
    beat, k, at = .54, 0, .3
    for a, b, notes in chords:   # pulso de piano que segue o acorde
        up = [m + 12 for m in notes[1:]]; at = max(at, a)
        while at < b and at < TOTAL - 1.6:
            put(bell(up[(k * 2 + k // 4) % len(up)]), at, .050 + .02 * (k % 4 == 0), .3 + .4 * (k % 2)); k += 1; at += beat
    boom = np.sin(2 * np.pi * (44 * q + 2.2 * (1 - np.exp(-q * 14)))) * np.exp(-q * 2.4) + band(rng.normal(size=len(q)), 60, 700) * np.exp(-q * 9) * .5
    for at, g in ((.02, .16), (T(2, 2), .20), (T(4, 2) - .05, .48), (T(6, 4) - .04, .42)): put(boom, at, g)
    for s in SHOTS[1:]:   # sopro curto em cada corte
        m = int(R * .42); w = band(rng.normal(size=m), 500, 5200) * np.sin(np.pi * np.linspace(0, 1, m) ** 1.6) ** 2; put(w, s["t"] - .27, .035, rng.uniform(.3, .7))
    for at, d in ((T(4, 2) - .06, 1.1), (T(6, 4) - .05, 1.5)):   # subida antes da virada
        m = int(R * d); w = band(rng.normal(size=m), 300, 6000) * np.linspace(0, 1, m) ** 2.6; put(w, at - d, .10)
    sea = band(rng.normal(size=n), 120, 3800); swell = .65 + .35 * np.sin(2 * np.pi * .42 * (t - T(4, 2)) + 1.2); sg = gate(T(4, 2) - .02, T(5, 2), .12, .8) * swell
    L += sea * sg * .12; Rr += np.roll(sea, 900) * sg * .12
    tail = np.arange(int(R * 2.2)) / R; out = []
    for x in (L, Rr):
        room = band(rng.normal(size=len(tail)), 200, 5000) * np.exp(-tail * 2.6); room /= np.sqrt((room ** 2).sum()); z = n + len(tail)
        out.append(x * .85 + np.fft.irfft(np.fft.rfft(x, z) * np.fft.rfft(room, z), z)[:n] * .30)
    mus = np.stack(out, 1) * (np.clip((TOTAL - t) / 1.1, 0, 1))[:, None]
    win = np.ones(int(R * .18)) / int(R * .18); z = n + len(win); sp = np.fft.irfft(np.fft.rfft((np.abs(v) > .012).astype(float), z) * np.fft.rfft(win, z), z)[:n]
    sp = np.clip(np.roll(sp, -int(R * .12)) * 2.2, 0, 1); mix = v[:, None] + mus * .62 * (10 ** (-6.5 * sp / 20))[:, None]
    mix.astype("<f4").tofile(OUT / "mix.f32")
    take = ["ffmpeg", "-hide_banner", "-nostats", "-y", "-f", "f32le", "-ar", str(R), "-ac", "2", "-i", str(OUT / "mix.f32")]; goal = "loudnorm=I=-15:TP=-1.5:LRA=11"
    e = subprocess.run([*take, "-af", goal + ":print_format=json", "-f", "null", "-"], capture_output=True, text=True).stderr; m = json.loads(e[e.rindex("{"):e.rindex("}") + 1])
    subprocess.run([*take, "-af", f"{goal}:measured_I={m['input_i']}:measured_TP={m['input_tp']}:measured_LRA={m['input_lra']}:measured_thresh={m['input_thresh']}:offset={m['target_offset']}:linear=true",
                    "-ar", str(R), "-c:a", "pcm_s24le", str(OUT / "mix.wav")], check=True, capture_output=True)


if __name__ == "__main__":
    print(f"{TOTAL:.2f} s"); [print(f"{t:6.2f} {b}") for l in lines.values() for t, b in l["b"]]
    if "tempo" in sys.argv: raise SystemExit
    if "som" not in sys.argv: print(render(OUT / "video.mp4"))
    sound()
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(OUT / "video.mp4"), "-i", str(OUT / "mix.wav"), "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest",
                    "-movflags", "+faststart", str(OUT / NAME)], check=True)
