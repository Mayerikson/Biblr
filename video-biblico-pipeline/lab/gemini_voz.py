"""Teste autorizado pelo Founder em 30/12/2026: voz brasileira de personagem original no nível gratuito. Não clona ninguém e não publica."""
import base64, json, os, time, urllib.request, urllib.error, urllib.parse
from pathlib import Path
KEY, BASE, OUT = os.environ["GEMINI_API_KEY"].strip(), "https://generativelanguage.googleapis.com/v1beta/", Path("saida"); OUT.mkdir(exist_ok=True)
def call(path, body=None):
    r = urllib.request.Request(BASE + path, data=json.dumps(body).encode() if body else None, headers={"x-goog-api-key": KEY, "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(r, timeout=240) as x: return x.status, json.loads(x.read())
    except urllib.error.HTTPError as e: return e.code, e.read()[:1500].decode(errors="replace")
P = json.loads(Path(__file__).with_name("plano.json").read_text()); info = {"feito": []}
if P.get("listar"):
    for q in P["listar"]:
        s, d = call("voices?" + urllib.parse.urlencode(q)); info.setdefault("listas", []).append([q, s, [{k: v for k, v in x.items() if k != "sample_audio"} for x in d.get("voices", [])] if s == 200 else d])
ids = {}
for v in P.get("criar", []):
    s, d = call("voices", {"store": True, "voice": {"model": "gemini-3.8-flash-tts", "type": "prompted", "display_name": v["nome"], "gender": v["genero"], "language_code": "pt-BR", "prompted": {"input": v["descricao"]}}})
    if s == 200:
        ids[v["nome"]] = d["id"]; a = d.get("sample_audio") or {}
        if a.get("data"): (OUT / f"amostra-{v['nome']}.wav").write_bytes(base64.b64decode(a["data"]))
    info["feito"].append(["criar", v["nome"], s, d["id"] if s == 200 else d])
for g in P.get("falar", []):
    voz = ids.get(g["voz"], g["voz"])
    if g["voz"].startswith("@") : 
        info["feito"].append([g["nome"], "voz não criada"]); continue
    s, d = call(f"models/{g.get('modelo', 'gemini-3.8-flash-tts')}:generateContent", {"contents": [{"role": "user", "parts": [{"text": g["texto"], "speech_metadata": {"style": g["estilo"]}}]}],
        "generationConfig": {"responseModalities": ["AUDIO"], "speechConfig": {"voiceConfig": {"voice": voz}}}})
    ok = False
    if s == 200:
        try: (OUT / f"{g['nome']}.wav").write_bytes(base64.b64decode(d["candidates"][0]["content"]["parts"][0]["inlineData"]["data"])); ok = True
        except (KeyError, IndexError): pass
    info["feito"].append([g["nome"], s, "ok" if ok else str(d)[:900]]); time.sleep(21)
(OUT / "info.json").write_text(json.dumps(info, ensure_ascii=False, indent=1)); print([x[:3] if x[-1] == "ok" else x[:2] for x in info["feito"]])
