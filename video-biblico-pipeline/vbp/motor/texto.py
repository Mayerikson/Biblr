"""Pesquisa, fatos e roteiro.

O modelo local escreve, mas não decide o que é verdade: cada fato precisa trazer o trecho exato da fonte, e o código
confere se o trecho existe. Número que não está nos fatos não entra no roteiro.
"""
from __future__ import annotations

import itertools
import json
import re
import time
import unicodedata
import urllib.error
import urllib.parse
import urllib.request

from .. import retention
from ..config import Config
from ..llm import _post_json, extract_json

AGENT = {"User-Agent": "Biblr/0.3 (https://github.com/Mayerikson/Biblr; motor MVP7)"}
MODEL, OLLAMA = "gemma4:12b", "http://127.0.0.1:11434/v1"
PALAVRAS, TRECHOS = (62, 125), (10, 17)
NUMEROS = {"um": 1, "uma": 1, "dois": 2, "duas": 2, "tres": 3, "quatro": 4, "cinco": 5, "seis": 6, "sete": 7, "oito": 8, "nove": 9, "dez": 10, "onze": 11,
           "doze": 12, "treze": 13, "quatorze": 14, "catorze": 14, "quinze": 15, "vinte": 20, "trinta": 30, "quarenta": 40, "cinquenta": 50, "sessenta": 60,
           "setenta": 70, "oitenta": 80, "noventa": 90, "cem": 100, "cento": 100, "duzentos": 200, "trezentos": 300, "quinhentos": 500, "mil": 1000}


def fold(text: str) -> str:
    text = unicodedata.normalize("NFD", text.lower())
    return re.sub(r"[^a-z0-9]+", " ", "".join(c for c in text if not unicodedata.combining(c))).strip()


def get_json(url: str) -> dict:
    with urllib.request.urlopen(urllib.request.Request(url, headers=AGENT), timeout=60) as reply:
        return json.loads(reply.read(8_000_000))


def patient(url: str) -> dict:
    """A Wikipédia às vezes responde que está ocupada. Espera e tenta de novo antes de desistir do tema."""
    for wait in (5, 15, 30, None):
        try:
            data = get_json(url)
            if "query" in data:
                return data
            problem = str((data.get("error") or {}).get("code") or "resposta sem conteúdo")
        except urllib.error.HTTPError as exc:
            if exc.code not in (429, 500, 502, 503, 504):
                raise
            problem = f"HTTP {exc.code}"
        if wait is not None:
            print("Wikipédia ocupada:", problem, flush=True)
            time.sleep(wait)
    raise RuntimeError(f"a Wikipédia não respondeu: {problem}")


def ask(prompt: str, temperature: float = .4, images: list[str] | None = None, limit: int | None = None) -> object:
    """Pergunta ao modelo local e devolve o JSON da resposta. Tenta duas vezes se vier quebrado."""
    content = prompt if not images else [{"type": "text", "text": prompt}] + [{"type": "image_url", "image_url": {"url": i}} for i in images]
    body = {"model": MODEL, "temperature": temperature, "reasoning_effort": "none", "response_format": {"type": "json_object"},
            "messages": [{"role": "user", "content": content}]} | ({"max_tokens": limit} if limit else {})
    error: Exception | None = None
    for _ in range(2):
        try:
            return extract_json(str(_post_json(OLLAMA + "/chat/completions", body, {}, timeout=2400)["choices"][0]["message"]["content"]))
        except Exception as exc:  # noqa: BLE001 - uma resposta quebrada merece só mais uma chance
            error = exc
    raise RuntimeError(f"o modelo local não respondeu em JSON: {error}")


# ---------------------------------------------------------------- fontes
def wiki(lang: str, query: str, limit: int = 2) -> list[dict]:
    base = f"https://{lang}.wikipedia.org/w/api.php?format=json&action=query&"
    hits = patient(base + "list=search&srlimit=%d&srsearch=%s" % (limit, urllib.parse.quote(query)))["query"]["search"]
    pages = []
    for hit in hits:
        title = hit["title"]
        data = patient(base + "prop=extracts&explaintext=1&redirects=1&titles=" + urllib.parse.quote(title))["query"]["pages"]
        text = next(iter(data.values())).get("extract", "")
        text = re.split(r"\n==+ *(?:Ver também|Referências|Notas|Bibliografia|Ligações externas|See also|References|Notes|External links|Further reading) *==+", text)[0]
        if len(text) > 400:
            pages.append({"titulo": title, "url": f"https://{lang}.wikipedia.org/wiki/" + urllib.parse.quote(title.replace(" ", "_")), "texto": text})
    return pages


