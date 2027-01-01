"""Teste de roteiro com o modelo grátis do motor: três versões, uma rodada, sem correção.

Uso: python scripts/teste_roteiro.py docs/mvp7/provas/coruja-para-o-gemma.json PASTA
O modelo escreve; o código só confere e recusa. Nenhuma fala é mudada, nem por gente nem por programa.
"""
from __future__ import annotations

import difflib
import hashlib
import json
import re
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from vbp.llm import _post_json, extract_json  # noqa: E402
from vbp.motor import texto  # noqa: E402

CENAS, PALAVRAS, ESPECIES = (7, 9), (80, 160), 3
PASSOS = ("problema", "duvida", "pista", "virada", "fecho")
COMECOS = ("algo que a pessoa sente no próprio corpo", "uma situação chata do dia a dia", "um susto ou uma cena estranha que a pessoa vive")


def pedido(material: dict, comeco: str) -> str:
    clips = "\n".join(f"{f['id']}. [{f['especie']}] {f['aparece']}" for f in material["filmagens"])
    facts = "\n".join(f"{f['id']}. {f['fato']}" for f in material["fatos"])
    last = material["fato_da_resposta"]
    return f"""Você é roteirista de vídeos curtos de curiosidade, em português do Brasil, para adolescentes e adultos.
Escreva a narração de um vídeo de cerca de 1 minuto que responde: "{material['pergunta']}"

FILMAGENS QUE EXISTEM (número, espécie e o que aparece):
{clips}

FATOS CONFERIDOS (os únicos que você pode afirmar sobre corujas):
{facts}

MOLDE, nesta ordem:
- problema: 1 cena. Um problema que a pessoa que assiste sente ou já viveu. Nesta versão, comece por {comeco}.
- duvida: 1 cena. A pergunta do vídeo nasce desse problema.
- pista: de 3 a 5 cenas. Cada pista acrescenta uma coisa nova e deixa vontade de ver a próxima. Não entregue a resposta.
- virada: 1 cena, perto do fim. A resposta aparece aqui e surpreende.
- fecho: 1 cena. Volta ao problema do começo.

REGRAS (quem quebrar uma delas é recusado):
1. De {CENAS[0]} a {CENAS[1]} cenas. De 10 a 20 palavras em cada fala.
2. Cada cena usa uma filmagem da lista, pelo número. Nunca repita filmagem.
3. Use no máximo {ESPECIES} espécies no vídeo inteiro.
4. A fala precisa combinar com o que aparece na filmagem escolhida.
5. Sobre corujas, afirme só o que está nos fatos. Não fale de caça, ossos, sangue, ouvido, visão no escuro nem evolução. Nenhum número além dos que estão nos fatos.
6. Use os três fatos. O fato {last} é a resposta: só pode aparecer na virada ou no fecho.
7. Uma história só, contada por uma pessoa: cada fala continua a anterior. Não repita frase nem ideia. Não descreva a filmagem como uma lista.
8. Frases faladas, simples e curtas. Sem "você sabia", sem "incrível", sem emoji.

Responda só JSON:
{{"titulo": "...", "cenas": [{{"passo": "problema", "fala": "...", "filmagem": número, "fatos": [números dos fatos usados nesta fala, ou lista vazia]}}]}}"""


def conferir(data: object, material: dict) -> list[str]:
    """Motivos de recusa. Lista vazia é roteiro aceito pelo código, o que não quer dizer roteiro bom."""
    parts = data.get("cenas") if isinstance(data, dict) else None
    if not isinstance(parts, list) or not parts or not all(isinstance(p, dict) and str(p.get("fala", "")).strip() for p in parts):
        return ["resposta fora do formato"]
    clips, ids = {f["id"]: f for f in material["filmagens"]}, {f["id"] for f in material["fatos"]}
    out, used, lines = [], [p.get("filmagem") for p in parts], [texto.fold(str(p["fala"])) for p in parts]
    if not CENAS[0] <= len(parts) <= CENAS[1]:
        out.append(f"tem {len(parts)} cenas; o pedido é de {CENAS[0]} a {CENAS[1]}")
    total = sum(len(str(p["fala"]).split()) for p in parts)
    if not PALAVRAS[0] <= total <= PALAVRAS[1]:
        out.append(f"tem {total} palavras; o limite é de {PALAVRAS[0]} a {PALAVRAS[1]}")
    out += [f"cena {n}: filmagem {u} não existe" for n, u in enumerate(used, 1) if not isinstance(u, int) or u not in clips]
    out += [f"cena {n}: filmagem {u} repetida" for n, u in enumerate(used, 1) if u in used[:n - 1]]
    species = sorted({clips[u]["especie"] for u in used if isinstance(u, int) and u in clips})
    if len(species) > ESPECIES:
        out.append(f"mistura {len(species)} espécies; o limite é {ESPECIES}")
    for b in range(len(lines)):
        for a in range(b):
            if difflib.SequenceMatcher(None, lines[a], lines[b]).ratio() > .8:
                out.append(f"cena {b + 1}: repete a fala da cena {a + 1}")
    steps = [texto.fold(str(p.get("passo", ""))) for p in parts]
    order = [PASSOS.index(s) if s in PASSOS else -1 for s in steps]
    if -1 in order or order != sorted(order) or any(steps.count(s) != 1 for s in ("problema", "duvida", "virada")) or "pista" not in steps:
        out.append("fora do molde: " + ", ".join(steps))
    told = [p.get("fatos") if isinstance(p.get("fatos"), list) else [] for p in parts]
    out += [f"cena {n}: fato {f} não está na lista" for n, row in enumerate(told, 1) for f in row if f not in ids]
    if missing := ids - {f for row in told for f in row if isinstance(f, int)}:
        out.append(f"não usou os fatos {sorted(missing)}")
    answer = material["fato_da_resposta"]
    out += [f"cena {n}: entrega a resposta antes da virada" for n, (row, s, line) in enumerate(zip(told, steps, lines), 1) if (answer in row or re.search(material["sinal_da_resposta"], line)) and s not in ("problema", "virada", "fecho")]
    proof = set().union(*(texto.numbers(f["fato"]) for f in material["fatos"])) | {2}   # "dobro"
    for n, (part, line) in enumerate(zip(parts, lines), 1):
        if extra := texto.numbers(str(part["fala"])) - proof:
            out.append(f"cena {n}: número fora dos fatos {sorted(extra)}")
        out += [f"cena {n}: fala de '{w}', que não está nos fatos" for w in material["fora_dos_fatos"] if f" {w}" in f" {line}" and steps[n - 1] != "problema"]   # no problema, quem fala é da pessoa
    return out


