"""Ponta a ponta: pontos, eliminação e escolha, com o modelo real."""
import json, sys
from pathlib import Path
sys.path.insert(0, str(Path.cwd()))
from vbp import pacote
from vbp.motor.texto import MODEL
p = pacote.Pasta(Path(sys.argv[2]))
d = pacote.julgar(Path(sys.argv[1]), p.dossie["tema"], p.fala, MODEL)
for r in d["capas"]:
    print("JULGADA", json.dumps({k: r[k] for k in ("capa", "texto", "corpo", "vetada", "avisos", "julgamento")} | {"total": r["pontos"]["total"], "medido": r["pontos"]["medido"]}, ensure_ascii=False), flush=True)
best = next((r for r in d["capas"] if r["capa"] == d["capa_recomendada"]), None)
print("ESCOLHIDA", d["capa_recomendada"], best and pacote.motivo(best))
