"""Voz do canal (Thiago, ZONOS3-Mini) em uma tomada contínua, escolha da melhor tomada e tempo de cada palavra."""
from __future__ import annotations

import difflib
import json
import subprocess
from pathlib import Path

from .texto import fold

RATE = 48000
VOZ = {"nome": "Thiago", "modelo": "Zyphra/ZONOS3-Mini", "licenca": "pesos Apache-2.0, código MIT", "observacao": "voz padrão incluída no modelo; o repositório não informa quem é o locutor"}


def text_of(script: dict) -> str:
    return " ".join(str(p["fala"]).strip() for p in script["trechos"])


def speak(script: dict, engine: Path, folder: Path, takes: int = 4) -> list[Path]:
    """engine é a pasta servers/ggml do ZONOS3 já compilado, com os pesos em gguf/."""
    folder.mkdir(parents=True, exist_ok=True)
    voice, out = engine / "../../assets/default_voices/Portuguese/Thiago_pt_M_1.embedding.npy", []
    helped = subprocess.run([str(engine / "build/zonos3-cli"), "--help"], capture_output=True, text=True)
    lang = ["--language", "pt_br"] if "--language" in helped.stdout + helped.stderr else []
    for seed in range(1, takes + 1):
        target = folder / f"tomada-{seed}.wav"
        subprocess.run([str(engine / "build/zonos3-cli"), str(engine / "gguf/backbone-ptq.gguf"), "--tts", text_of(script), str(target), "--speaker-embedding", str(voice),
                        "--zac", str(engine / "gguf/zac.gguf"), *lang, "--seed", str(seed), "--max", "1400"], check=True, capture_output=True, timeout=2400)
        out.append(target)
    return out