def excerpt(text: str, theme_words: set[str], size: int) -> str:
    """Começo da página e os pedaços que mais juntam palavras do tema, na ordem original."""
    chunks: list[str] = []
    for paragraph in (p.strip() for p in text.split("\n") if len(p.strip()) > 60):
        piece = ""
        for sentence in re.split(r"(?<=[.!?])\s+", paragraph):
            if piece and len(piece) + len(sentence) > 600:
                chunks.append(piece)
                piece = ""
            piece = f"{piece} {sentence}".strip()
        if piece:
            chunks.append(piece)
    if not chunks:
        return ""
    chosen, used = {0}, len(chunks[0])
    for i in sorted(range(1, len(chunks)), key=lambda i: (-weight(chunks[i], theme_words), i)):
        if used + len(chunks[i]) <= size:
            chosen.add(i)
            used += len(chunks[i])
    return "\n".join(chunks[i] for i in sorted(chosen))


def weight(text: str, words: set[str]) -> int:
    folded = fold(text)
    return sum(w in folded for w in words)


def research(theme: str) -> list[dict]:
    plan = ask("Vou pesquisar na Wikipédia para um vídeo de curiosidade sobre este tema: \"" + theme + "\".\n"
               "Responda só JSON: {\"pt\": [2 buscas curtas em português], \"en\": [2 buscas curtas em inglês], \"tema_en\": \"o tema traduzido para o inglês\", \"palavras\": [10 palavras que a resposta do tema precisa conter, 5 em português e 5 em inglês, no singular]}\n"
               "A primeira busca de cada idioma é o nome do assunto principal, como título de enciclopédia.", .2)
    keys = {w for k in plan.get("palavras", []) for w in fold(str(k)).split() if len(w) > 3} | {w for w in fold(theme).split() if len(w) > 4}
    keys |= {w for w in fold(str(plan.get("tema_en", ""))).split() if len(w) > 4}
    keys = {w[:-1] if len(w) > 5 and w.endswith("s") else w for w in keys} | {w[:-2] for w in keys if len(w) > 6 and w.endswith("es")}
    pages, seen = [], set()
    for lang in ("pt", "en"):
        for query in [str(q) for q in plan.get(lang, [])][:2]:
            for page in wiki(lang, query):
                if page["url"] not in seen and "disambiguation" not in page["url"]:
                    seen.add(page["url"])
                    pages.append(page)
    if not pages:
        raise RuntimeError("nenhuma fonte encontrada para o tema")
    return order(pages, keys)


def order(pages: list[dict], keys: set[str], size: int = 2800) -> list[dict]:
    """Primeiro a página com o parágrafo que mais junta as palavras do tema; alterna os idiomas para não perder a fonte mais completa."""
    for page in pages:
        page["resumo"] = excerpt(page["texto"], keys, size)
        page["curto"] = excerpt(page["texto"], keys, 1700)
        page["longo"] = excerpt(page["texto"], keys, size * 2)
        page["peso"] = max((weight(p, keys) for p in page["resumo"].split("\n")), default=0)
    pages.sort(key=lambda p: -p["peso"])
    groups = [[p for p in pages if f"//{lang}." in p["url"]] for lang in ("en", "pt")]
    return [p for pair in itertools.zip_longest(*groups) for p in pair if p]


# ---------------------------------------------------------------- fatos
def grounded(facts: object, pages: list[dict]) -> list[dict]:
    """Fica só o fato cujo trecho existe na fonte citada, palavra por palavra."""
    out = []
    for fact in facts if isinstance(facts, list) else []:
        if not isinstance(fact, dict):
            continue
        quote, text = fold(str(fact.get("trecho", ""))), str(fact.get("fato", "")).strip()
        for n, page in enumerate(pages):
            if len(quote.split()) >= 5 and text and quote in fold(page["texto"]):
                out.append({"id": len(out) + 1, "fato": text, "trecho": str(fact["trecho"]).strip(), "fonte": n})
                break
    return out


