"""Laboratório: procura vídeos no acervo público da NASA e faz uma folha de quadros de cada um para escolha humana."""
import json, re, subprocess, sys, urllib.parse, urllib.request
from pathlib import Path

QUERIES = ["total solar eclipse corona", "solar eclipse 2024 totality", "solar eclipse 2017 timelapse", "Apollo laser ranging retroreflector", "lunar laser ranging station",
           "Goddard laser ranging telescope night", "Apollo 14 astronaut lunar surface", "Apollo 15 rover", "Apollo 17 moonwalk", "Artemis II moon flyby", "Orion moon close flyby",
           "moon LRO tour 4K", "moon rises space station", "earth rotating 4K", "Earth views space station 4K", "earthrise", "supermoon", "ocean tides", "moon"]
out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)


def get(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Biblr/lab"}), timeout=60) as r:
        return r.read()


rows, seen = [], set()
for q in QUERIES:
    try:
        items = json.loads(get("https://images-api.nasa.gov/search?media_type=video&page_size=12&q=" + urllib.parse.quote(q)))["collection"]["items"]
    except Exception as e:
        print(q, "ERRO", e); continue
    for item in items[:7]:
        d = item["data"][0]; nid = d["nasa_id"]
        if nid in seen: continue
        seen.add(nid)
        try:
            files = [i["href"].replace("http://", "https://") for i in json.loads(get("https://images-api.nasa.gov/asset/" + urllib.parse.quote(nid)))["collection"]["items"]]
            pick = next((f for s in ("~mobile.mp4", "~small.mp4", "~preview.mp4", "~medium.mp4", "~orig.mp4") for f in files if f.endswith(s)), None)
            if not pick: continue
            n = len(rows); url = urllib.parse.quote(pick, safe=":/~%")
            dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", url], capture_output=True, text=True, timeout=90).stdout or 0)
            if not dur or dur > 1500: continue
            for k in range(10):
                subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{dur * (k + .5) / 10:.2f}", "-i", url, "-frames:v", "1", "-vf",
                                "scale=240:135:force_original_aspect_ratio=decrease,pad=240:135:(ow-iw)/2:(oh-ih)/2", str(out / f"q{k}.png")], timeout=120)
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(out / "q%d.png"), "-vf", "tile=10x1", "-frames:v", "1", str(out / f"n{n:03d}.jpg")], timeout=60)
            for old in out.glob("q*.png"): old.unlink()
            rows.append({"n": n, "id": nid, "titulo": d.get("title"), "centro": d.get("center"), "data": d.get("date_created", "")[:10], "dur": round(dur, 1), "busca": q,
                         "desc": re.sub(r"\s+", " ", d.get("description", ""))[:400], "arquivos": [f for f in files if f.endswith((".mp4", ".mov"))]})
            print(n, nid, round(dur), d.get("title"), flush=True)
        except Exception as e:
            print(nid, "ERRO", str(e)[:80])
(out / "nasa.json").write_text(json.dumps(rows, ensure_ascii=False, indent=1), encoding="utf-8")
