"""Vozes cômicas originais, criadas só por descrição. Nenhuma pessoa, dublador ou personagem existente é clonado ou citado."""
import sys, time
from pathlib import Path
import numpy as np, soundfile as sf, torch
BR = "Native Brazilian Portuguese speaker from São Paulo, clean dry studio recording, no echo, no background noise, clear diction. "
P = {
 "1-epico": (BR + "Man around 45, mock-epic movie trailer narrator parodying himself, over the top dramatic, big pauses, very expressive comic timing",
   "Olha o gato! Ele caiu. De costas! Sem paraquedas, sem plano, sem a menor vergonha na cara. Será o fim? Claro que não. Ele vira no ar e pousa em pé... como se tivesse sido de propósito."),
 "2-esnobe": (BR + "Pampered aristocratic house cat speaking, adult male voice, bored, snobbish, sarcastic and elegant, slightly nasal, drawling words, amused contempt",
   "Ai, humano... você achou mesmo que eu ia cair de costas? Eu? Querido, eu giro a frente, depois giro a traseira, e pouso em pé. Você tropeça no tapete."),
 "3-fofoca": (BR + "Man around 30, excited gossip telling a scandalous secret to a friend, playful, fast, high energy, laughing while talking, very expressive pitch changes",
   "Gente, vocês não vão acreditar! O gato despencou, de costas, e no meio do caminho ele resolveu virar! No ar! Sem se apoiar em nada! E ainda me olhou com cara de quem paga aluguel."),
 "4-locutor": (BR + "Man around 40, hyper excited radio sports commentator, fast, rising energy, shouting at the climax, comic exaggeration",
   "Lá vai o gato, caiu de costas, encolheu a patinha, girou a frente, girou a traseira, olha o rabo, olha o rabo... pousou! Pousou em pé! Que gato, minha gente, que gato!"),
 "5-ranzinza": (BR + "Grumpy old man around 65, dry deadpan humour, tired of everything, warm gravelly storyteller, slow with sudden outbursts of indignation",
   "Eu caio da cama e quebro um dente. O gato cai do telhado, de costas, vira no ar, pousa em pé... e vai dormir. Aí me dizem que a natureza é justa. Justa pra quem?"),
}
def main():
    name, out = sys.argv[1], Path(sys.argv[2]); out.mkdir(parents=True, exist_ok=True)
    if name == "qwen":
        from qwen_tts import Qwen3TTSModel
        m = Qwen3TTSModel.from_pretrained("Qwen/Qwen3-TTS-12Hz-1.7B-VoiceDesign", device_map="cpu", dtype=torch.float32)
        say = lambda d, t: (lambda r: (r[0][0], r[1]))(m.generate_voice_design(text=t, language="Portuguese", instruct=d))
    else:
        from voxcpm import VoxCPM
        m = VoxCPM.from_pretrained("openbmb/VoxCPM2", load_denoiser=False, optimize=False, device="cpu")
        say = lambda d, t: (m.generate(text=f"({d}){t}", cfg_value=2.0, inference_timesteps=16), m.tts_model.sample_rate)
    for seed in (7, 21):
        for k, (d, t) in P.items():
            torch.manual_seed(seed); a = time.time()
            try:
                x, r = say(d, t); x = np.asarray(x, np.float32).reshape(-1); sf.write(out / f"{k}-{name}-{seed}.wav", x, r); print(k, seed, round(len(x) / r, 1), "s em", round(time.time() - a), flush=True)
            except Exception as e: print(k, "ERRO", repr(e)[:200], flush=True)
main()