def find_facts(theme: str, pages: list[dict], brief: bool = False, known: list[dict] | None = None) -> list[dict]:
    """`brief` lê menos de cada página, para a prévia. `known` são os fatos que a prévia já provou."""
    pages_first, enough = (2, 4) if brief else (1, 10) if known else (3, 6)
    facts: list[dict] = [{"fato": f["fato"], "trecho": f["trecho"], "fonte": {"titulo": f["fonte"], "url": f["url"]}} for f in known or []]
    for count, page in enumerate(pages):
        if count >= pages_first and len(facts) >= enough and not numbers(theme) - proven(facts):
            break   # já há prova suficiente, inclusive do número que está no tema
        answer = ask(f"Tema do vídeo: \"{theme}\".\nFonte ({page['titulo']}):\n<<<\n{page.get('curto') or page['resumo'] if brief else page.get('longo') if count == 0 and page.get('longo') else page['resumo']}\n>>>\n"
                     f"Escolha até {8 if count == 0 and not brief else 5} fatos desta fonte que respondam ao tema ou expliquem a resposta: o que acontece, a causa, um número marcante, a consequência.\n"
                     "Ignore o que não ajuda a responder ao tema. Se nada servir, devolva a lista vazia.\n"
                     "Responda só JSON: {\"fatos\": [{\"fato\": \"o fato em português simples\", \"trecho\": \"a frase da fonte, copiada exatamente, no idioma dela\"}]}", .1)
        facts += [{"fato": f["fato"], "trecho": f["trecho"], "fonte": page} for f in grounded(answer.get("fatos") if isinstance(answer, dict) else [], [page])]
        print(f"fonte {page['titulo']}: {len(facts)} fatos com prova", flush=True)
    missing = numbers(theme) - proven(facts)
    if missing:
        raise RuntimeError(f"nenhuma fonte prova o número do tema: {sorted(missing)}")
    out = [{"id": i + 1, "fato": f["fato"], "trecho": f["trecho"], "fonte": f["fonte"]["titulo"], "url": f["fonte"]["url"]} for i, f in enumerate(facts)]
    if len(out) < 4:
        raise RuntimeError(f"só {len(out)} fato(s) com prova na fonte; o tema precisa de mais")
    return out


def proven(facts: list[dict]) -> set[int]:
    return set().union(*(numbers(f["fato"] + " " + f["trecho"]) for f in facts)) if facts else set()


# ---------------------------------------------------------------- roteiro
def numbers(text: str) -> set[int]:
    """Números do texto, em algarismo ou por extenso. Decimal vale também arredondado: 3,8 aceita 'quase quatro'."""
    found: set[int] = set()
    for raw in re.findall(r"\d+(?:[.,]\d+)*", text):
        if re.fullmatch(r"\d{1,3}(?:[.,]\d{3})+", raw):
            found.add(int(re.sub(r"\D", "", raw)))
        elif re.fullmatch(r"\d+[.,]\d+", raw):
            whole = int(re.split(r"[.,]", raw)[0])
            found |= {whole, whole + 1}
        else:
            found |= {int(n) for n in re.findall(r"\d+", raw)}
    total, words = None, fold(text).split()
    for i, word in enumerate([*words, ""]):
        value = NUMEROS.get(word)
        if value is not None and not (total is None and word in ("um", "uma")):
            total = (total or 1) * 1000 if value == 1000 else (total or 0) + value
        elif not (word == "e" and total is not None and i + 1 < len(words) and words[i + 1] in NUMEROS):
            if total is not None:
                found.add(total)
            total = None
    return found


