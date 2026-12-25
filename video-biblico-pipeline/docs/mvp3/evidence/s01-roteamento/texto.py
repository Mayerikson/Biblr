"""Sessão 01: qualifica roteiro e plano de cenas com casos fixos. Evidência, não é código do motor.

    python texto.py --regras                       # opção só com código, offline
    python texto.py --modelo gemma4:e4b --saida r.json   # Ollama local, R$ 0
    python texto.py --reconferir texto-*.json      # regra v2 sobre as respostas gravadas
Reutiliza vbp.llm, vbp.budget, vbp.state e vbp.obs. Duas tentativas por tarefa, como o motor.
"""
import argparse
import json
import re
import sys
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[3]))
from vbp.budget import Budget, BudgetExceeded  # noqa: E402
from vbp.llm import LLMClient, LLMError, OpenAICompat  # noqa: E402
from vbp.obs import Observer  # noqa: E402
from vbp.state import State  # noqa: E402

DADOS = json.loads((HERE / "casos.json").read_text(encoding="utf-8"))
LUGARES = DADOS["lugares"]
CAMERAS = ("aproximar", "afastar", "deslizar", "seguir_rota")
ELEMENTOS = ("rota", "exercito", "povo", "personagem", "navio", "vento", "ondas", "mar_abre", "mar_fecha", "peixe", "altar", "luz")
PALAVRAS = (85, 125)  # cabe em 60 s a 125-140 palavras por minuto

ROTEIRO = """Você escreve a narração de um vídeo bíblico curto, em português do Brasil, para voz grave e solene.
Tema: {tema} ({referencia}).
Fatos obrigatórios, nesta ordem:
{fatos}
Regras:
- Conte todos os fatos, na ordem. Não acrescente acontecimento, fala, nome, número ou lugar que não esteja nos fatos.
- Total entre {minimo} e {maximo} palavras. Frases curtas, de no máximo 16 palavras, no presente.
- Pode haver frases de ligação, sem fato novo. Sem aspas, sem pergunta ao público, sem conselho.
Responda SOMENTE com JSON: {{"frases": [{{"fato": "F1", "texto": "..."}}, {{"fato": "ligacao", "texto": "..."}}]}}
"""
CENAS = """Você dirige um vídeo em estilo de mapa bíblico antigo animado, com figuras de papel recortado.
Narração numerada:
{frases}
Divida em 5 a 7 cenas, na ordem. Cada frase entra em exatamente uma cena.
Use SOMENTE estes valores:
- camera: {cameras}
- lugares: {lugares}
- elementos: {elementos}
Regras: cite em "lugares" todo lugar que a frase nomeia; use pelo menos um elemento por cena; use ao menos três câmeras diferentes no vídeo; os elementos mostram a ação da frase.
Responda SOMENTE com JSON: {{"cenas": [{{"frases": [1], "camera": "...", "lugares": ["..."], "elementos": ["..."]}}]}}
"""


def palavras(texto):
    return re.findall(r"[A-Za-zÀ-ÿ0-9]+", texto)


def tem(radical, texto):
    """Radical no começo de palavra; com "=" na frente, palavra inteira."""
    inteiro = radical.startswith("=")
    return re.search(r"(?<![a-zà-ÿ0-9])" + re.escape(radical.lstrip("=")) + (r"(?![a-zà-ÿ0-9])" if inteiro else ""), texto.lower()) is not None


