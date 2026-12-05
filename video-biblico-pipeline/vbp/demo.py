"""Respostas determinísticas para `vbp demo` e para os testes (sem internet, sem custo).

O texto é um ESQUELETO DE DEMONSTRAÇÃO para exercitar o pipeline — não é conteúdo para publicar.
"""
from __future__ import annotations

import json
import re

FRASES = [
    "No vale de Elá, dois exércitos se encaram em silêncio ({ref}).",
    "O gigante desafia Israel todos os dias, e ninguém responde ({ref}).",
    "Um menino pastor chega com pão para os irmãos e ouve o desafio ({ref}).",
    "Ele viu o que os soldados não queriam ver: a afronta ao nome de Deus ({ref}).",
    "Com a mão firme, escolheu cinco pedras lisas no riacho ({ref}).",
    "O rei ofereceu sua armadura, mas o menino preferiu o que conhecia ({ref}).",
    "A multidão no acampamento prendeu a respiração ({ref}).",
    "A história ensina que a coragem nasce da confiança, não do tamanho ({ref}).",
]


def _dados(prompt: str) -> dict:
    m = re.search(r"=== DADOS DO EPISÓDIO ===\s*(\{.*?\})\s*===", prompt, re.S)
    return json.loads(m.group(1)) if m else {"titulo": "Episódio demo", "referencias": "1 Samuel 17"}


def _alvo(prompt: str) -> int:
    m = re.search(r"aprox\. (\d+) palavras", prompt)
    return int(m.group(1)) if m else 300


def _secoes(prompt: str) -> int:
    m = re.search(r"Use entre (\d+) e (\d+) seções", prompt)
    return int(m.group(1)) if m else 6



def _episode_data(prompt: str) -> dict:
    match = re.search(r"DADOS DO EPISÓDIO:\s*(\{.*?\})", prompt, re.S)
    if match:
        try:
            return json.loads(match.group(1))
        except json.JSONDecodeError:
            pass
    return _dados(prompt)


def find_ref_for_demo(value: str) -> bool:
    return bool(re.search(r"\d+\s*:\s*\d+", value))


def responder(prompt: str) -> str:
    if prompt.startswith("ETAPA: roteiro_plano"):
        count_match = re.search(r"exatamente (\d+) seções", prompt)
        count = int(count_match.group(1)) if count_match else 6
        data = _episode_data(prompt)
        refs_raw = data.get("fontes_autorizadas", data.get("referencias", ""))
        refs = (
            [x.strip() for x in refs_raw.split(";") if x.strip()]
            if isinstance(refs_raw, str)
            else [str(x).strip() for x in refs_raw if str(x).strip()]
        )
        sections = [
            {"titulo": f"Contexto e desenvolvimento — parte {i+1}",
             "objetivo": f"Apresentar o aspecto {i+1} do tema sem repetir as partes anteriores.",
             "pontos": [f"ponto narrativo {i+1}"],
             "referencias": [refs[i % len(refs)]] if refs else []}
            for i in range(count)
        ]
        return json.dumps({"secoes": sections}, ensure_ascii=False)

    if prompt.startswith("ETAPA: roteiro_secao"):
        match = re.search(r"Seção (\d+) de (\d+):\s*(.+)", prompt)
        index = int(match.group(1)) if match else 1
        title = match.group(3).strip() if match else f"Parte {index}"
        target_match = re.search(r"Extensão aproximada:\s*(\d+)\s+palavras", prompt)
        target = int(target_match.group(1)) if target_match else 100
        refs_match = re.search(r"Referências permitidas para esta seção:\s*(\[[^\n]*\])", prompt)
        section_refs = json.loads(refs_match.group(1)) if refs_match else []
        ref = section_refs[0] if section_refs else "1 Samuel 17:4-11"
        sentence = FRASES[(index - 1) % len(FRASES)].format(ref=ref if find_ref_for_demo(ref) else "1 Samuel 17:4-11")
        chunks = [sentence]
        while target > 25 and len(" ".join(chunks).split()) < target:
            chunks.append(sentence)
        return json.dumps({"titulo": title, "texto": " ".join(chunks), "referencias": section_refs}, ensure_ascii=False)

    if prompt.startswith("ETAPA: roteiro_metadados"):
        match = re.search(r'"texto":\s*"((?:[^"\\]|\\.)*)"', prompt)
        first_text = ""
        if match:
            try:
                first_text = json.loads('"' + match.group(1) + '"')
            except json.JSONDecodeError:
                pass
        pov = first_text.split(".")[0].strip() or "A história nos convida a observar com atenção."
        cta = "Se esta reflexão foi útil, compartilhe com alguém."
        return json.dumps({
            "titulo": "Uma história para compreender melhor",
            "texto_thumbnail": "FÉ E CORAGEM",
            "gancho": "Uma pergunta ajuda a compreender por que esta história atravessou gerações.",
            "momento_pov": pov, "cta_compartilhamento": cta,
            "conclusao": "A história convida à reflexão sobre confiança, coragem e responsabilidade. " + cta,
            "descricao_youtube": "Episódio educativo com referências indicadas no roteiro."
        }, ensure_ascii=False)

    if prompt.startswith("ETAPA: storyboard"):
        ids = re.findall(r"^(\d+) \| ", prompt, re.M)
        return json.dumps({"cenas": [{"id": int(i), "descricao": f"Composição da cena {i}, fiel ao texto e à época"}
                                     for i in ids]}, ensure_ascii=False)
    dados = _dados(prompt)
    refs = [r.strip() for r in str(dados.get("referencias", "1 Samuel 17")).split(";") if r.strip()] or ["1 Samuel 17"]
    n_sec, alvo = _secoes(prompt), _alvo(prompt)
    por_secao = max(1, (alvo - 40) // n_sec)
    if alvo <= 180:
        por_secao = min(por_secao, 13)
    secoes = []
    k = 0
    for i in range(n_sec):
        frases: list[str] = []
        while len(" ".join(frases).split()) < por_secao:
            frases.append(FRASES[k % len(FRASES)].format(ref=refs[k % len(refs)]))
            k += 1
        secoes.append({
    "titulo": f"Parte {i + 1}",
    "texto": " ".join(frases),
    "referencias": [refs[i % len(refs)]] if refs else [],
})
    pov_ref = refs[2 % len(refs)]
    pov_text = FRASES[2].format(ref=pov_ref)
    data = {
        "titulo": str(dados.get("titulo", "Episódio demo"))[:70],
        "texto_thumbnail": "CORAGEM REAL",
        "gancho": "Por que um exército inteiro tremeu diante de um homem só? A resposta está no texto.",
        "momento_pov": pov_text,
        "cta_compartilhamento": "Se essa reflexão pode ajudar alguém, compartilhe com essa pessoa.",
        "secoes": secoes,
        "conclusao": "Coragem, na Bíblia, é confiar em Deus diante do impossível. Se essa reflexão pode ajudar alguém, compartilhe com essa pessoa.",
        "descricao_youtube": "Episódio de demonstração. Referências: " + "; ".join(refs),
    }
    return json.dumps(data, ensure_ascii=False)
