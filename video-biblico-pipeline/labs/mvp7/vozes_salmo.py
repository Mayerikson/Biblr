"""Laboratório: cinco vozes criadas por descrição leem o mesmo trecho do Salmo 23. Nenhuma pessoa real é imitada ou clonada.

    python vozes_salmo.py PASTA
"""
import json
import sys
import time
from pathlib import Path

import numpy as np
import soundfile as sf
import torch
from voxcpm import VoxCPM

TEXT = ("O Salmo vinte e três começa em paz. Pasto verde, água tranquila. Mas, no meio do caminho, a paisagem escurece. "
        "E é ali que a oração muda. Ainda que eu andasse pelo vale da sombra da morte, não temeria mal algum, "
        "porque tu estás comigo. Se hoje o seu dia está escuro, ore só esta parte: tu estás comigo.")
BASE = "Brazilian Portuguese native speaker, clear diction, natural human breathing, not robotic, close studio microphone, "
VOICES = {
    "1": "man around 65, very deep resonant bass voice, solemn and dignified Bible reading, slow pace, long pauses, fatherly tenderness",
    "2": "man around 50, deep chesty voice with slight rasp, late night radio prayer, intimate, low volume, firm conviction, slow pace",
    "3": "man around 40, warm baritone, passionate preacher speaking softly, rising emotion, strong emphasis on key words, dramatic pauses",
    "4": "man around 75, wise grandfather, aged gentle deep voice, comforting and affectionate, unhurried storytelling",
    "5": "woman around 55, low warm contralto voice, motherly, calm prayer beside the bed, tender and reassuring, slow pace",
}


def main():
    folder = Path(sys.argv[1])
    folder.mkdir(parents=True, exist_ok=True)
    model = VoxCPM.from_pretrained("openbmb/VoxCPM2", load_denoiser=False, optimize=False, device="cpu")
    rate, rows = model.tts_model.sample_rate, []
    for name, style in VOICES.items():
        torch.manual_seed(23)
        begin = time.time()
        audio = np.asarray(model.generate(text=f"({BASE}{style}){TEXT}", cfg_value=2.0, inference_timesteps=10), np.float32).reshape(-1)
        sf.write(folder / f"voz-{name}.wav", audio, rate)
        seconds = len(audio) / rate
        rows.append({"voz": name, "audio_s": round(seconds, 1), "gerar_s": round(time.time() - begin, 1),
                     "palavras_min": round(len(TEXT.split()) * 60 / seconds), "pico": round(float(np.abs(audio).max()), 3)})
        print(json.dumps(rows[-1]), flush=True)


main()
