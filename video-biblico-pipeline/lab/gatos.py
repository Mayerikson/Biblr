"""Levanta filmagem real e livre de gatos no Wikimedia Commons: categorias primeiro, busca depois. Só metadados e quadros."""
import json, subprocess, sys, time, urllib.parse
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from vbp.motor.cenas import licence, clean, frame
from vbp.motor.texto import get_json
OUT = Path("saida"); (OUT / "q").mkdir(parents=True, exist_ok=True)
API = "https://commons.wikimedia.org/w/api.php?action=query&format=json&"
def ask(**p):
    for w in (8, 20, 40, 60, None):
        d = get_json(API + urllib.parse.urlencode(p))
        if "error" not in d: return d
        if w is None: print("ocupado", p.get("gsrsearch")); return {}
        time.sleep(w)
seen, titles, fila = set(), {}, [(c, 0) for c in ("Category:Videos of cats", "Category:Videos of Felis silvestris catus", "Category:Videos of kittens", "Category:Falling cats", "Category:Falling Cat", "Category:Cat righting reflex", "Category:Jumping cats", "Category:Animated images of cats", "Category:Videos of Felis catus")]
while fila:
    c, n = fila.pop(0)
    if c in seen: continue
    seen.add(c); more = {}
    while True:
        d = ask(list="categorymembers", cmtitle=c, cmtype="file|subcat", cmlimit=500, **more)
        for m in (d.get("query") or {}).get("categorymembers", []):
            if m["ns"] == 14:
                if n < 3 and len(seen) < 120: fila.append((m["title"], n + 1))
            elif m["title"].lower().endswith((".webm", ".ogv", ".mpg", ".mpeg", ".mp4", ".gif")): titles.setdefault(m["title"], c)
        more = d.get("continue") or {}
        if not more: break
print("categorias", len(seen), "arquivos", len(titles), flush=True)
for q in ("cat falling righting reflex", "Marey chat chute", "cat jumping", "kitten playing", "cat yawning", "cat staring camera", "cat walking fence", "cat climbing", "cat slow motion", "cats weightless zero gravity", "cat licking paw", "cat sleeping", "cat tail", "funny cat"):
    d = ask(list="search", srnamespace=6, srlimit=40, srsearch=q + " filetype:video")
    for m in (d.get("query") or {}).get("search", []): titles.setdefault(m["title"], "busca: " + q)
rows, T = [], list(titles)
for i in range(0, len(T), 20):
    d = ask(prop="videoinfo", viprop="url|size|mime|extmetadata|derivatives", titles="|".join(T[i:i + 20]))
    for p in ((d.get("query") or {}).get("pages") or {}).values():
        v = (p.get("videoinfo") or [{}])[0]; m = v.get("extmetadata") or {}; lic = licence(m)
        if not lic: continue
        files = sorted([x for x in v.get("derivatives", []) if x.get("height") and "video" in x.get("type", "")], key=lambda x: x["height"])
        rows.append({"titulo": p["title"][5:], "de": titles.get(p["title"]), "w": v.get("width"), "h": v.get("height"), "dur": float(v.get("duration") or 0), "situacao": lic[0], "licenca": lic[1], "autor": clean((m.get("Artist") or {}).get("value"))[:120],
                     "pagina": v.get("descriptionurl"), "descricao": clean((m.get("ImageDescription") or {}).get("value"))[:200], "url": v.get("url"), "leve": next((x["src"] for x in files if x["height"] >= 240), v.get("url")), "alta": (files[-1]["src"] if files else v.get("url"))})
rows = [r for r in rows if r["dur"] > 0 and (r["w"] or 0) >= 320]
rows.sort(key=lambda r: (-(min(r["w"], 1920)), r["titulo"])); print("livres", len(rows), flush=True)
def sheet(k):
    r = rows[k]; D = min(r["dur"], 300); fs = []
    for j in range(8):
        f = OUT / "q" / f"{k:03d}-{j}.jpg"
        if frame(r["leve"], D * (j + .5) / 8, f, 320): fs.append(f)
    if len(fs) < 3: r["quadros"] = 0; return
    r["quadros"] = len(fs); r["n"] = k
    lst = OUT / "q" / f"{k:03d}.txt"; lst.write_text("".join(f"file '{f.name}'\n" for f in fs))
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-i", str(lst), "-vf", f"scale=240:180:force_original_aspect_ratio=decrease,pad=240:180:(ow-iw)/2:(oh-ih)/2,tile=8x1", "-frames:v", "1", str(OUT / f"f{k:03d}.jpg")])
with ThreadPoolExecutor(4) as ex: list(ex.map(sheet, range(min(len(rows), 260))))
(OUT / "lista.json").write_text(json.dumps(rows, ensure_ascii=False, indent=1))
subprocess.run("cd saida && tar cf folhas.tar f*.jpg && rm -rf q f*.jpg", shell=True)