def conferir_roteiro(dados, caso, v2=False):
    """v1: regra usada na execução. v2: sem mínimo de palavras e aceita o fato completado na frase de ligação seguinte."""
    erros, frases = [], dados.get("frases") if isinstance(dados, dict) else None
    if not isinstance(frases, list) or not frases or any(not isinstance(f, dict) or not isinstance(f.get("texto"), str) for f in frases):
        return ["formato inválido"]
    ordem = [f.get("fato") for f in frases if f.get("fato") != "ligacao"]
    vistos = list(dict.fromkeys(ordem))
    esperado = [f["id"] for f in caso["fatos"]]
    if vistos != esperado:
        erros.append(f"fatos fora da lista ou da ordem: {vistos}")
    for fato in caso["fatos"]:
        trecho, atual = "", None
        for f in frases:
            atual = f.get("fato") if f.get("fato") != "ligacao" else (atual if v2 else None)
            trecho += " " + f["texto"] if atual == fato["id"] else ""
        if any(not any(tem(r, trecho) for r in grupo) for grupo in fato["chaves"]):
            erros.append(f"{fato['id']} não foi contado: {fato['texto']}")
    total = sum(len(palavras(f["texto"])) for f in frases)
    if not (0 if v2 else PALAVRAS[0]) <= total <= PALAVRAS[1]:
        erros.append(f"{total} palavras; o total deve ficar entre {PALAVRAS[0]} e {PALAVRAS[1]}")
    longas = [f["texto"] for f in frases if len(palavras(f["texto"])) > 16]
    if longas:
        erros.append(f"{len(longas)} frase(s) com mais de 16 palavras")
    base = " ".join([caso["tema"], *(f["texto"] for f in caso["fatos"])]).lower()
    permitido = set(palavras(base)) | {"deus", "senhor", "israel"}
    for f in frases:
        for trecho in re.split(r"[.!?…:]\s*", f["texto"]):
            novos = [p for p in palavras(trecho)[1:] if (p[0].isupper() or p[0].isdigit()) and p.lower() not in permitido]
            if novos:
                erros.append(f"nome ou número fora dos fatos: {', '.join(novos)}")
        if re.search(r"[\"“”?]", f["texto"]):
            erros.append("aspas ou pergunta")
    return erros


def conferir_cenas(dados, caso):
    cenas = dados.get("cenas") if isinstance(dados, dict) else None
    if not isinstance(cenas, list) or not cenas or any(not isinstance(c, dict) or not all(isinstance(c.get(k), list) for k in ("frases", "lugares", "elementos")) for c in cenas):
        return ["formato inválido"]
    erros = []
    if [n for c in cenas for n in c["frases"]] != list(range(1, len(caso["narracao"]) + 1)):
        erros.append("cada frase deve aparecer uma vez, na ordem")
    if not 5 <= len(cenas) <= 7:
        erros.append(f"{len(cenas)} cenas; use de 5 a 7")
    for i, c in enumerate(cenas, 1):
        fora = ([c.get("camera")] if c.get("camera") not in CAMERAS else []) + [x for x in c["lugares"] if x not in LUGARES] + [x for x in c["elementos"] if x not in ELEMENTOS]
        if fora:
            erros.append(f"cena {i}: valor fora da lista: {fora}")
        if not c["elementos"]:
            erros.append(f"cena {i}: sem elemento em movimento")
        falta = [caso["lugares_por_frase"].get(str(n)) for n in c["frases"]]
        falta = [x for x in falta if x and x not in c["lugares"]]
        if falta:
            erros.append(f"cena {i}: falta o lugar {falta}")
    if len({c.get("camera") for c in cenas}) < 3:
        erros.append("menos de três câmeras diferentes")
    return erros


REGRAS = (("mar_abre", r"se abre|se divid"), ("mar_fecha", r"voltam|cobrem"), ("vento", r"vento|tempestade"), ("navio", r"navio|marinheir|carga"),
          ("peixe", r"peixe"), ("altar", r"altar"), ("exercito", r"exército"), ("povo", r"povo|israel|família"), ("ondas", r"\bmar\b|águas"),
          ("rota", r"foge|parte|segue|deixa|atravessa|manda|entra|\bir\b"), ("luz", r"deus|senhor"), ("personagem", r"moisés|jonas|abrão|tera"))


def cenas_por_regra(caso):
    """Opção só com código: uma cena por frase, lugar por nome, elemento por palavra, câmera em rodízio."""
    cenas = []
    for n, frase in enumerate(caso["narracao"], 1):
        baixo = frase.lower()
        lugares = [k for k, nomes in LUGARES.items() if any(tem("=" + x, baixo) for x in nomes)]
        elementos = [e for e, r in REGRAS if re.search(r, baixo)][:3] or ["luz"]
        camera = "seguir_rota" if "rota" in elementos and lugares else CAMERAS[(n - 1) % 3]
        cenas.append({"frases": [n], "camera": camera, "lugares": lugares, "elementos": elementos})
    return {"cenas": cenas}


