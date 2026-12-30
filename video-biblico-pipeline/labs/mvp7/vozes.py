"""Laboratório: gera a mesma narração em modelos de voz abertos. Vozes desenhadas por descrição; nenhuma pessoa é clonada.

    python vozes.py qwen|voxcpm|chatterbox PASTA
"""
import json
import sys
import time
from pathlib import Path

import numpy as np
import soundfile as sf
import torch

TEXT = ("Os registros antigos ajudam a reconstruir a história. Ao comparar as fontes, podemos distinguir os fatos das interpretações "
        "e compreender por que essa descoberta ainda importa. "  # texto fixo do Voice Lab
        "Quase toda a água do planeta é salgada. Mesmo assim, a chuva que nasce no mar cai doce. Então, de onde veio tanto sal? "
        "Terá sai de Ur dos caldeus, rumo a Canaã, com Abrão, Sarai e Ló.")
VOICES = {
    "mulher": "Brazilian Portuguese native speaker from São Paulo, adult woman around 35, warm, natural and human documentary narrator, "
              "medium low pitch, calm pace, soft breath, subtle emotion, clear diction, not robotic, studio recording",
    "homem": "Brazilian Portuguese native speaker from São Paulo, mature man around 45, deep, warm and human documentary narrator, "
             "calm pace, deliberate pauses, subtle emotion, clear diction, not robotic, studio recording",
}


def qwen():
    from qwen_tts import Qwen3TTSModel
    model = Qwen3TTSModel.from_pretrained("Qwen/Qwen3-TTS-12Hz-1.7B-VoiceDesign", device_map="cpu", dtype=torch.float32)

    def say(who):
        wavs, rate = model.generate_voice_design(text=TEXT, language="Portuguese", instruct=VOICES[who])
        return wavs[0], rate
    return say, list(VOICES)


def voxcpm():
    from voxcpm import VoxCPM
    model = VoxCPM.from_pretrained("openbmb/VoxCPM2", load_denoiser=False, optimize=False, device="cpu")

    def say(who):
        return model.generate(text=f"({VOICES[who]}){TEXT}", cfg_value=2.0, inference_timesteps=10), model.tts_model.sample_rate
    return say, list(VOICES)


def chatterbox():
    from chatterbox.mtl_tts import ChatterboxMultilingualTTS
    model = ChatterboxMultilingualTTS.from_pretrained(device="cpu")

    def say(who):
        parts = [t.strip() for t in TEXT.replace("? ", "?|").replace(". ", ".|").split("|")]
        out = []
        for part in parts:
            out += [model.generate(part, language_id="pt", exaggeration=.5, cfg_weight=.3).squeeze(0).numpy(), np.zeros(int(model.sr * .3))]
        return np.concatenate(out), model.sr
    return say, ["padrao"]


def main():
    name, folder = sys.argv[1], Path(sys.argv[2])
    folder.mkdir(parents=True, exist_ok=True)
    torch.manual_seed(7)
    begin = time.time()
    say, who = {"qwen": qwen, "voxcpm": voxcpm, "chatterbox": chatterbox}[name]()
    rows = [{"modelo": name, "carregar_s": round(time.time() - begin, 1)}]
    for voice in who:
        begin = time.time()
        audio, rate = say(voice)
        audio = np.asarray(audio, np.float32).reshape(-1)
        sf.write(folder / f"{name}-{voice}.wav", audio, rate)
        rows.append({"voz": voice, "audio_s": round(len(audio) / rate, 1), "gerar_s": round(time.time() - begin, 1), "hz": rate})
        print(json.dumps(rows[-1]), flush=True)
    (folder / f"{name}.json").write_text(json.dumps(rows, indent=1), encoding="utf-8")


main()
