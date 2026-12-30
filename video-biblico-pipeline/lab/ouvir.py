import json, glob
from faster_whisper import WhisperModel
m = WhisperModel("medium", device="cpu", compute_type="int8"); o = {}
for f in sorted(glob.glob("saida/narracao-*.wav")):
    s, i = m.transcribe(f, language="pt", word_timestamps=True, beam_size=5, condition_on_previous_text=False)
    o[f.split("/")[-1]] = {"dur": i.duration, "w": [[w.word.strip(), round(w.start, 2), round(w.end, 2)] for x in s for w in x.words]}
json.dump(o, open("saida/ouvido.json", "w"), ensure_ascii=False)