def perguntar(prompt: str, seed: int) -> str:
    """Uma chamada por versão. Resposta quebrada conta como recusada; não há segunda chance."""
    body = {"model": texto.MODEL, "temperature": .8, "seed": seed, "reasoning_effort": "none", "max_tokens": 1800,
            "response_format": {"type": "json_object"}, "messages": [{"role": "user", "content": prompt}]}
    reply = _post_json(texto.OLLAMA + "/chat/completions", body, {}, timeout=2400)
    print("tokens", reply.get("usage"), flush=True)
    return str(reply["choices"][0]["message"]["content"])


def pagina(rows: list[dict], material: dict) -> str:
    clips = {f["id"]: f for f in material["filmagens"]}
    bad = sum(bool(r["recusas"]) for r in rows)
    out = [f"# Teste de roteiro: {material['pergunta']}", "", f"Modelo: {texto.MODEL}. Três versões, uma rodada, nenhuma fala corrigida. **Recusadas pelo código: {bad} de {len(rows)}.**"]
    for r in rows:
        out += ["", f"## Versão {r['versao']}: {'RECUSADA' if r['recusas'] else 'aceita pelo código'}", ""]
        out += [f"- Recusa: {w}" for w in r["recusas"]]
        parts = r["roteiro"].get("cenas") if isinstance(r["roteiro"], dict) else None
        if not isinstance(parts, list):
            out += ["", "```", r["bruto"][:3000], "```"]
            continue
        out += ["", f"Título: {r['roteiro'].get('titulo')}", "", "| Nº | Passo | Fala | Filmagem | O que aparece |", "| --- | --- | --- | --- | --- |"]
        for n, p in enumerate((p for p in parts if isinstance(p, dict)), 1):
            clip = clips.get(p.get("filmagem")) if isinstance(p.get("filmagem"), int) else None
            out.append(f"| {n} | {p.get('passo')} | {p.get('fala')} | " + (f"[{clip['id']}, {clip['especie']}]({clip['pagina']}) | {clip['aparece']} |" if clip else f"{p.get('filmagem')} | não existe |"))
    return "\n".join(out) + "\n"


def main() -> int:
    material, folder, rows = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8")), Path(sys.argv[2]), []
    folder.mkdir(parents=True, exist_ok=True)
    for n, start in enumerate(COMECOS, 1):
        prompt, began = pedido(material, start), time.time()
        raw, data = "", None
        try:
            raw = perguntar(prompt, n)
            data = extract_json(raw)
        except Exception as exc:  # noqa: BLE001 - falha também é resultado deste teste
            print("versão", n, "falhou:", str(exc)[:300], flush=True)
        rows.append({"versao": n, "comeco": start, "segundos": round(time.time() - began), "pedido_sha256": hashlib.sha256(prompt.encode()).hexdigest(), "recusas": conferir(data, material), "roteiro": data, "bruto": raw})
    (folder / "roteiros.json").write_text(json.dumps({"modelo": texto.MODEL, "versoes": rows}, ensure_ascii=False, indent=1), encoding="utf-8")
    (folder / "roteiros.md").write_text(pagina(rows, material), encoding="utf-8")
    print("===JSON\n" + (folder / "roteiros.json").read_text(encoding="utf-8") + "\n===FIM", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
