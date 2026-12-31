"""Monta as capas do teste de aceite: python fazer.py VIDEO_GATO VIDEO_POLVO BASE.json SAIDA"""
import json, sys
from pathlib import Path
sys.path.insert(0, str(Path.cwd()))
from vbp import pacote
gato, polvo, base, out = map(Path, sys.argv[1:])
sets = json.loads(base.read_text())
f = lambda t, q, n, k: {"tipo": k, "texto": t, "prova": "Eles abrem o corpo para frear", "quadro": q, "trecho": n}
sets["gatoX"] = [f("Freia no ar", 21.767, 5, "acao"), f("Abre o corpo", 21.767, 5, "foco"), f("Vai frear", 29.967, 9, "foco")]
s = pacote._sessao()
cache = {}
def cut(image):
    from rembg import remove
    k = hash(image.tobytes())
    if k not in cache:
        c = remove(image, session=s).convert("RGBA"); cache[k] = pacote.aparar(c)
    return cache[k]
for name, ideas in sets.items():
    v = polvo if name.startswith("polvo") else gato
    prontos = {}
    for i in ideas:
        if i["quadro"] not in prontos:
            prontos[i["quadro"]] = cut(pacote.Pasta(v).cena(i)[0])
    d = pacote.capas(v, ideas, out / name, prontos=prontos)
    print(name, [(r["capa"], r["texto"], r["horizontal"]["sha256"][:12]) for r in d["capas"]], flush=True)
# cenas que a régua nunca viu, sem defeito, rotuladas antes da segunda tentativa
for name, v, ids in (("gato", gato, (0, 3, 4, 6, 11, 12)), ("polvo", polvo, (2, 4, 6, 11))):
    p = pacote.Pasta(v); (out / "nova").mkdir(exist_ok=True)
    for n in ids:
        p.cena({"trecho": n, "quadro": p.livres[n]})[0].save(out / "nova" / f"{name}-{n}.jpg", quality=92)
