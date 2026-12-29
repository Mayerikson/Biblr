"""Trilha original por código: sem download, sem modelo e sem direito de terceiros.

Recebe trechos com um clima e devolve música e ambiente em estéreo. A mesma entrada gera sempre o mesmo som.
A escala e o timbre vêm da trilha do teste G0 do estilo Atlas; aqui ela funciona para qualquer duração.
"""
from __future__ import annotations

import numpy as np

RATE = 48000
BEAT = 60 / 76
SCALE = (50, 51, 54, 55, 57, 58, 60, 62, 63, 66, 67, 69, 70, 72, 74)  # ré hijaz
# melodia em (tempo em batidas, grau da escala); acorde grave; tambor em batidas; força da melodia e do vento
MOODS = {
    "marcha": {"notas": ((0, 7), (.5, 8), (1, 9), (2, 7), (2.5, 8), (3, 7), (4, 5), (5, 4), (5.5, 5), (6, 7), (7, 8)),
               "ciclo": 8, "acorde": (38, 45, 50), "tambor": ((0, 1), (1.5, .45), (2, .7), (3, .45), (3.5, .35)), "forca": 1, "vento": .8},
    "chegada": {"notas": ((0, 9), (1, 8), (2, 7)), "ciclo": 8, "acorde": (38, 45, 50), "tambor": ((0, .8),), "forca": .8, "vento": .8},
    "luto": {"notas": ((0, 5), (1.5, 4), (3, 3)), "ciclo": 8, "acorde": (38, 45), "tambor": (), "forca": .6, "vento": 1.1},
    "chamado": {"notas": ((0, 4), (2, 7), (4, 8), (5, 7), (7, 11), (9, 10), (10, 9)), "ciclo": 12, "acorde": (38, 45, 50, 57),
                "tambor": ((0, .5), (4, .35)), "forca": .75, "vento": 1},
    "promessa": {"notas": ((0, 7), (1, 9), (2, 11), (3, 14), (5, 13), (6, 11), (7, 9)), "ciclo": 10, "acorde": (38, 45, 50, 54, 57),
                 "tambor": ((0, .45),), "forca": .85, "vento": .7},
    "altar": {"notas": ((0, 11), (1, 9), (2, 8), (3, 7), (5, 4), (6, 7)), "ciclo": 99, "acorde": (38, 45, 50, 54), "tambor": ((0, .7), (6, .9)),
              "forca": .9, "vento": .8},
}


def _band(x, low: float, high: float):
    wave = np.fft.rfft(x)
    f = np.fft.rfftfreq(len(x), 1 / RATE)
    return np.fft.irfft(wave / (1 + (low / np.maximum(f, 1)) ** 4) / (1 + (f / high) ** 4), len(x))


def _hz(note: float) -> float:
    return 440 * 2 ** ((note - 69) / 12)


