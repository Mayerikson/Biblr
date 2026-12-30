"""Roteiro preso a uma lista de fatos: pedido ao modelo, conferência por código e conferência com a Bíblia.

Continua o conferidor da sessão 01 do MVP3 (docs/mvp3/evidence/s01-roteamento/texto.py). Lá, a frase de
"ligação" passava sem exame, um fato podia voltar depois e bastava uma das palavras do grupo. Aqui toda frase
pertence a um fato e toda palavra de conteúdo precisa vir da lista. O código não entende contradição:
"Abrão não parte" passaria. A leitura humana continua obrigatória.
"""
from __future__ import annotations

import json
import re
import unicodedata
from pathlib import Path
from urllib.parse import urlsplit

from .config import ROOT

FILE = "fatos.json"
SCHEMA = "biblr.story-facts.v1"
MAX_SENTENCE = 16

# Palavras que ligam a frase sem contar acontecimento. Tudo fora daqui e da lista de fatos é sinalizado.
GLUE = frozenset("""a o as os à às ao aos um uma uns umas de do da dos das em no na nos nas num numa por pelo pela pelos pelas
para pra com sem sob sobre até desde entre junto e ou mas nem que se quando onde como já ainda então depois antes agora enquanto
ali lá aqui aí logo também só não sim mais muito toda todo todas todos cada outro outra mesmo mesma próprio própria
ele ela eles elas lhe lhes o seu sua seus suas dele dela deles delas este esta esse essa isso isto aquele aquela aqueles aquelas
naquele naquela neste nesta nesse nessa daquele daquela deste desta dali daí é são será serão era eram foi foram ser está estão estava há tem têm
vai vão ir vem vêm faz fazem quem qual cujo cuja deve devem""".split())


def fold(text: str) -> str:
    text = unicodedata.normalize("NFD", text.lower())
    return "".join(ch for ch in text if unicodedata.category(ch) != "Mn")


def words(text: str) -> list[str]:
    return re.findall(r"[A-Za-zÀ-ÿ0-9]+", text)


def has(stem: str, text: str) -> bool:
    """Radical no começo de palavra; com "=" na frente, palavra inteira. Acento conta, como na sessão 01."""
    end = r"(?![a-zà-ÿ0-9])" if stem.startswith("=") else ""
    return re.search(r"(?<![a-zà-ÿ0-9])" + re.escape(stem.lstrip("=")) + end, text.lower()) is not None


def missing(groups: list[list[str]], text: str) -> list[str]:
    return [" ou ".join(s.lstrip("=") for s in group) for group in groups if not any(has(s, text) for s in group)]


def _akin(word: str, known: str) -> bool:
    short = min(len(word), len(known))
    same = next((i for i, (a, b) in enumerate(zip(word, known)) if a != b), short)
    return word == known or (short >= 4 and same >= max(4, min(5, short - 1)))


def load(path: Path) -> dict:
    """Lê e valida a lista. Lista defeituosa é erro, nunca conferência frouxa."""
    spec = json.loads(Path(path).read_text(encoding="utf-8"))
    facts = spec.get("fatos") if isinstance(spec, dict) else None
    if not isinstance(facts, list) or spec.get("schema") != SCHEMA or len(facts) < 3:
        raise ValueError(f"lista de fatos inválida: esperado {SCHEMA} com três fatos ou mais")

    def groups_ok(groups: object) -> bool:
        return isinstance(groups, list) and bool(groups) and all(
            isinstance(g, list) and g and all(isinstance(s, str) and s.strip("=") for s in g) for g in groups)
    for fact in facts:
        if not isinstance(fact, dict) or not all(isinstance(fact.get(k), str) and fact[k] for k in ("id", "texto")):
            raise ValueError("cada fato precisa de id e texto")
        if not groups_ok(fact.get("chaves")) or missing(fact["chaves"], fact["texto"]):
            raise ValueError(f"{fact['id']}: as chaves faltam ou não aparecem no próprio texto do fato")
    if len({f["id"] for f in facts}) != len(facts):
        raise ValueError("ids de fato repetidos")
    if spec.get("abertura") is not None and not groups_ok(spec["abertura"]):
        raise ValueError("abertura inválida")
    if type(spec.get("max_palavras")) is not int or spec["max_palavras"] < 1:
        raise ValueError("max_palavras deve ser um inteiro positivo")
    if not all(isinstance(spec.get(k), str) and spec[k].strip() for k in ("titulo", "texto_thumbnail", "descricao")):
        raise ValueError("titulo, texto_thumbnail e descricao são obrigatórios")
    for rule in spec.get("proibido", []):
        re.compile(rule["padrao"])
        if not rule.get("motivo") or rule.get("fato") not in {None, *(f["id"] for f in facts)}:
            raise ValueError("proibido: motivo ausente ou fato desconhecido")
    return spec


