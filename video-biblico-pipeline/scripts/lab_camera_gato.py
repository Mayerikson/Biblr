"""Laboratório, fora da main: remonta o gato da execução 52753286676 só com a câmera nova. Mesmas imagens, mesma voz e o mesmo som, byte a byte."""
import hashlib
import json
import shutil
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from vbp.motor import critico, montagem  # noqa: E402

read = lambda p: json.loads(p.read_text(encoding="utf-8"))
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
work, old, new = Path("pasta"), Path("antes"), Path("depois")
new.mkdir(exist_ok=True)
script, voice, dossier = read(work / "roteiro.json"), read(work / "voz/voz.json"), read(old / "dossie.json")
assert sha(old / "video.mp4") == dossier["video_sha256"] and [p["fala"] for p in script["trechos"]] == [p["fala"] for p in dossier["roteiro"]["trechos"]]
files = [work / "cenas" / s["arquivo"] for s in dossier["cenas"]]
assert [sha(f) for f in files] == [s["sha256"] for s in dossier["cenas"]], "alguma imagem não é a mesma"
done = montagem.render(script, voice, files, new / "imagem.mp4")
subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(new / "imagem.mp4"), "-i", str(old / "video.mp4"), "-map", "0:v", "-map", "1:a", "-c", "copy", "-movflags", "+faststart", str(new / "video.mp4")], check=True)
(new / "imagem.mp4").unlink()
sound = [subprocess.run(["ffmpeg", "-v", "error", "-i", str(d / "video.mp4"), "-map", "0:a", "-c", "copy", "-f", "md5", "-"], capture_output=True, text=True, check=True).stdout.strip() for d in (old, new)]
assert sound[0] == sound[1], "o som não é o mesmo"
shutil.copy(old / "legendas.srt", new)
dossier |= {"gerado_em": datetime.now(timezone.utc).isoformat(timespec="seconds"), "video_sha256": sha(new / "video.mp4"), "nota_do_founder": None, "remontagem": {"origem": "52753286676", "mudou": "só a câmera", "som": sound[0]}}
(new / "dossie.json").write_text(json.dumps(dossier, ensure_ascii=False, indent=1), encoding="utf-8")
rows = {}
for name, folder in (("antes", old), ("depois", new)):
    piece = critico.ler(folder)
    rows[name] = critico.camera(piece["video"], piece["cenas"])
    print(name, piece["total"], critico.camera_calma(piece, rows[name]))
(new / "camera.json").write_text(json.dumps(rows, indent=1), encoding="utf-8")
subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(old / "video.mp4"), "-i", str(new / "video.mp4"), "-filter_complex",
                "[0:v]scale=960:-2,drawtext=text=ANTES:x=24:y=24:fontsize=44:fontcolor=white:box=1:boxcolor=black@0.6:boxborderw=12[a];[1:v]scale=960:-2,drawtext=text=DEPOIS:x=24:y=24:fontsize=44:fontcolor=white:box=1:boxcolor=black@0.6:boxborderw=12[b];[a][b]hstack[v]",
                "-map", "[v]", "-map", "0:a", "-c:v", "libx264", "-crf", "20", "-preset", "medium", "-pix_fmt", "yuv420p", "-c:a", "copy", "-movflags", "+faststart", str(new / "antes-e-depois.mp4")], check=True)
show = lambda name, key: f"{max(m[key] for m in rows[name] if m):.1%}".replace(".", ",")
(new / "relatorio.md").write_text("\n".join(["# O Segredo da Queda do Gato: câmera nova", "", "Remontagem da execução 52753286676. Mesmas 13 cenas, mesma voz e mesma música, conferidas por código. Só a câmera mudou. **Sua nota:** sem nota.", "",
                                             "| Maior valor numa cena | Antes | Depois |", "| --- | --- | --- |", *(f"| {t} | {show('antes', k)} | {show('depois', k)} |" for t, k in (("Zoom", "zoom"), ("Deslocamento", "deslocamento"), ("Tranco no corte", "tranco"))), "",
                                             "Abra `antes-e-depois.mp4` para ver os dois lado a lado e `video.mp4` para dar a nota."]) + "\n", encoding="utf-8")
print((new / "relatorio.md").read_text(encoding="utf-8"), done["quadros"])