def pluck(note: float, rng, seconds: float = 2.4):
    """Corda dedilhada (Karplus-Strong), com leve batida do plectro."""
    size = int(RATE / _hz(note))
    out = np.zeros(int(RATE * seconds))
    out[:size] = _band(rng.uniform(-1, 1, size * 8), 60, 3600)[:size]
    for i in range(size, len(out), size):
        m = min(size, len(out) - i)
        last = out[i - size:i]
        out[i:i + m] = (.5 * (last + np.roll(last, 1)) * .994)[:m]
    fade = min(len(out), RATE // 5)
    out[-fade:] *= np.linspace(1, 0, fade)
    return out / np.max(np.abs(out))


def drum(rng, seconds: float = 1.2):
    t = np.arange(int(RATE * seconds)) / RATE
    skin = np.sin(2 * np.pi * (62 * t + 1.6 * (1 - np.exp(-t * 22)))) * np.exp(-t * 4.5)
    return skin + _band(rng.normal(size=len(t)), 90, 1400) * np.exp(-t * 30) * .6


def stone(rng):
    """Pedra assentada sobre pedra: seco, curto e grave."""
    t = np.arange(int(RATE * .35)) / RATE
    return _band(rng.normal(size=len(t)), 160, 2600) * np.exp(-t * 38) + .5 * np.sin(2 * np.pi * 128 * t) * np.exp(-t * 30)


def _gate(t, start: float, end: float, rise: float = .9, fall: float = 1.1):
    return np.clip((t - start) / rise + .5, 0, 1) * np.clip((end - t) / fall + .5, 0, 1)


def compose(parts: list[dict], seconds: float, seed: int = 7) -> dict:
    """parts: [{"inicio", "fim", "clima", "pedras": [segundos]}]. Devolve música e ambiente, cada um (n, 2)."""
    if not parts or not np.isfinite(seconds) or seconds <= 0:
        raise ValueError("a trilha precisa de trechos e de duração positiva")
    clock = 0.0
    for part in parts:
        if part["clima"] not in MOODS:
            raise ValueError(f"clima desconhecido: {part['clima']}")
        if part["inicio"] < clock - 1e-6 or part["fim"] <= part["inicio"] or part["fim"] > seconds + 1e-6:
            raise ValueError("trechos fora de ordem ou da duração")
        clock = part["fim"]
    rng = np.random.default_rng(seed)
    size = round(seconds * RATE)
    t = np.arange(size) / RATE
    dry, bed, wind, hits = np.zeros(size), np.zeros(size), np.zeros(size), np.zeros(size)

    def put(track, sound, at: float, gain: float):
        i = round(at * RATE)
        n = min(len(sound), size - i)
        if n > 0:
            track[i:i + n] += sound[:n] * gain

    breath = np.interp(t, np.linspace(0, seconds, max(4, int(seconds * 1.4))), rng.uniform(.55, 1.25, max(4, int(seconds * 1.4))))
    for part in parts:
        mood, start, end = MOODS[part["clima"]], part["inicio"], part["fim"]
        level = _gate(t, start, end)
        for note in mood["acorde"]:
            tone = np.zeros(size)
            for detune in (-.06, .07):
                for h in range(1, 6):
                    tone += np.sin(2 * np.pi * _hz(note + detune) * h * t + h * note) / h ** 1.6
            bed += tone * level * (.085 if note < 45 else .05 if note < 54 else .028)
        wind += level * mood["vento"]
        turn = 0.0
        while start + turn * BEAT < end - .35:
            for beat, degree in mood["notas"]:
                at = start + (turn + beat) * BEAT + rng.uniform(-.012, .012)
                if start - .02 <= at < end - .35:
                    put(dry, pluck(SCALE[degree], rng), max(0, at), mood["forca"] * rng.uniform(.17, .22))
            turn += mood["ciclo"]
        cycle = 4 if part["clima"] in ("marcha",) else mood["ciclo"]
        turn = 0.0
        while start + turn * BEAT < end - .2:
            for beat, force in mood["tambor"]:
                at = start + (turn + beat) * BEAT
                if at < end - .2:
                    put(dry, drum(rng), at, force * .34)
            turn += cycle
        for at in part.get("pedras", ()):
            put(hits, stone(rng), start + at, .5)
    noise = _band(rng.normal(size=size), 170, 1300)
    wind = noise / noise.std() * breath * np.clip(wind, 0, 1.3) * .030
    # sala: cauda curta de ruído, diferente em cada lado
    tail = np.arange(int(RATE * 1.7)) / RATE
    sides = []
    for _ in range(2):
        room = _band(rng.normal(size=len(tail)), 200, 4200) * np.exp(-tail * 3.6)
        room /= np.sqrt((room ** 2).sum())
        n = size + len(tail)
        wet = np.fft.irfft(np.fft.rfft(dry + hits * .5, n) * np.fft.rfft(room, n), n)[:size]
        sides.append(dry * .85 + wet * .38 + bed)
    music = np.stack(sides, 1)
    shift = int(.017 * RATE)
    air = np.stack([wind, np.roll(wind, shift)], 1) + hits[:, None]
    edge = np.clip(t / .08, 0, 1) * np.clip((seconds - t) / 1.3, 0, 1)
    return {"musica": music * edge[:, None], "ambiente": air * edge[:, None]}


def mix(voice, music, air, duck_db: float = 8.0):
    """Junta voz mono e trilha estéreo; a trilha abaixa enquanto alguém fala."""
    if len(voice) != len(music) or len(voice) != len(air):
        raise ValueError("voz e trilha com durações diferentes")
    window = np.ones(int(RATE * .18)) / int(RATE * .18)
    n = len(voice) + len(window)
    spoken = np.fft.irfft(np.fft.rfft((np.abs(voice) > .012).astype(float), n) * np.fft.rfft(window, n), n)
    spoken = np.clip(np.roll(spoken[:len(voice)], -int(RATE * .12)) * 2.2, 0, 1)
    lower = 10 ** (-duck_db * spoken / 20)
    return voice[:, None] + music * lower[:, None] + air * (.6 + .4 * lower)[:, None]
