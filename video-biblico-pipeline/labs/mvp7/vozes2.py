"""Laboratório, rodada 2: a narração inteira de uma vez, em vozes que ficaram fora da rodada 1. Nenhuma pessoa é clonada por nós.

    python vozes2.py qwen|qwen-prontas|voxcpm|supertonic PASTA
"""
import sys
import time
from pathlib import Path

import numpy as np
import soundfile as sf

TEXT = ("A Lua está indo embora. Todo ano, ela fica quase quatro centímetros mais longe da Terra. Astronautas deixaram espelhos lá em cima, "
        "e cientistas medem a distância com laser. E sabe quem está empurrando a Lua? O mar. As marés jogam a Lua para longe e freiam a Terra. "
        "Por isso, os nossos dias estão ficando mais longos. Um dia, ela vai parecer pequena demais para cobrir o Sol. Será o fim dos eclipses totais. "
        "Se você puder ver um, veja. Eles não vão durar para sempre.")
CLEAN = "crystal clear smooth voice, no rasp, no vocal fry, no hoarseness, natural Brazilian intonation, engaging storyteller, professional studio recording"
VOICES = {
    "h30": f"Brazilian Portuguese native speaker from São Paulo, man around 30, medium pitch, bright and friendly, {CLEAN}",
    "h40": f"Brazilian Portuguese native speaker, television documentary narrator, man around 40, medium low pitch, full resonant and warm, confident, {CLEAN}",
    "m35": f"Brazilian Portuguese native speaker, woman around 35, science documentary narrator, medium pitch, warm and curious, {CLEAN}",
}


def qwen():
    import torch
    from qwen_tts import Qwen3TTSModel
    model = Qwen3TTSModel.from_pretrained("Qwen/Qwen3-TTS-12Hz-1.7B-VoiceDesign", device_map="cpu", dtype=torch.float32)

    def say(who):
        wavs, rate = model.generate_voice_design(text=TEXT, language="Portuguese", instruct=VOICES[who])
        return wavs[0], rate
    return say, list(VOICES)


def qwen_prontas():
    import torch
    from qwen_tts import Qwen3TTSModel
    model = Qwen3TTSModel.from_pretrained("Qwen/Qwen3-TTS-12Hz-1.7B-CustomVoice", device_map="cpu", dtype=torch.float32)

    def say(who):
        wavs, rate = model.generate_custom_voice(text=TEXT, language="Portuguese", speaker=who, instruct="Warm, curious science documentary narrator, natural Brazilian Portuguese intonation")
        return wavs[0], rate
    return say, ["Ryan", "Aiden"]


def voxcpm():
    from voxcpm import VoxCPM
    model = VoxCPM.from_pretrained("openbmb/VoxCPM2", load_denoiser=False, optimize=False, device="cpu")

    def say(who):
        return model.generate(text=f"({VOICES[who]}){TEXT}", cfg_value=2.0, inference_timesteps=16), model.tts_model.sample_rate
    return say, list(VOICES)


def supertonic():
    from supertonic import TTS
    tts = TTS(auto_download=True)

    def say(who):
        wav, _ = tts.synthesize(TEXT, voice_style=tts.get_voice_style(voice_name=who), lang="pt", total_steps=12, speed=1.0)
        return wav, tts.sample_rate
    return say, ["M1", "M2", "M3", "M4", "M5", "F1", "F3"]


def main():
    name, folder = sys.argv[1], Path(sys.argv[2])
    folder.mkdir(parents=True, exist_ok=True)
    try:
        import torch
        torch.manual_seed(7)
    except ImportError:
        pass
    say, who = {"qwen": qwen, "qwen-prontas": qwen_prontas, "voxcpm": voxcpm, "supertonic": supertonic}[name]()
    for voice in who:
        begin = time.time()
        try:
            audio, rate = say(voice)
            audio = np.asarray(audio, np.float32).reshape(-1)
            sf.write(folder / f"{name}-{voice}.wav", audio, rate)
            print(voice, f"{len(audio) / rate:.1f} s de áudio em {time.time() - begin:.0f} s", flush=True)
        except Exception as error:
            print(voice, "ERRO", repr(error)[:300], flush=True)


if __name__ == "__main__":
    main()
