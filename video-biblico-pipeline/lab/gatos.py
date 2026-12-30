"""Baixa com calma os vídeos de gato escolhidos. Um por vez, com espera quando o acervo pede."""
import json, time, urllib.request, urllib.error, sys
from pathlib import Path
R = json.loads(Path(__file__).with_name("lista.json").read_text()); OUT = Path("saida"); OUT.mkdir(exist_ok=True)
K = [int(x) for x in Path(__file__).with_name("quais.txt").read_text().split()]
UA = {"User-Agent": "Biblr/0.3 (https://github.com/Mayerikson/Biblr; motor MVP7)"}
for k in K:
    r = R[k]; url = r["alta"] if (r["w"] or 0) <= 1920 or "1080p" in r["alta"] else r["alta"]
    if (r["w"] or 0) > 1920:
        url = r["alta"].replace("2160p", "1080p").replace("1440p", "1080p")
    for w in (15, 45, 90, None):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=300) as x: d = x.read(400_000_000)
            ext = url.split("?")[0].rsplit(".", 1)[-1]; (OUT / f"{k:03d}.{ext}").write_bytes(d); print(k, len(d) // 1000, "kB", flush=True); break
        except urllib.error.HTTPError as e:
            print(k, e.code, flush=True)
            if e.code == 404 and url != r["url"]: url = r["url"]; continue
            if w is None: break
            time.sleep(int(e.headers.get("Retry-After") or w))
        except Exception as e: print(k, repr(e)[:100], flush=True); time.sleep(5)
    time.sleep(2.5)
