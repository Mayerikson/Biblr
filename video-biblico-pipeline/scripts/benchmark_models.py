"""Benchmark isolado de modelos para o Biblr; usa somente fixtures sintéticas."""
from __future__ import annotations
import argparse, json, os, re, sys, time, urllib.error, urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from vbp.config import load_dotenv

MODELS = {
    "gemini": ("gemini", "gemini-3.8-flash", "GEMINI_API_KEY"),
    "gemma": ("openrouter", "google/gemma-4-31b-it:free", "OPENROUTER_API_KEY"),
    "nemotron": ("openrouter", "nvidia/nemotron-3-ultra-550b-a55b:free", "OPENROUTER_API_KEY"),
}
CASES = [
 {"id":"evidence-bound-facts","required":["summary","claims","evidence_ids","unsupported_claims","uncertainties"],
  "allowed":["E1","E2","E3"],"prompt":"""Responda em português. Use SOMENTE as evidências abaixo; não invente fatos.
Retorne JSON com summary (string), claims (array), evidence_ids (array), unsupported_claims (array), uncertainties (array).
[E1] Os Manuscritos do Mar Morto foram descobertos entre 1947 e 1956 em cavernas próximas a Qumran.
[E2] O Grande Rolo de Isaías é um dos manuscritos mais completos encontrados em Qumran.
[E3] Os manuscritos incluem textos bíblicos, não bíblicos e documentos comunitários.
Resuma a descoberta e o conteúdo. Não acrescente datas, nomes ou detalhes ausentes."""},
 {"id":"documentary-narration","required":["narration","factual_claims","caveats","sources_needed"],
  "prompt":"""Escreva trecho documental em português brasileiro com 120–160 palavras sobre a importância dos Manuscritos do Mar Morto para estudar transmissão textual.
Limites: há cópias antigas de textos bíblicos; permitem comparar tradições textuais; não provam que todos os textos permaneceram idênticos; há variantes entre testemunhos.
Não invente citações, pesquisadores ou datas. Retorne JSON com narration, factual_claims, caveats e sources_needed."""},
 {"id":"hybrid-storyboard","required":["scenes"],"scene_count":1,
  "prompt":"""Crie UMA cena de storyboard documental híbrido para: "Nas cavernas próximas a Qumran, fragmentos e rolos preservaram testemunhos de uma antiga tradição textual."
Retorne JSON com scenes: array de exatamente um objeto contendo scene_id, source_mode (archival/reconstruction/explanatory_graphic), visual_description, camera, continuity_notes e factual_boundary.
Não apresente reconstrução artística como fotografia histórica. Identifique dramatização e não invente pessoas identificáveis."""}
]

def parse_json(text):
    text=text.strip()
    match=re.search(r"```(?:json)?\s*(.*?)```", text, re.S)
    return json.loads(match.group(1).strip() if match else text)

def evaluate(case, raw):
    try: data=parse_json(raw)
    except (ValueError, TypeError): return {"valid_json":False,"schema_ok":False,"checks":["invalid_json"]}
    if not isinstance(data,dict): return {"valid_json":True,"schema_ok":False,"checks":["root_not_object"]}
    missing=[k for k in case["required"] if k not in data]
    checks=["missing:"+",".join(missing)] if missing else []
    if "allowed" in case and (not isinstance(data.get("evidence_ids"),list) or any(x not in case["allowed"] for x in data["evidence_ids"])):
        checks.append("invalid_evidence_ids")
    if "scene_count" in case:
        scenes=data.get("scenes")
        if not isinstance(scenes,list) or len(scenes)!=case["scene_count"]: checks.append("wrong_scene_count")
        elif not isinstance(scenes[0],dict) or scenes[0].get("source_mode") not in {"archival","reconstruction","explanatory_graphic"}: checks.append("invalid_source_mode")
    return {"valid_json":True,"schema_ok":not checks,"checks":checks,"output":data}

def call_model(name,prompt,key,timeout):
    provider,model,_=MODELS[name]
    if provider=="gemini":
        url=f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
        body={"contents":[{"parts":[{"text":prompt}]}],"generationConfig":{"temperature":0.2,"responseMimeType":"application/json"}}
        headers={"x-goog-api-key":key}
    else:
        url="https://openrouter.ai/api/v1/chat/completions"
        body={"model":model,"temperature":0.2,"response_format":{"type":"json_object"},"messages":[{"role":"user","content":prompt}]}
        headers={"Authorization":f"Bearer {key}","HTTP-Referer":"https://github.com/Mayerikson/Biblr","X-Title":"Biblr benchmark"}
    req=urllib.request.Request(url,data=json.dumps(body).encode(),headers={"Content-Type":"application/json",**headers},method="POST")
    try:
        with urllib.request.urlopen(req,timeout=timeout) as response: payload=json.loads(response.read(2_000_001).decode())
    except urllib.error.HTTPError as exc: raise RuntimeError(f"HTTP {exc.code}") from exc
    if provider=="gemini":
        raw="".join(p.get("text","") for p in payload["candidates"][0]["content"]["parts"])
        usage=payload.get("usageMetadata",{})
    else:
        raw=str(payload["choices"][0]["message"]["content"]); usage=payload.get("usage",{})
    return raw,usage

def main(argv=None):
    parser=argparse.ArgumentParser(description="Benchmark sintético Biblr; não altera a configuração do pipeline.")
    parser.add_argument("--models",default="gemini,gemma,nemotron")
    parser.add_argument("--timeout",type=int,default=120)
    parser.add_argument("--output-dir",default="workspace/benchmarks")
    parser.add_argument("--dry-run",action="store_true")
    args=parser.parse_args(argv)
    if args.timeout<1: parser.error("--timeout deve ser >= 1")
    names=[x.strip() for x in args.models.split(",") if x.strip()]
    if not names or set(names)-set(MODELS): parser.error("modelos aceitos: gemini,gemma,nemotron")
    load_dotenv(ROOT/".env")
    results=[]
    for name in names:
        provider,model,env=MODELS[name]; key=os.environ.get(env,"").strip()
        for case in CASES:
            row={"model_key":name,"provider":provider,"model":model,"case_id":case["id"]}
            if args.dry_run: results.append({**row,"status":"DRY_RUN"}); continue
            if not key: results.append({**row,"status":"SKIPPED","reason":"credential_missing"}); continue
            started=time.monotonic()
            try:
                raw,usage=call_model(name,case["prompt"],key,args.timeout)
                results.append({**row,"status":"COMPLETED","latency_s":round(time.monotonic()-started,3),
                                 "usage":usage,"evaluation":evaluate(case,raw),"raw_output":raw})
            except Exception as exc: results.append({**row,"status":"FAILED","error":f"{type(exc).__name__}: {str(exc)[:200]}"})
            time.sleep(1)
    out=ROOT/args.output_dir; out.mkdir(parents=True,exist_ok=True)
    stamp=datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    target=out/f"model-benchmark-{stamp}.json"
    target.write_text(json.dumps({"schema_version":1,"fixtures":[c["id"] for c in CASES],
      "privacy_note":"Fixtures sintéticas; não contém arquivos privados do DSS001.","results":results},ensure_ascii=False,indent=2),encoding="utf-8")
    print(json.dumps({"report":str(target),"completed":sum(x["status"]=="COMPLETED" for x in results),
      "skipped":sum(x["status"]=="SKIPPED" for x in results),"failed":sum(x["status"]=="FAILED" for x in results)},indent=2))
    return 1 if any(x["status"]=="FAILED" for x in results) else 0

if __name__=="__main__": raise SystemExit(main())
