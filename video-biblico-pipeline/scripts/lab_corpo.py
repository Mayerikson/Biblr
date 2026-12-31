"""Laboratório, fora da main: passa a conferência do corpo nas imagens geradas de uma execução. Não gera nada."""
import json
import sys
import time
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from vbp.motor import corpo, texto  # noqa: E402

# Rótulos dados a olho em 31/12/2026, antes do teste, só para o gato. "duvidosa": orelha numa ponta e focinho na outra.
OLHO = {"trecho-05": "defeito", "trecho-09": "duvidosa"}


def ask(question, image):
    try:
        got = texto.ask(question, 0, [image], 700)
    except RuntimeError as exc:
        print("sem resposta:", str(exc)[:120], flush=True)
        return None
    return got if isinstance(got, dict) else None


rows = []
for n, path in enumerate(sorted(Path("cenas").glob("trecho-*.png")), 1):
    began = time.monotonic()
    got = corpo.conferir(path, ask)
    rows.append({"imagem": path.stem, "olho": OLHO.get(path.stem, "boa") if sys.argv[1] == "gato" else "sem rótulo", "segundos": round(time.monotonic() - began), **got})
    print(rows[-1]["imagem"], rows[-1]["olho"], got["situacao"], got["motivos"], rows[-1]["segundos"], flush=True)
    if n % 4 == 0:
        urllib.request.urlopen(urllib.request.Request("http://127.0.0.1:11434/api/generate", json.dumps({"model": texto.MODEL, "keep_alive": 0}).encode()), timeout=60).read()
Path(f"corpo-{sys.argv[1]}.json").write_text(json.dumps(rows, ensure_ascii=False, indent=1), encoding="utf-8")