def load(path: Path):
    """Mono, 48 kHz, sem silêncio nas pontas e com volume de fala constante."""
    import numpy as np
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-ac", "1", "-ar", str(RATE), "-f", "f32le", "-"], capture_output=True, check=True).stdout
    audio = np.frombuffer(raw, "<f4").astype(np.float64)
    loud = np.flatnonzero(np.abs(audio) > .01 * np.abs(audio).max() + .004)
    audio = audio[max(0, loud[0] - RATE // 40):loud[-1] + RATE // 8].copy()
    width = RATE // 50
    level = np.sqrt(np.convolve(audio ** 2, np.ones(width) / width, "same"))
    audio *= 10 ** (-19 / 20) / np.sqrt((audio[level > level.max() * .08] ** 2).mean())
    edge = int(RATE * .012)
    audio[:edge] *= np.linspace(0, 1, edge)
    audio[-edge:] *= np.linspace(1, 0, edge)
    return audio


def cleanliness(audio) -> float:
    """Relação entre voz e ruído, em dB. Voz rouca fica baixa: a voz 4 reprovada media 8 a 9."""
    import numpy as np
    import parselmouth
    values = parselmouth.Sound(audio, RATE).to_harmonicity_cc().values
    return float(np.mean(values[values != -200]))


def hear(path: Path, model=None) -> list[dict]:
    import numpy as np
    from faster_whisper import WhisperModel
    model = model or WhisperModel("small", device="cpu", compute_type="int8")
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-vn", "-ac", "1", "-ar", "16000", "-f", "f32le", "-"], capture_output=True, check=True).stdout
    segments, _ = model.transcribe(np.frombuffer(raw, "<f4"), language="pt", word_timestamps=True, beam_size=5, condition_on_previous_text=False)
    return [{"palavra": w.word.strip(), "inicio": float(w.start), "fim": float(w.end)} for s in segments for w in s.words or []]


def match(script: dict, heard: list[dict]) -> float:
    return difflib.SequenceMatcher(None, fold(text_of(script)).split(), [w for h in heard for w in fold(h["palavra"]).split()], autojunk=False).ratio()


def align(script: dict, heard: list[dict], total: float) -> list[list[dict]]:
    """Dá início e fim a cada palavra do roteiro. Palavra ouvida diferente recebe o tempo entre as vizinhas."""
    words = [(n, w) for n, part in enumerate(script["trechos"]) for w in str(part["fala"]).split()]
    mine, theirs = [fold(w) for _, w in words], [fold(h["palavra"]) for h in heard]
    times: list[list[float] | None] = [None] * len(words)
    for a, b, size in difflib.SequenceMatcher(None, mine, theirs, autojunk=False).get_matching_blocks():
        for k in range(size):
            times[a + k] = [heard[b + k]["inicio"], heard[b + k]["fim"]]
    i = 0
    while i < len(times):
        if times[i] is not None:
            i += 1
            continue
        j = i
        while j < len(times) and times[j] is None:
            j += 1
        start = times[i - 1][1] if i else 0.0
        end = max(start + .05 * (j - i), times[j][0] if j < len(times) else total)
        weight = [len(mine[k]) + 1 for k in range(i, j)]
        clock = start
        for k in range(i, j):
            step = (end - start) * weight[k - i] / sum(weight)
            times[k] = [clock, clock + step]
            clock += step
        i = j
    out: list[list[dict]] = [[] for _ in script["trechos"]]
    for (n, word), (a, b) in zip(words, times):
        out[n].append({"palavra": word, "inicio": round(a, 3), "fim": round(b, 3)})
    return out


def alvos(script: dict) -> list[list[float | None]]:
    """Silêncio pedido depois de cada palavra, em segundos. None deixa como a voz falou. O fim do trecho pode ter a própria `pausa`."""
    usual = script.get("pausa_entre_frases")
    out = [[usual if w[-1] in ".!?" else None for w in str(p["fala"]).split()] for p in script["trechos"]]
    for part, row in zip(script["trechos"], out):
        row[-1] = part.get("pausa", row[-1])
    out[-1][-1] = None   # depois da última fala já existe o respiro da montagem
    return out


def pausar(script: dict, words: list[list[dict]], audio):
    """Ajusta só o silêncio entre as frases: acha o trecho quieto de verdade e põe ou tira o que falta. A fala não é esticada."""
    import numpy as np
    step = RATE // 100
    level = np.sqrt((audio[:len(audio) // step * step].reshape(-1, step) ** 2).mean(axis=1))
    quiet = level < .06 * np.percentile(level, 95)
    flat, goals = [dict(w) for part in words for w in part], [g for row in alvos(script) for g in row]
    pieces, last, shift, moved = [], 0, 0.0, [dict(w) for w in flat]
    for k, goal in enumerate(goals[:-1]):
        a, b = flat[k], flat[k + 1]
        if goal is not None:
            low, high = int(max((a["inicio"] + a["fim"]) / 2, a["fim"] - .4) * 100), int(min((b["inicio"] + b["fim"]) / 2, b["inicio"] + .4) * 100) + 1
            low = max(low, last // step)
            best, run = (0, 0), 0
            for i in range(low, min(high, len(quiet))):
                run = run + 1 if quiet[i] else 0
                best = max(best, (run, i + 1))
            size, end = best
            if not size:
                raise RuntimeError(f"não achei silêncio depois de '{a['palavra']}'; a pausa cortaria a fala")
            extra = round(goal - size / 100, 2)
            middle = (end - size / 2) * step
            left, right = (int(middle), int(middle)) if extra >= 0 else (int(middle + extra * RATE / 2), int(middle - extra * RATE / 2))
            pieces += [audio[last:left], np.zeros(max(0, round(extra * RATE)))]
            last = right
            moved[k]["fim"] = round((end - size) / 100 + shift, 3)
            shift += extra
            flat[k + 1]["inicio"] = end / 100
        moved[k + 1] |= {"inicio": round(flat[k + 1]["inicio"] + shift, 3), "fim": round(flat[k + 1]["fim"] + shift, 3)}
    rows = iter(moved)
    return np.concatenate([*pieces, audio[last:]]), [[next(rows) for _ in part] for part in words]


def choose(script: dict, takes: list[Path], folder: Path) -> dict:
    """Fica com a tomada mais bem entendida; no empate, a mais limpa."""
    import soundfile
    from faster_whisper import WhisperModel
    model, rows = WhisperModel("small", device="cpu", compute_type="int8"), []
    for take in takes:
        audio, clean = load(take), folder / f"{take.stem}-limpa.wav"
        soundfile.write(clean, audio, RATE)
        heard = hear(clean, model)
        rows.append({"arquivo": clean.name, "compreensao": round(match(script, heard), 3), "limpeza_db": round(cleanliness(audio), 1), "duracao": round(len(audio) / RATE, 2), "ouvido": heard})
        print({k: v for k, v in rows[-1].items() if k != "ouvido"}, flush=True)
    rows_by_quality = sorted(rows, key=lambda r: (round(r["compreensao"] / .02), r["limpeza_db"]), reverse=True)
    best = rows_by_quality[0]
    if best["compreensao"] < .85:
        raise RuntimeError(f"nenhuma tomada ficou clara: melhor {best['compreensao']}")
    result = {**VOZ, "arquivo": best["arquivo"], "duracao": best["duracao"], "compreensao": best["compreensao"], "limpeza_db": best["limpeza_db"],
              "palavras": align(script, best["ouvido"], best["duracao"]), "tomadas": [{k: v for k, v in r.items() if k != "ouvido"} for r in rows]}
    if "pausa_entre_frases" in script:
        for row in rows_by_quality:   # a melhor tomada que tenha silêncio de verdade em todos os pontos
            try:
                paused, words = pausar(script, align(script, row["ouvido"], row["duracao"]), soundfile.read(folder / row["arquivo"])[0])
                if row["compreensao"] >= .85:
                    break
            except RuntimeError as error:
                print(row["arquivo"], error, flush=True)
        else:
            raise RuntimeError("nenhuma tomada clara aceitou as pausas pedidas")
        soundfile.write(folder / "voz-com-pausas.wav", paused, RATE)
        result |= {k: row[k] for k in ("compreensao", "limpeza_db")} | {"tomada": row["arquivo"], "arquivo": "voz-com-pausas.wav", "duracao": round(len(paused) / RATE, 2), "palavras": words}
    (folder / "voz.json").write_text(json.dumps(result, ensure_ascii=False, indent=1), encoding="utf-8")
    return result