def build_prompt(spec: dict, feedback: str = "") -> str:
    from .script import render_template
    rules = [f"- {('Em ' + r['fato'] + ': ') if r.get('fato') else ''}{r['motivo']}" for r in spec.get("proibido", [])]
    return render_template((ROOT / "prompts" / "roteiro_fatos.md").read_text(encoding="utf-8"), {
        "TEMA": spec.get("tema", spec["titulo"]), "FATOS": "\n".join(f"{f['id']}. {f['texto']}" for f in spec["fatos"]),
        "MAX_PALAVRAS": spec["max_palavras"], "MAX_FRASE": MAX_SENTENCE, "ABERTURA": spec.get("abertura_pedido", "Comece pelo primeiro fato."),
        "PROIBIDO": "\n".join(rules) or "- Nada além das regras acima.",
        "FEEDBACK": f"\n=== A RESPOSTA ANTERIOR FOI RECUSADA. CORRIJA ===\n{feedback}\n" if feedback else "",
    })


def vocabulary(spec: dict) -> set[str]:
    known = " ".join([*(f["texto"] for f in spec["fatos"]), *spec.get("vocabulario", [])])
    return {fold(w) for w in words(known)}


def check(data: object, spec: dict) -> list[str]:
    """Erros do roteiro contra a lista. Vazio quer dizer: tudo contado, na ordem, sem palavra estranha."""
    lines = data.get("frases") if isinstance(data, dict) else None
    if not isinstance(lines, list) or not lines or any(
            not isinstance(x, dict) or not isinstance(x.get("texto"), str) or not isinstance(x.get("fato"), str)
            or not words(x["texto"]) for x in lines):
        return ["formato inválido: use frases com fato e texto"]
    errors, facts = [], spec["fatos"]
    runs = [x["fato"] for i, x in enumerate(lines) if i == 0 or lines[i - 1]["fato"] != x["fato"]]
    if runs != [f["id"] for f in facts]:
        errors.append(f"cada fato aparece uma vez, na ordem {', '.join(f['id'] for f in facts)}; veio {', '.join(runs)}")
    for i, fact in enumerate(facts):
        told = " ".join(x["texto"] for x in lines if x["fato"] == fact["id"])
        absent = missing(fact["chaves"], told)
        if absent:
            errors.append(f"{fact['id']} incompleto, falta: {'; '.join(absent)}. Fato: {fact['texto']}")
        for line in lines:  # o que pertence a um fato não pode ser revelado antes dele
            place = next((n for n, f in enumerate(facts) if f["id"] == line["fato"]), i)
            early = [s for s in fact.get("reserva", []) if place < i and has(s, line["texto"])]
            if early:
                errors.append(f"{fact['id']} revelado cedo demais, em {line['fato']}: {', '.join(early)}")
    first = re.split(r"(?<=[.!?…])\s+", lines[0]["texto"].strip())[0]
    if spec.get("abertura") and missing(spec["abertura"], first):
        errors.append(f"a primeira frase precisa trazer: {'; '.join(missing(spec['abertura'], first))}")
    full = " ".join(x["texto"].strip() for x in lines)
    if len(words(full)) > spec["max_palavras"]:
        errors.append(f"{len(words(full))} palavras; o máximo é {spec['max_palavras']}")
    long = [s for s in re.split(r"(?<=[.!?…])\s+", full) if len(words(s)) > MAX_SENTENCE]
    if long:
        errors.append(f"frase com mais de {MAX_SENTENCE} palavras: {' / '.join(long)}")
    if re.search(r"[\"“”«»?]", full):
        errors.append("sem aspas e sem pergunta")
    known = vocabulary(spec)
    for line in lines:
        strange = [w for w in words(line["texto"]) if w.lower() not in GLUE and not any(_akin(fold(w), k) for k in known)]
        if strange:
            errors.append(f"{line['fato']} traz palavra que não vem dos fatos: {', '.join(dict.fromkeys(strange))}")
    for rule in spec.get("proibido", []):
        text = full if not rule.get("fato") else " ".join(x["texto"] for x in lines if x["fato"] == rule["fato"])
        if re.search(rule["padrao"], text, re.I):
            errors.append(f"{rule['fato'] + ': ' if rule.get('fato') else ''}{rule['motivo']}")
    return errors