def check_script(data: object, facts: list[dict], size: tuple[int, int] = PALAVRAS) -> list[str]:
    """Regras que o código confere sem opinião de modelo."""
    parts = data.get("trechos") if isinstance(data, dict) else None
    if not isinstance(parts, list) or not all(isinstance(p, dict) and str(p.get("fala", "")).strip() for p in parts):
        return ["responda com a lista 'trechos', cada um com 'fala'"]
    errors, lines = [], [str(p["fala"]).strip() for p in parts]
    total = sum(len(line.split()) for line in lines)
    if not size[0] <= total <= size[1]:
        errors.append(f"o texto tem {total} palavras; precisa ter entre {size[0]} e {size[1]}")
    if not TRECHOS[0] <= len(lines) <= TRECHOS[1]:
        errors.append(f"são {len(lines)} trechos; precisam ser de {TRECHOS[0]} a {TRECHOS[1]}")
    if len(lines[0].split()) > 9:
        errors.append("o primeiro trecho é o gancho e precisa ter no máximo 9 palavras")
    for line in lines:
        if len(line.split()) > 13:
            errors.append(f"trecho longo demais: '{line}'")
        if re.search(r"\d", line):
            errors.append(f"escreva os números por extenso: '{line}'")
    if lines[-1][-1] not in ".!?":
        errors.append("a última frase precisa terminar com ponto")
    loose = numbers(" ".join(lines)) - proven(facts)
    if loose:
        errors.append("números que não estão nos fatos: " + ", ".join(map(str, sorted(loose))))
    for word in ("voce sabia", "inscreva", "curta o video", "deixe seu like", "neste video", "conte para", "conta para alguem", "compartilhe", "comente"):
        if word in fold(" ".join(lines)):
            errors.append(f"não use '{word}'")
    for i, line in enumerate(lines):
        mine = {w[:6] for w in fold(line).split() if len(w) > 3}
        for other in lines[:i]:
            theirs = {w[:6] for w in fold(other).split() if len(w) > 3}
            if fold(line) == fold(other) or (len(mine) >= 2 and len(theirs) >= 2 and len(mine & theirs) / min(len(mine), len(theirs)) >= .7):
                errors.append(f"ideia repetida: '{other}' e '{line}'")
    return errors or retained(data)


RULES = ("- Primeiro trecho: até 9 palavras, com a coisa mais estranha da história. Nada de saudação.\n"
         "- Frases completas, com verbo, simples e faladas. Fale do assunto como quem conta um segredo a um amigo. Nada de lista de características.\n"
         "- Uma ideia só, do começo ao fim. Fato que não serve a essa ideia fica de fora, mesmo que seja interessante.\n"
         "- Cada trecho faz querer o próximo. Prefira ligar por contraste: 'mas', 'só que', 'e tem mais'.\n"
         "- Só escreva 'porque', 'por isso' ou 'por causa' quando UM fato da lista disser exatamente essa causa. Dois fatos verdadeiros lado a lado não viram causa um do outro.\n"
         "- A resposta do tema fica guardada: só aparece no passo 'resposta'. Antes dele, nenhuma palavra pode entregá-la.\n"
         "- Troque palavra técnica por imagem do dia a dia (em vez de 'viscoso', 'grosso'; em vez de 'brânquias', 'onde ele respira').\n"
                  "- Entre 75 e 100 palavras no total. Números por extenso.")


# A história em passos: o modelo preenche, o código garante a ordem. (nome, limite de palavras, pedido, exemplo da Lua)
PASSOS = (
    ("gancho", 9, "o fato mais estranho, dito seco", "A Lua está indo embora."),
    ("tamanho", 12, "um detalhe concreto que deixa o gancho mais real", "Todo ano, ela fica quase quatro centímetros mais longe da Terra."),
    ("como_se_sabe", 12, "mais um detalhe verdadeiro e fácil de imaginar", "Astronautas deixaram espelhos lá em cima,"),
    ("como_se_sabe_2", 12, "completa a frase anterior", "e cientistas medem a distância com laser."),
    ("estranho", 12, "um segundo fato, ainda mais estranho, começando com 'Mas' ou 'Só que'", "Só que isso já mexe com a nossa vida:"),
    ("estranho_2", 12, "completa a frase anterior", "os nossos dias estão ficando mais longos."),
    ("pista", 10, "aumenta a dúvida com um fato, SEM entregar a resposta do tema", "E a Lua não se afasta sozinha."),
    ("pergunta", 10, "a pergunta do tema, como a pessoa faria agora, com ponto de interrogação", "Então, quem está empurrando a Lua?"),
    ("resposta", 7, "a resposta do tema, curta e inesperada; é a primeira vez que ela aparece", "O mar."),
    ("explica", 12, "explica a resposta com um fato", "As marés jogam a Lua para longe"),
    ("explica_2", 12, "completa a explicação", "e freiam a Terra."),
    ("guardado", 12, "o último fato surpreendente, que você guardou para o fim", "Um dia, será o fim dos eclipses totais."),
    ("fecho", 12, "frase final que lembra o gancho com outro sentido; não peça nada a quem assiste", "Se você puder ver um, veja. Eles não vão durar para sempre."),
)

