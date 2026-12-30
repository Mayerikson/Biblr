"""Teste: a voz do motor fala inglês? Vozes padrão do ZONOS3, sem clonar ninguém. Não integrar."""
import difflib, json, re, subprocess, sys
from pathlib import Path
import numpy as np, soundfile as sf

engine, out = Path(sys.argv[1]), Path(sys.argv[2]); out.mkdir(parents=True, exist_ok=True)
LINES = [("C", "New year, new me. I'm done making promises."), ("N", "Good for you, man."), ("C", "Except one."), ("N", "Don't say it."),
         ("C", "This is our year!"), ("N", "You're five and ten."), ("C", "I meant the next one."), ("N", "You said that last year."),
         ("C", "And I was right. It's next year now.")]
root = engine / "../../assets/default_voices"
found = sorted(p for p in root.rglob("*.embedding.npy") if "english" in str(p).lower() or "_en" in p.name.lower())
print("vozes:", [p.name for p in found])
men = [p for p in found if "_M_" in p.name] or found
assert len(men) >= 2, sorted(p.name for p in root.rglob("*.npy"))[:80]
cli = str(engine / "build/zonos3-cli")
h = subprocess.run([cli, "--help"], capture_output=True, text=True); h = h.stdout + h.stderr; print(h[:3000])
def say(text, voice, target):
    for lang in (["--language", "en_us"], ["--language", "en"], []):
        if lang and "--language" not in h: continue
        r = subprocess.run([cli, str(engine / "gguf/backbone-ptq.gguf"), "--tts", text, str(target), "--speaker-embedding", str(voice), "--zac", str(engine / "gguf/zac.gguf"), *lang, "--seed", "1", "--max", "400"], capture_output=True, text=True, timeout=600)
        if r.returncode == 0: return lang
        print("falhou", lang, r.stderr[-300:])
    raise SystemExit("sem voz")
from faster_whisper import WhisperModel
model, report = WhisperModel("small", device="cpu", compute_type="int8"), []
norm = lambda t: re.sub(r"[^a-z0-9 ]", "", t.lower().replace("5 and 10", "five and ten").replace("5 10", "five and ten")).split()
pairs = [(men[0], men[1])] + ([(men[2], men[3])] if len(men) > 3 else [(men[1], men[0])])
for k, (a, b) in enumerate(pairs, 1):
    parts, rate = [], None
    for i, (who, text) in enumerate(LINES):
        wav = Path("linha.wav"); lang = say(text, a if who == "C" else b, wav)
        x, rate = sf.read(wav); x = x.mean(1) if x.ndim > 1 else x
        loud = np.flatnonzero(np.abs(x) > .02 * np.abs(x).max()); x = x[max(0, loud[0] - rate // 50):loud[-1] + rate // 12]
        parts += [x * .12 / np.sqrt((x ** 2).mean()), np.zeros(int(rate * .22))]
    y = np.clip(np.concatenate(parts), -.98, .98); sf.write(out / f"dialogo-{k}.wav", y, rate)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(out / f"dialogo-{k}.wav"), "-b:a", "192k", str(out / f"dialogo-{k}.mp3")], check=True); (out / f"dialogo-{k}.wav").unlink()
    heard = " ".join(s.text for s in model.transcribe(str(out / f"dialogo-{k}.mp3"), language="en")[0])
    report.append({"dialogo": k, "cowboys": a.name, "49ers": b.name, "lingua": lang, "segundos": round(len(y) / rate, 1), "ouvido": heard,
                   "compreensao": round(difflib.SequenceMatcher(None, norm(" ".join(t for _, t in LINES)), norm(heard), autojunk=False).ratio(), 3)})
(out / "relatorio.json").write_text(json.dumps(report, ensure_ascii=False, indent=1)); print(json.dumps(report, indent=1))
