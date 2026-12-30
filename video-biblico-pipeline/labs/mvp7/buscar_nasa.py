"""Laboratório: baixa as cenas escolhidas da NASA em boa resolução e procura fotos do espelho e do laser."""
import hashlib, json, re, sys, urllib.parse, urllib.request
from pathlib import Path

VIDEOS = json.loads(Path(__file__).with_name("escolhas.json").read_text(encoding="utf-8"))
PHOTOS = ["Apollo 11 laser ranging retro reflector", "AS11-40-5952", "laser ranging retroreflector moon", "Goddard laser ranging facility LRO moon", "laser ranging Goddard night beam",
          "Apollo 14 laser ranging retroreflector", "total solar eclipse 2017 corona Madras", "total solar eclipse 2024 Dallas totality", "earth full disk EPIC"]
out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True); rows = []


def get(url):
    with urllib.request.urlopen(urllib.request.Request(urllib.parse.quote(url.replace("http://", "https://"), safe=":/~%?=&+"), headers={"User-Agent": "Biblr/lab"}), timeout=300) as r:
        return r.read()


def asset(nid):
    return [i["href"] for i in json.loads(get("https://images-api.nasa.gov/asset/" + urllib.parse.quote(nid)))["collection"]["items"]]


def keep(d, files, order, name):
    pick = next(f for s in order for f in files if f.endswith(s)); data = get(pick)
    (out / name).write_bytes(data)
    rows.append({"arquivo": name, "id": d["nasa_id"], "titulo": d.get("title"), "centro": d.get("center"), "credito": d.get("photographer") or d.get("secondary_creator"),
                 "data": d.get("date_created", "")[:10], "url": pick, "sha256": hashlib.sha256(data).hexdigest(), "desc": re.sub(r"\s+", " ", d.get("description", ""))[:900]})
    print(name, len(data) >> 20, d.get("title"), flush=True)


for name, nid in VIDEOS.items():
    try:
        d = json.loads(get("https://images-api.nasa.gov/search?nasa_id=" + urllib.parse.quote(nid)))["collection"]["items"][0]["data"][0]
        keep(d, asset(nid), ("~large.mp4", "~medium.mp4", "~orig.mp4", "~mobile.mp4"), f"{name}.mp4")
    except Exception as e: print(nid, "ERRO", repr(e)[:100])
seen = set()
for q in PHOTOS:
    try:
        for item in json.loads(get("https://images-api.nasa.gov/search?media_type=image&page_size=8&q=" + urllib.parse.quote(q)))["collection"]["items"][:6]:
            d = item["data"][0]
            if d["nasa_id"] in seen: continue
            seen.add(d["nasa_id"]); keep(d, asset(d["nasa_id"]), ("~large.jpg", "~orig.jpg", "~medium.jpg"), f"p{len(seen):02d}.jpg")
    except Exception as e: print(q, "ERRO", repr(e)[:100])
(out / "nasa.json").write_text(json.dumps(rows, ensure_ascii=False, indent=1), encoding="utf-8")