# Todo erro comum tem de estar numa fonte: sem um fato que cite a crença, o checador recusa o roteiro.
MITO = (
    ("gancho", 9, "a verdade que contraria o que todo mundo pensa, dita seca", "O avestruz não enterra a cabeça na areia."),
    ("crenca", 12, "o erro comum, SÓ se um fato da lista citar essa crença; nunca invente uma", "Muita gente jura que ele se esconde ali."),
    ("crenca_2", 12, "um detalhe verdadeiro que faz o erro parecer certo", "De longe, a cabeça some mesmo."),
    ("rachadura", 12, "o fato que derruba o erro, começando com 'Mas' ou 'Só que'", "Só que ele precisa de ar o tempo todo,"),
    ("rachadura_2", 12, "completa a frase anterior", "e debaixo da areia não dá."),
    ("de_verdade", 12, "o que acontece de verdade", "Quando vem perigo, ele corre ou deita no chão."),
    ("pista", 10, "aumenta a dúvida com um fato, SEM entregar a resposta do tema", "Mesmo assim, o bico vive encostado na terra."),
    ("pergunta", 10, "a pergunta do tema, como a pessoa faria agora, com ponto de interrogação", "Então, o que ele procura lá embaixo?"),
    ("resposta", 7, "a resposta do tema, curta e inesperada; é a primeira vez que ela aparece", "Os ovos."),
    ("explica", 12, "explica a resposta com um fato", "O ninho é um buraco raso no chão,"),
    ("explica_2", 12, "completa a explicação", "e ele vira cada um com o bico."),
    ("guardado", 12, "o último fato surpreendente, que você guardou para o fim", "O macho também choca, quase sempre à noite."),
    ("fecho", 12, "frase final que troca o erro comum pela verdade; não peça nada a quem assiste", "Parecia medo. Era cuidado."),
)
ANALOGIA = (
    ("gancho", 9, "a comparação com um objeto do dia a dia, dita seca", "A pele do polvo é uma tela."),
    ("de_perto", 12, "o que se vê de perto, com um fato", "De perto, ela tem milhares de pontinhos coloridos."),
    ("de_perto_2", 12, "mais um detalhe verdadeiro e fácil de imaginar", "Cada um é uma bolsinha cheia de tinta."),
    ("funciona", 12, "como a coisa funciona, usando a comparação", "Fechada, a bolsinha quase some."),
    ("funciona_2", 12, "completa a ideia anterior", "Aberta, vira uma mancha de cor."),
    ("estranho", 12, "um fato que surpreende, começando com 'Mas' ou 'Só que'", "Só que tudo muda num piscar de olhos."),
    ("pista", 10, "aumenta a dúvida com um fato, SEM entregar a resposta do tema", "E ninguém aperta botão nenhum."),
    ("pergunta", 10, "a pergunta do tema, como a pessoa faria agora, com ponto de interrogação", "Então, quem acende cada pontinho?"),
    ("resposta", 7, "a resposta do tema, curta e inesperada; é a primeira vez que ela aparece", "Músculos minúsculos."),
    ("explica", 12, "explica a resposta com um fato", "Eles puxam a bolsinha por todos os lados,"),
    ("explica_2", 12, "completa a explicação", "e a tinta se espalha."),
    ("limite", 12, "onde a comparação falha, com um fato", "E tela nenhuma imita o relevo de uma pedra."),
    ("fecho", 12, "frase final que volta à comparação com outro sentido; não peça nada a quem assiste", "O polvo imita. Ele some sem sair do lugar."),
)
# Três jeitos de contar, para os vídeos do canal não saírem todos do mesmo molde. (passos, assunto dos exemplos)
JEITOS = {"misterio": (PASSOS, "a Lua"), "mito": (MITO, "o avestruz"), "analogia": (ANALOGIA, "a pele do polvo")}