def to_script(data: dict, spec: dict) -> dict:
    """Formato que o resto do motor já lê. Título, capa e descrição vêm do brief aprovado, não do modelo."""
    lines = [{"fato": x["fato"], "texto": " ".join(x["texto"].split())} for x in data["frases"]]
    told = [" ".join(x["texto"] for x in lines if x["fato"] == f["id"]) for f in spec["fatos"]]
    middle = told[1:-1]
    half = (len(middle) + 1) // 2
    return {"titulo": spec["titulo"], "texto_thumbnail": spec["texto_thumbnail"], "gancho": told[0],
            "secoes": [{"titulo": f"parte {i}", "texto": " ".join(p)} for i, p in enumerate((middle[:half], middle[half:]), 1) if p],
            "conclusao": told[-1], "descricao_youtube": spec["descricao"],
            **({"aviso_tela": spec["aviso_tela"]} if spec.get("aviso_tela") else {}),
            **({"retencao": spec["retencao"]} if spec.get("retencao") else {}), "frases": lines}


def check_verses(spec: dict, source: dict) -> list[dict]:
    """Cada fato contra o versículo, em cada tradução. Sem versículo guardado, NAO_VERIFICADO; nunca certo por padrão."""
    rows, editions = [], source.get("traducoes", {})
    for fact in spec["fatos"]:
        found = {}
        for code, edition in editions.items():
            verses = [edition.get("versiculos", {}).get(ref) for ref in fact.get("versiculos", [])]
            groups = fact.get("biblia", [])
            if not verses or not groups or not all(isinstance(v, str) and v.strip() for v in verses):
                found[code] = ["NAO_VERIFICADO"]
                continue
            text = fold(" ".join(verses))
            found[code] = missing([[fold(s) for s in group] for group in groups], text)
        if len(found) < 2 or any(x == ["NAO_VERIFICADO"] for x in found.values()):
            result = "NAO_VERIFICADO"
        elif not any(found.values()):
            result = "CONFERE"
        else:
            result = "NAO_CONFERE" if all(found.values()) else "DIVERGENCIA"
        rows.append({"fato": fact["id"], "versiculos": fact.get("versiculos", []), "resultado": result, "falta": found})
    return rows


def check_sources(source: dict) -> list[str]:
    """Toda consulta exige o robots.txt do site lido antes e uma rota que ele não feche. O verificador não acessa a rede."""
    robots, out = source.get("robots", {}), []
    for code, edition in source.get("traducoes", {}).items():
        for url in edition.get("fonte") or [""]:
            site = urlsplit(url)
            rule = robots.get(site.hostname or "", {})
            closed = rule.get("fechadas")
            if site.scheme != "https" or not rule.get("lido_em") or not isinstance(closed, list):
                out.append(f"{code}: {url or 'sem fonte'}: robots.txt não registrado")
            elif any(site.path.startswith(path) for path in closed):
                out.append(f"{code}: {url}: rota fechada pelo robots.txt")
    return out


def check_order(spec: dict) -> bool:
    """Os fatos seguem a ordem dos versículos."""
    places = [tuple(map(int, re.findall(r"\d+", ref)[-2:])) for f in spec["fatos"] for ref in f.get("versiculos", [])]
    return bool(places) and places == sorted(places)


def check_names(data: dict, spec: dict, source: dict) -> list[str]:
    """Nome próprio e número da narração que não aparecem nos versículos do próprio fato, em alguma tradução."""
    refs, out = {f["id"]: f.get("versiculos", []) for f in spec["fatos"]}, []
    numbers = {"dois", "duas", "tres", "quatro", "cinco", "seis", "sete", "oito", "nove", "dez", "vinte", "trinta", "quarenta",
               "cinquenta", "sessenta", "setenta", "oitenta", "noventa", "cem", "cento", "duzentos", "mil"}
    told = " ".join(f["texto"] for f in spec["fatos"])
    names = {fold(w) for w in words(told) if w[0].isupper() and w.lower() not in GLUE and w.lower() not in words(told)}
    same = {"deus": {"senhor", "deus"}, "senhor": {"senhor", "deus"}}
    for code, edition in source.get("traducoes", {}).items():
        for line in data["frases"]:
            text = {fold(w) for ref in refs.get(line["fato"], []) for w in words(edition["versiculos"].get(ref, ""))}
            for w in words(line["texto"]):
                f = fold(w)
                if (f in names or f in numbers or f.isdigit()) and not text & same.get(f, {f}):
                    out.append(f"{line['fato']}: {w} não está em {', '.join(refs.get(line['fato'], []))} ({code})")
    return out
