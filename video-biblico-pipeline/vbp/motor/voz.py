"""Voz do canal (Thiago, ZONOS3-Mini, ou Puck, do Gemini) em uma tomada contínua, escolha da melhor tomada e tempo de cada palavra."""
from __future__ import annotations

import base64
import difflib
import json
import subprocess
import urllib.error
import urllib.request
import wave
from pathlib import Path

from .texto import fold

RATE = 48000
VOZ = {"nome": "Thiago", "modelo": "Zyphra/ZONOS3-Mini", "licenca": "pesos Apache-2.0, código MIT", "observacao": "voz padrão incluída no modelo; o repositório não informa quem é o locutor"}

PUCK = {"nome": "Puck", "modelo": "gemini-3.8-flash-tts", "licenca": "Gemini API, cota gratuita; conferir os termos antes de publicar", "observacao": "voz sintética pronta do Google; o texto da fala é enviado ao Google"}
GEMINI = "https://generativelanguage.googleapis.com/v1beta/interactions"
ESTILO = "Narrador de documentário em português do Brasil: natural, curioso e claro, em ritmo calmo."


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


def _pedir(body: dict, key: str) -> dict:
    request = urllib.request.Request(GEMINI, json.dumps(body).encode(), {"Content-Type": "application/json", "x-goog-api-key": key})
    try:
        with urllib.request.urlopen(request, timeout=180) as answer:
            return json.load(answer)
    except urllib.error.HTTPError as error:   # só o número: a resposta do servidor não vai para o registro público
        raise RuntimeError("a cota gratuita do Gemini acabou por agora" if error.code == 429 else f"o Gemini recusou o pedido (HTTP {error.code})") from None


def speak_puck(script: dict, key: str, folder: Path, takes: int = 2, ask=_pedir) -> tuple[list[Path], list[dict]]:
    """Mesmo texto, lido pela Puck. Não repete pedido que falhou, para não gastar a cota. Devolve as tomadas e o uso informado pelo Google."""
    if not key:
        raise ValueError("falta a chave GEMINI_API_KEY em Settings, Secrets and variables, Actions")
    folder.mkdir(parents=True, exist_ok=True)
    body = {"model": PUCK["modelo"], "input": [{"type": "user_input", "content": [{"type": "text", "text": text_of(script), "annotations": [{"type": "speech_metadata", "style": ESTILO}]}]}],
            "response_format": {"type": "audio", "mime_type": "audio/wav", "sample_rate": 24000}, "generation_config": {"speech_config": [{"voice": PUCK["nome"]}]}}
    out, used = [], []
    for take in range(1, takes + 1):
        try:
            answer = ask(body, key)
        except (RuntimeError, OSError) as error:
            if not out:
                raise
            print(f"tomada {take} não veio: {error}", flush=True)
            break
        sounds = [c["data"] for s in answer.get("steps") or [] if s.get("type") == "model_output" for c in s.get("content") or [] if c.get("type") == "audio" and c.get("data")]
        if len(sounds) != 1:
            raise RuntimeError("o Gemini não devolveu o áudio")
        data, target = base64.b64decode(sounds[0]), folder / f"tomada-{take}.wav"
        if data[:4] == b"RIFF":
            target.write_bytes(data)
        else:   # som sem cabeçalho: mono, 24 kHz, 16 bits
            with wave.open(str(target), "wb") as file:
                file.setnchannels(1)
                file.setsampwidth(2)
                file.setframerate(24000)
                file.writeframes(data)
        out.append(target)
        used.append(answer.get("usage") or {})
    return out, used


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


def choose(script: dict, takes: list[Path], folder: Path, who: dict = VOZ) -> dict:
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
    best = max(rows, key=lambda r: (round(r["compreensao"] / .02), r["limpeza_db"]))
    if best["compreensao"] < .85:
        raise RuntimeError(f"nenhuma tomada ficou clara: melhor {best['compreensao']}")
    result = {**who, "arquivo": best["arquivo"], "duracao": best["duracao"], "compreensao": best["compreensao"], "limpeza_db": best["limpeza_db"],
              "palavras": align(script, best["ouvido"], best["duracao"]), "tomadas": [{k: v for k, v in r.items() if k != "ouvido"} for r in rows]}
    (folder / "voz.json").write_text(json.dumps(result, ensure_ascii=False, indent=1), encoding="utf-8")
    return result
