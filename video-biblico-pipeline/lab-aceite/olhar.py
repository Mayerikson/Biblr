"""Teste de aceite: três rodadas por capa, soltando o modelo da memória entre elas. python olhar.py PASTA conjunto/capa ..."""
import json, sys, time
from pathlib import Path
sys.path.insert(0, str(Path.cwd()))
from vbp import pacote
from vbp.packaging import soltar_memoria
for item in sys.argv[2:]:
    for turn in ((1,) if item.startswith("nova") else (1, 2, 3)):
        t = time.monotonic(); r = pacote.conferir_corpo(Path(sys.argv[1]) / (item + ".jpg"))
        print("ACEITE", json.dumps({"capa": item, "rodada": turn, "s": round(time.monotonic() - t), **r}, ensure_ascii=False), flush=True)
        soltar_memoria()