def retained(data: dict) -> list[str]:
    """Formato de retenção pedido pelo fundador (docs/mvp7/ROTEIRO-RETENCAO.md): a mesma conferência do Estúdio."""
    said = {p["passo"]: p["fala"] for p in data["trechos"] if p.get("passo")}
    if not said:
        return []
    lines = [p["fala"] for p in data["trechos"]]
    middle = max(2, len(lines) // 2)
    answer = " ".join(said[k] for k in ("resposta", "explica", "explica_2") if k in said)
    script = {"titulo": data.get("titulo", ""), "gancho": " ".join(lines[:2]), "conclusao": lines[-1], "secoes": [{"texto": " ".join(lines[2:middle])}, {"texto": " ".join(lines[middle:-1])}],
              "retencao": {"pergunta": said.get("pergunta", ""), "resposta": answer}}
    return [c["detail"] for c in retention.check(script, Config({"video": {"palavras_por_minuto": 150}})) if c["status"] == "FAIL"]


def outlook(angle: str) -> str:
    """O olhar do autor entra no texto como opinião, nunca como fato."""
    return f"- O olhar do autor do canal sobre o tema é: \"{angle}\". É opinião, não é fato: faça aparecer no fecho, sem número nem acontecimento novo.\n" if angle else ""


def follow(plan: dict | None) -> str:
    """O que o Founder aprovou na prévia vale para o roteiro."""
    return f"- O gancho já foi aprovado; use exatamente: \"{plan['gancho']}\"\n- O caminho aprovado da história é: \"{plan['angulo']}\". Siga-o sem repetir esta frase.\n" if plan else ""


def draft(theme: str, listed: str, extra: str = "", temperature: float = .6, way: str = "misterio", angle: str = "", plan_ok: dict | None = None) -> object:
    plan, sample = JEITOS[way]
    slots = "\n".join(f"- {name} (até {limit} palavras): {ask_for}. Exemplo: \"{example}\"" for name, limit, ask_for, example in plan)
    answer = ask(f"Você escreve vídeos curtos de curiosidade que as pessoas assistem até o fim, em português do Brasil. Tema: \"{theme}\".\n\nUse somente estes fatos conferidos:\n{listed}\n\n"
                 f"Preencha os passos da história. Os exemplos são de outro vídeo, sobre {sample}; siga o ritmo deles, não o assunto:\n{slots}\n\nRegras:\n{RULES}\n"
                 "- Lidos em seguida, os passos formam um texto só, que flui. Nenhum passo repete a ideia de outro. Se faltar fato para um passo, deixe-o vazio (\"\"), no máximo três.\n" + outlook(angle) + follow(plan_ok) + extra +
                 "\nResponda só JSON: {\"titulo\": \"título curto\", \"passos\": {" + ", ".join(f"\"{name}\": \"...\"" for name, *_ in plan) + "}, \"palavras_fortes\": [uma palavra marcante de cada passo, na ordem]}", temperature)
    steps = answer.get("passos") if isinstance(answer, dict) else None
    if not isinstance(steps, dict):
        return {}
    strong = {w for k in (answer.get("palavras_fortes") or []) for w in fold(str(k)).split() if len(w) > 2}
    parts = []
    for name, *_ in plan:
        line = re.sub(r"\s+", " ", str(steps.get(name) or "")).strip()
        if line:
            if name == "gancho" and plan_ok:
                line = plan_ok["gancho"]
            parts.append({"passo": name, "fala": line, "destaque": next((w for w in reversed(line.split()) if fold(w) in strong), "")})
    return {"titulo": str(answer.get("titulo") or theme).strip(), "jeito": way, "angulo": angle, "trechos": parts}


def better(theme: str, options: list[dict]) -> dict:
    """Leitura às cegas: qual prende mais."""
    if len(options) < 2:
        return options[0]
    texts = "\n\n".join(f"TEXTO {i}:\n" + " ".join(p["fala"] for p in o["trechos"]) for i, o in enumerate(options, 1))
    answer = ask(f"Vídeos curtos sobre \"{theme}\". Leia como alguém que está passando vídeos no celular.\n\n{texts}\n\nQual prende até o fim, tem lógica de uma frase para a outra, não se repete e termina melhor? "
                 "Responda só JSON: {\"motivo\": \"curto\", \"melhor\": número}", .1)
    try:
        return options[int(answer["melhor"]) - 1]
    except (KeyError, IndexError, TypeError, ValueError):
        return options[0]


def write_script(theme: str, facts: list[dict], tries: int = 6, way: str = "misterio", angle: str = "", plan: dict | None = None) -> dict:
    """Junta duas versões que cumprem as regras, fica com a melhor e conserta o que os fatos não sustentam."""
    listed = "\n".join(f"{f['id']}. {f['fato']}" for f in facts)
    good, extra, history = [], "", []
    for attempt in range(tries):
        data = draft(theme, listed, extra, .6 + .1 * (attempt % 3), way, angle, plan)
        errors = check_script(data, facts)
        history.append({"tentativa": attempt + 1, "erros": errors})
        print("rascunho", attempt + 1, errors or "nas regras", flush=True)
        if not errors:
            good.append(data)
            extra = ""
            if len(good) == 2:
                break
            continue
        extra = "\nA versão anterior foi recusada por isto; não repita:\n- " + "\n- ".join(errors[:5]) + "\n"
    while good:
        chosen = better(theme, good)
        good.remove(chosen)
        fixed, errors = repair(chosen, facts, listed)
        print("roteiro conferido", errors or "aceito", flush=True)
        history.append({"conferencia": errors})
        if not errors:
            return {"titulo": fixed["titulo"], "tema": theme, "jeito": way, "angulo": angle, "trechos": fixed["trechos"], "tentativas": history}
    raise RuntimeError("o roteiro não passou nas regras: " + json.dumps(history[-1], ensure_ascii=False))


def repair(data: dict, facts: list[dict], listed: str, rounds: int = 2) -> tuple[dict, list[str]]:
    """Conserta só os trechos que os fatos não sustentam. Se um deles insistir no erro, sai do texto quando o resto fica de pé."""
    bad: dict[int, str] = {}
    for _ in range(rounds):
        bad = doubts(data, facts)
        if not bad:
            return data, []
        lines = "\n".join(f"{i + 1}. {p['fala']}" + (f"   <-- ERRADO: {bad[i]}" if i in bad else "") for i, p in enumerate(data["trechos"]))
        answer = ask(f"Esta narração tem trechos errados, marcados com ERRADO:\n{lines}\n\nFatos permitidos:\n{listed}\n\nReescreva SOMENTE os trechos errados, de 3 a 12 palavras, para dizerem apenas o que um fato diz. "
                     "O texto precisa continuar fluindo com o trecho anterior e o seguinte. Se o erro é de causa, tire o 'porque' e o 'por isso'.\n"
                     "Responda só JSON: {\"trocas\": [{\"trecho\": número, \"fala\": \"novo texto\", \"destaque\": \"palavra forte\"}]}", .4)
        parts = [dict(p) for p in data["trechos"]]
        for swap in answer.get("trocas", []) if isinstance(answer, dict) and isinstance(answer.get("trocas"), list) else []:
            if isinstance(swap, dict) and str(swap.get("trecho", "")).isdigit() and int(swap["trecho"]) - 1 in bad and str(swap.get("fala", "")).strip():
                parts[int(swap["trecho"]) - 1] |= {"fala": str(swap["fala"]).strip(), "destaque": str(swap.get("destaque", ""))}
        fixed = {**data, "trechos": parts}
        if not check_script(fixed, facts):
            data = fixed
    bad = doubts(data, facts)
    lean = {**data, "trechos": [p for i, p in enumerate(data["trechos"]) if i not in bad]}
    if bad and not check_script(lean, facts) and not doubts(lean, facts):
        return lean, []
    return data, [f"o trecho '{data['trechos'][i]['fala']}' não se sustenta: {why}" for i, why in bad.items()]


def doubts(data: dict, facts: list[dict]) -> dict[int, str]:
    """Segunda leitura, com outro papel: procurar afirmação que os fatos não sustentam. Devolve {posição: motivo}."""
    lines = "\n".join(f"{i + 1}. {p['fala']}" for i, p in enumerate(data["trechos"]))
    proof = "\n".join(f"{f['id']}. {f['fato']} (fonte: \"{f['trecho'][:260]}\")" for f in facts)
    answer = ask("Você é checador de um canal de ciência para leigos. Compare a narração com os fatos.\n\nFatos:\n" + proof + "\n\nNarração, em trechos seguidos:\n" + lines +
                 "\n\nAponte só erro grave, que faria um professor corrigir o vídeo: contradiz um fato, inventa uma causa, traz número ou acontecimento que nenhum fato diz.\n"
                 "NÃO aponte: palavra mais simples no lugar da técnica (grosso por viscoso, veias por vasos), resumo, ênfase, comparação, pergunta, frase de ligação ou detalhe omitido.\n" +
                 (f"NÃO aponte a opinião do autor (\"{data['angulo']}\"), desde que ela não traga número nem acontecimento.\n" if data.get("angulo") else "") +
                 "Responda só JSON: {\"erros\": [{\"trecho\": número, \"motivo\": \"curto\", \"grave\": true ou false}]}", .1)
    found, out = answer.get("erros") if isinstance(answer, dict) else [], {}
    for item in found if isinstance(found, list) else []:
        if isinstance(item, dict) and item.get("grave") is not False and str(item.get("trecho", "")).isdigit() and 0 < int(item["trecho"]) <= len(data["trechos"]):
            out[int(item["trecho"]) - 1] = str(item.get("motivo", "sem prova"))
    return out


PORTUGUESE = re.compile(r"\b(um|uma|de|do|da|em|no|na|com|sob|sobre|plano|fundo)\b", re.I)


def direct(script: dict, tries: int = 3) -> dict:
    """Decide o que aparece em cada trecho, em inglês, que é a língua dos acervos."""
    lines = "\n".join(f"{i + 1}. {p['fala']}" for i, p in enumerate(script["trechos"]))
    prompt = (f"You are the picture editor of a nature-and-science documentary. Subject: \"{script['tema']}\". The narration is in Portuguese, cut in {len(script['trechos'])} consecutive parts:\n{lines}\n\n"
              "For EACH part choose one real picture that surely exists in public archives such as Wikimedia Commons or NASA.\n"
              "- Write everything in ENGLISH.\n- Show the real subject of the documentary in most parts, each time in a different situation, distance or environment.\n"
              "- Literal pictures only: no visual metaphors, no machines standing for organs, no diagrams, no text, no famous people, no faces close to the camera.\n"
              "- If the part talks about something invisible, show the subject itself or its natural environment.\n- Never repeat a picture.\n"
              "Answer JSON only: {\"geral\": [5 different broad English searches for the main subject and its environment, 1 to 3 words each, using common and scientific names], \"cenas\": [{\"trecho\": 1, \"mostrar\": \"one precise English sentence describing the picture\", \"buscas\": [\"specific 2-3 word English archive search\", \"broader 1-2 word English search\"], "
              "\"numero\": null or {\"valor\": \"figure spoken in this part, with unit, in digits, e.g. 4 metros\", \"rotulo\": \"2 or 3 words in Portuguese\"}}]}")
    problem = ""
    for _ in range(tries):
        answer = ask(prompt + problem, .4)
        listed = answer.get("cenas", []) if isinstance(answer, dict) else []
        scenes = {int(s["trecho"]): s for s in listed if isinstance(s, dict) and str(s.get("trecho", "")).isdigit() and str(s.get("mostrar", "")).strip() and isinstance(s.get("buscas"), list) and s["buscas"]}
        lost = [i for i in range(1, len(script["trechos"]) + 1) if i not in scenes]
        foreign = [i for i, s in scenes.items() if len(PORTUGUESE.findall(str(s["mostrar"]))) >= 2]
        if not lost and not foreign:
            break
        problem = f"\n\nYour last answer failed: missing parts {lost}; parts not in English {foreign}. Answer again, complete, in English."
    else:
        raise RuntimeError("a direção de imagem não ficou completa: " + problem.strip())
    script["buscas_gerais"] = [str(q).strip() for q in answer.get("geral", []) if isinstance(q, str) and q.strip()][:5]
    for i, part in enumerate(script["trechos"], 1):
        scene, card = scenes[i], scenes[i].get("numero")
        part["mostrar"], part["buscas"] = str(scene["mostrar"]).strip(), [str(b).strip() for b in scene["buscas"] if str(b).strip()][:2]
        part["numero"] = None
        if isinstance(card, dict) and re.search(r"\d", str(card.get("valor", ""))) and len(str(card["valor"])) <= 14 and max(numbers(part["fala"]) & numbers(str(card["valor"])), default=0) >= 10:   # número pequeno já aparece na legenda
            part["numero"] = {"valor": str(card["valor"]).strip(), "rotulo": str(card.get("rotulo", "")).strip()[:28]}
    return script


def make(theme: str, way: str = "misterio", angle: str = "", preview: dict | None = None) -> dict:
    """Com a prévia aprovada, não pesquisa de novo: usa as páginas, os fatos, o gancho e o ângulo dela."""
    pages = preview["paginas"] if preview else research(theme)
    print("fontes:", [p["titulo"] for p in pages], flush=True)
    facts = find_facts(theme, [p for p in pages if p["url"] not in {f["url"] for f in preview["fatos"]}], known=preview["fatos"]) if preview else find_facts(theme, pages)
    for fact in facts:
        print("fato", fact["id"], fact["fato"], "|", fact["fonte"], flush=True)
    script = direct(write_script(theme, facts, way=way, angle=angle, plan=preview))
    script["fatos"] = facts
    script["fontes"] = [{"titulo": p["titulo"], "url": p["url"]} for p in pages if p["url"] in {f["url"] for f in facts}]
    return script
