"""Laboratório: voz grave e própria para os salmos, lendo o Salmo 23 inteiro sem serviço pago.

Referência: a voz masculina sintética do VoxCPM2 que o fundador aprovou, com tom e timbre mais graves. Nenhuma pessoa é clonada.
    python vozes_salmo.py REFERENCIA.wav PASTA
"""
import json
import sys
import time
from pathlib import Path

import numpy as np
import soundfile as sf

LINES = [  # frase, silêncio depois
    ("O Salmo vinte e três começa em paz.", .9), ("Pasto verde, água tranquila.", 1.0), ("Mas, no meio do caminho, a paisagem escurece.", 1.7),
    ("Quem escreve conhece ovelhas.", .7), ("A tradição diz que é Davi, o menino que cuidava do rebanho do pai.", .9),
    ("Ele sabe que, para chegar ao pasto, às vezes é preciso atravessar o escuro.", 1.3), ("E é ali que a oração muda.", 1.0),
    ("Antes, Davi falava sobre Deus: ele me guia.", 1.1), ("No vale, passa a falar com Deus.", 1.7),
    ("Ainda que eu andasse pelo vale da sombra da morte, não temeria mal algum, porque tu estás comigo.", 2.2),
    ("Se hoje o seu dia está escuro, ore só esta parte: tu estás comigo.", .3)]
STYLE = "slow, solemn and tender, deep low voice, like a quiet prayer"
DEEP = {"a": (102, .95), "b": (92, .91)}  # tom médio em Hz, tamanho da garganta
SHORT = "An elderly man with a very deep, low bass voice, speaking slowly and gently"


def tone(audio, rate):
    import parselmouth
    f = parselmouth.Sound(audio.astype(np.float64), rate).to_pitch_ac(pitch_floor=50, pitch_ceiling=400).selected_array["frequency"]
    return float(np.median(f[f > 0])) if (f > 0).any() else 0.0


def deepen(source, target, hz, formant):
    from parselmouth import praat
    import parselmouth
    out = praat.call(parselmouth.Sound(str(source)), "Change gender", 60, 300, formant, hz, 1.0, 1.0)
    sf.write(target, np.asarray(out.values).T, int(out.sampling_frequency))


def main():
    import torch
    from voxcpm import VoxCPM
    source, folder = Path(sys.argv[1]), Path(sys.argv[2])
    folder.mkdir(parents=True, exist_ok=True)
    refs = {}
    for name, (hz, formant) in DEEP.items():
        refs[name] = Path(f"ref-{name}.wav")
        deepen(source, refs[name], hz, formant)
    model = VoxCPM.from_pretrained("openbmb/VoxCPM2", load_denoiser=False, optimize=False, device="cpu")
    rate = model.tts_model.sample_rate

    def say(text, seed, **extra):
        torch.manual_seed(seed)
        return np.asarray(model.generate(text=text, cfg_value=2.0, inference_timesteps=10, **extra), np.float32).reshape(-1)

    drafts = []
    for seed in range(1, 6):
        audio = say(f"({SHORT}){LINES[4][0]} {LINES[6][0]}", seed)
        drafts.append((tone(audio, rate), seed, audio))
        print(json.dumps({"descricao": seed, "tom_hz": round(drafts[-1][0])}), flush=True)
    low = min((d for d in drafts if d[0] > 60), key=lambda d: d[0])
    if low[0] < 125:
        refs["c"] = Path("ref-c.wav")
        sf.write(refs["c"], low[2], rate)
    for name, ref in refs.items():
        begin, parts = time.time(), [np.zeros(int(rate * .4), np.float32)]
        for n, (text, pause) in enumerate(LINES):
            parts += [say(f"({STYLE}){text}", 23 + n, reference_wav_path=str(ref)), np.zeros(int(rate * pause), np.float32)]
        audio = np.concatenate(parts)
        sf.write(folder / f"salmo23-voz-{name}.wav", audio, rate)
        print(json.dumps({"voz": name, "tom_hz": round(tone(audio, rate)), "audio_s": round(len(audio) / rate, 1), "gerar_s": round(time.time() - begin)}), flush=True)


main()
