"""Laboratório: baixa cenas do Mixkit só quando a própria página diz que o uso comercial é livre. Guarda a prova."""
import hashlib, json, re, subprocess, sys, time, urllib.request
from datetime import datetime, timezone
from pathlib import Path

PAGES = """moon-in-the-dark-sky-9603 full-moon-with-a-soft-haze-4433 full-moon-4305 clouds-passing-over-the-moon-3147 moon-close-up-shot-4081
red-or-blood-moon-time-lapse-4080 moon-in-the-sky-at-the-evening-1938 close-up-of-a-bright-full-moon-at-night-47239 cloudy-moon-during-an-eclipse-48016
turquoise-ocean-background-with-foaming-waves-2091 sea-waves-breaking-on-the-rocks-front-view-9294 waves-reaching-the-shore-1925 waves-crash-on-a-shore-with-boulders-1088
waves-coming-to-the-beach-5016 waves-crashing-ocean-background-7271 wave-of-the-sea-breaking-on-the-shore-9355 sea-waves-in-a-little-bay-1954 sunrise-on-the-ocean-1086
bright-orange-sunset-on-beach-2168 aerial-view-of-sea-waves-crash-at-a-rock-51506 ocean-waters-breaking-on-rocks-20594 stunning-sunset-seen-from-the-sea-4119""".split()
out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)


def get(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 Biblr/lab"}), timeout=60) as r:
        return r.read()


rows = []
for slug in PAGES:
    page = f"https://mixkit.co/free-stock-video/{slug}/"; vid = slug.rsplit("-", 1)[1]
    try:
        html = get(page).decode("utf-8", "replace"); time.sleep(2)
        text = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", html))
        free = "Stock Video Free License" in text and "Restricted License" not in text and "personal use only" not in text.lower()
        proof = next((text[max(0, m.start() - 160):m.end() + 160] for m in re.finditer("Stock Video Free License|Restricted License", text)), "")
        row = {"id": vid, "pagina": page, "livre": free, "prova": proof, "visto_em": datetime.now(timezone.utc).isoformat(timespec="seconds")}
        if free:
            for size in ("1080", "720"):
                try:
                    data = get(f"https://assets.mixkit.co/videos/{vid}/{vid}-{size}.mp4"); break
                except Exception: data = b""
            if data:
                f = out / f"m{vid}.mp4"; f.write_bytes(data)
                row |= {"arquivo": f.name, "tamanho": size, "sha256": hashlib.sha256(data).hexdigest()}
        rows.append(row); print(vid, free, row.get("tamanho"), flush=True)
    except Exception as e:
        print(slug, "ERRO", str(e)[:80], flush=True)
(out / "mixkit.json").write_text(json.dumps(rows, ensure_ascii=False, indent=1), encoding="utf-8")
