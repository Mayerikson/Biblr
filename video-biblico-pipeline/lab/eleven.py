"""Teste único, autorizado pelo Founder em 30/12/2026: vozes brasileiras do catálogo, só com o saldo existente. Não clona ninguém e não publica."""
import json, os, sys, urllib.request, urllib.error, urllib.parse
from pathlib import Path
KEY, BASE, OUT = os.environ["ELEVENLABS_API_KEY"].strip(), "https://api.elevenlabs.io", Path("saida"); OUT.mkdir(exist_ok=True)
def call(path, body=None):
    r = urllib.request.Request(BASE + path, data=json.dumps(body).encode() if body else None, headers={"xi-api-key": KEY, "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(r, timeout=180) as x: return x.status, x.read()
    except urllib.error.HTTPError as e: return e.code, e.read()[:600]
info = {}
s, b = call("/v1/user/subscription"); info["assinatura"] = {"http": s, "dados": json.loads(b) if s == 200 else b.decode(errors="replace")}
s, b = call("/v2/voices?page_size=100"); info["minhas"] = {"http": s, "dados": [{k: v.get(k) for k in ("voice_id", "name", "category", "labels", "verified_languages", "description")} for v in json.loads(b)["voices"]] if s == 200 else b.decode(errors="replace")}
cat = []
for q in ({"category": "characters"}, {"use_cases": "characters_animation"}, {"use_cases": "social_media"}, {"use_cases": "entertainment_tv"}, {}):
    s, b = call("/v1/shared-voices?" + urllib.parse.urlencode({"language": "pt", "page_size": 60, "sort": "usage_character_count_1y", **q}))
    if s == 200: cat += json.loads(b)["voices"]
    else: info.setdefault("catalogo_erro", []).append([s, b.decode(errors="replace")])
seen = {}
for v in cat: seen.setdefault(v["voice_id"], {k: v.get(k) for k in ("voice_id", "public_owner_id", "name", "accent", "gender", "age", "descriptive", "use_case", "category", "description", "free_users_allowed", "language", "locale", "usage_character_count_1y", "rate", "preview_url")})
info["catalogo"] = list(seen.values())
s, b = call("/v1/models"); info["modelos"] = [m["model_id"] for m in json.loads(b)] if s == 200 else [s, b.decode(errors="replace")]
plan = json.loads(Path(__file__).with_name("plano.json").read_text())
sub = info["assinatura"]["dados"]
left = sub["character_limit"] - sub["character_count"] if isinstance(sub, dict) and "character_limit" in sub else None
info["feito"] = []
for i, p in enumerate(plan):
    n = len(p["text"])
    if left is None or left < n + 50: info["feito"].append([p["nome"], "sem saldo confirmado"]); continue
    s, b = call(f"/v1/text-to-speech/{p['voice_id']}?output_format=mp3_44100_128", {"text": p["text"], "model_id": p["model"], "language_code": "pt", "voice_settings": p.get("settings", {"stability": .4, "similarity_boost": .8})})
    if s == 200: (OUT / f"{p['nome']}.mp3").write_bytes(b); left -= n
    info["feito"].append([p["nome"], s, "" if s == 200 else b.decode(errors="replace")])
(OUT / "info.json").write_text(json.dumps(info, ensure_ascii=False, indent=1)); print("ok", len(info["catalogo"]), "vozes no catalogo")