TAREFAS = {
    "roteiro": (lambda c: ROTEIRO.format(tema=c["tema"], referencia=c["referencia"], minimo=PALAVRAS[0], maximo=PALAVRAS[1],
                                         fatos="\n".join(f"{f['id']}. {f['texto']}" for f in c["fatos"])), conferir_roteiro),
    "cenas": (lambda c: CENAS.format(frases="\n".join(f"{i}. {t}" for i, t in enumerate(c["narracao"], 1)), cameras=", ".join(CAMERAS),
                                     lugares=", ".join(LUGARES), elementos=", ".join(ELEMENTOS)), conferir_cenas),
}


def rodar(modelo, url):
    pasta = Path(tempfile.mkdtemp())
    limite = Budget(max_llm_calls=12, max_tokens_est=60_000, max_cost_brl=0.0, max_retries_per_stage=0, max_seconds=2400)
    estado = State(pasta / "e.sqlite3")
    cliente = LLMClient([OpenAICompat("local", url, modelo, timeout=900, reasoning="none")], estado, Observer(pasta / "runs"), limite, allow_fallback=False)
    linhas = []
    for tarefa, (montar, conferir) in TAREFAS.items():
        for caso in DADOS["casos"]:
            pedido, tentativas = montar(caso), []
            for n in (1, 2):
                inicio = time.monotonic()
                try:
                    dados, _ = cliente.json(pedido, temperature=0.3, stage=f"{tarefa}-{n}", episode=caso["id"], use_cache=False, store_response=False)
                    erros = conferir(dados, caso)
                except BudgetExceeded as exc:
                    tentativas.append({"erro": str(exc)})
                    break
                except LLMError as exc:
                    dados, erros = None, [f"sem resposta útil: {exc}"]
                    cliente.broken.clear()
                tentativas.append({"segundos": round(time.monotonic() - inicio, 1), "erros": erros, "saida": dados})
                if not erros:
                    break
                pedido = montar(caso) + "\nA resposta anterior foi recusada. Corrija:\n- " + "\n- ".join(erros) + "\n"
            linhas.append({"tarefa": tarefa, "caso": caso["id"], "passou": tentativas[-1].get("erros") == [], "tentativas": tentativas})
            print(tarefa, caso["id"], [t.get("erros", t.get("erro")) for t in tentativas], flush=True)
    return {"casos": DADOS["versao"], "modelo": modelo, "orcamento": limite.report(), "linhas": linhas}


def reconferir(caminho):
    """Aplica a regra v2 aos roteiros já gravados, sem chamar modelo. É análise posterior, sobre os mesmos casos."""
    casos = {c["id"]: c for c in DADOS["casos"]}
    dados = json.loads(caminho.read_text(encoding="utf-8"))
    return [{"modelo": dados["modelo"], "caso": x["caso"],
             "v1": [t["erros"] for t in x["tentativas"]],
             "v2": [conferir_roteiro(t["saida"], casos[x["caso"]], v2=True) for t in x["tentativas"]]}
            for x in dados["linhas"] if x["tarefa"] == "roteiro"]


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--regras", action="store_true")
    p.add_argument("--reconferir", type=Path, nargs="+", metavar="ARQUIVO")
    p.add_argument("--modelo")
    p.add_argument("--url", default="http://127.0.0.1:11434/v1")
    p.add_argument("--saida", type=Path)
    a = p.parse_args()
    if a.reconferir:
        r = [x for f in a.reconferir for x in reconferir(f)]
    elif a.regras:
        r = {"casos": DADOS["versao"], "modelo": "codigo", "linhas": []}
        for c in DADOS["casos"]:
            d = cenas_por_regra(c)
            r["linhas"].append({"tarefa": "cenas", "caso": c["id"], "passou": not conferir_cenas(d, c), "tentativas": [{"erros": conferir_cenas(d, c), "saida": d}]})
    else:
        r = rodar(a.modelo, a.url)
    texto = json.dumps(r, ensure_ascii=False, indent=1)
    if a.saida:
        a.saida.write_text(texto + "\n", encoding="utf-8")
    else:
        print(texto)
